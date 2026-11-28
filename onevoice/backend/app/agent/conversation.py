"""Backend-controlled conversation state machine.

The intent provider only *interprets* text. Every transition, plan lookup and amount is decided here,
against local mock data. Nothing in this module calls payment or recharge execution (see api/payments.py).
"""
import uuid
from dataclasses import dataclass
from typing import Optional

from ..config import Settings
from ..models.schemas import LANGS
from ..payments.upi import effective_mode
from ..services import dth_recharge as dth
from ..services.router import detect_future_service
from .intent import Intent, get_intent_provider

TERMINAL = {"DEMO_COMPLETE", "PAYMENT_PENDING", "PAYMENT_VERIFIED", "PAYMENT_NOT_VERIFIED", "RECHARGE_PENDING"}
READY = {"DEMO_PAYMENT", "PAYMENT_HANDOFF"}


@dataclass
class Session:
    id: str
    state: str = "IDLE"
    language: str = "te-en"
    provider: Optional[str] = None
    subscriber: Optional[dict] = None
    amount_hint: Optional[int] = None
    selected_plan_id: Optional[str] = None
    confirmed: bool = False
    transaction_id: Optional[str] = None

    def reset(self):
        self.state, self.provider, self.subscriber = "IDLE", None, None
        self.amount_hint, self.selected_plan_id = None, None
        self.confirmed, self.transaction_id = False, None


SESSIONS: dict = {}
_MAX_SESSIONS = 500


def get_session(session_id: Optional[str], lang: str = "te-en") -> Session:
    if session_id and session_id in SESSIONS:
        return SESSIONS[session_id]
    if len(SESSIONS) >= _MAX_SESSIONS:
        SESSIONS.pop(next(iter(SESSIONS)))
    s = Session(id=uuid.uuid4().hex, language=lang)
    SESSIONS[s.id] = s
    return s


# ---- copy (Telugu-English written in Latin script, matching the spec's example, and plain English) ----
TX = {
    "greet": ("Namaste! Nenu OneVoice. 'Naaku Sun Direct recharge cheyyali' ani cheppandi.",
              "Hi, I'm OneVoice. Say 'I want a Sun Direct recharge' to begin."),
    "ask_provider": ("E provider recharge cheyyali? Ee demo lo Sun Direct matrame undi.",
                     "Which provider? This demo supports Sun Direct only."),
    "unsupported": ("{p} ee demo lo support cheyyadam ledu. Sun Direct try cheyyandi.",
                    "{p} is not supported in this demo. Please try Sun Direct."),
    "ask_sub": ("Sure! Mee subscriber ID cheppandi, leda demo account use cheyyala?",
                "Sure! Tell me your subscriber ID, or shall I use the demo account?"),
    "sub_missing": ("'{ref}' ID demo data lo dorakaledu. Malli cheppandi, leda 'demo account' anandi.",
                    "I couldn't find '{ref}' in the demo data. Say it again, or say 'demo account'."),
    "plans": ("Okay. {name} ({ref}) kosam available plans chupisthanu. Ivi sample demo plans, live Sun Direct offers kaadu. "
              "{read}. Renditilo edi kavali?",
              "Okay, showing plans for {name} ({ref}). These are sample demo plans, not live Sun Direct offers. "
              "{read}. Which one would you like?"),
    "no_plan": ("₹{amt} plan ledu. Ivi unnayi: {read}. Edi kavali?",
                "There's no ₹{amt} plan. Available: {read}. Which one?"),
    "ask_plan": ("Edi plan kavali? {read}", "Which plan would you like? {read}"),
    "selected": ("{provider} {name} ki ₹{amt} plan select chesaru. Continue cheyyala?",
                 "You selected the ₹{amt} plan for {provider} {name}. Shall I continue?"),
    "ask_continue": ("Clear ga artham kaaledu. ₹{amt} plan tho continue cheyyala? 'Avunu' leda 'vaddu' ani cheppandi.",
                     "I didn't catch that clearly. Continue with the ₹{amt} plan? Say 'yes' or 'no'."),
    "readback": ("Confirm cheyyandi: {service}, account {ref}, {plan} plan, ₹{amt}, {days} days. {mode} "
                 "'Avunu' ani cheppandi leda Confirm button nokkandi.",
                 "Please confirm: {service}, account {ref}, {plan}, ₹{amt}, {days} days. {mode} "
                 "Say 'yes' or tap Confirm."),
    "mode_demo": ("Idi demo payment - asalu dabbulu transfer avvavu.",
                  "This is a demo payment - no money will be transferred."),
    "mode_upi": ("Payment {payee} ki UPI app lo meeru authorize cheyyali.",
                 "You will authorise the payment to {payee} inside your UPI app."),
    "ambiguous": ("Clear ga artham kaaledu. ₹{amt} {service} kosam 'avunu' leda 'vaddu' ani cheppandi.",
                  "I'm not sure I understood. For ₹{amt} {service}, please say 'yes' or 'no'."),
    "confirmed_demo": ("Confirm ayyindi. 'Run demo payment' button nokkandi - asalu dabbulu transfer avvavu.",
                       "Confirmed. Tap 'Run demo payment' - no real money moves."),
    "confirmed_upi": ("Confirm ayyindi. 'Pay with UPI app' button nokkandi. Payment UPI app lo meeru authorize cheyyali.",
                      "Confirmed. Tap 'Pay with UPI app'. You authorise the payment inside the UPI app."),
    "tap_button": ("Payment kosam screen lo button nokkandi. Nenu button nokkakundane payment cheyyanu.",
                   "Please tap the button on screen to continue. I won't start a payment by voice alone."),
    "denied": ("Sare, continue cheyyaledu. Vere plan kavala? {read}",
               "Okay, not continuing. Want a different plan? {read}"),
    "cancelled": ("Sare, cancel chesanu. Payment jaragaledu. Malli start cheyyali ante cheppandi.",
                  "Okay, cancelled. No payment was made. Say 'recharge' to start again."),
    "restarted": ("Sare, kotha ga start chesamu. 'Recharge' ani cheppandi.",
                  "Okay, starting fresh. Say 'recharge' to begin."),
    "done": ("Idi already complete/pending lo undi. Kotha recharge kosam 'recharge' ani cheppandi.",
             "That flow has already finished. Say 'recharge' to start a new one."),
    "unclear": ("Sorry, artham kaaledu. Konchem malli cheppagalara?",
                "Sorry, I didn't understand. Could you say that again?"),
    "empty": ("Em vinipinchaledu. Malli cheppandi leda type cheyandi.",
              "I didn't hear anything. Please try again or type instead."),
    "future": ("{svc} future extension - ee prototype lo Sun Direct DTH recharge matrame undi.",
               "{svc} is a future extension - this prototype only does Sun Direct DTH recharge."),
}

SUGGEST = {
    "IDLE": (["Naaku Sun Direct recharge cheyyali."], ["I want a Sun Direct recharge."]),
    "IDENTIFYING_INTENT": (["Sun Direct"], ["Sun Direct"]),
    "COLLECTING_SUBSCRIBER": (["Demo account use cheyyi."], ["Use the demo account."]),
    "SHOWING_PLANS": (["299 rupees plan select cheyyi.", "250 plan kavali"], ["Select the 299 rupee plan", "250 plan"]),
    "PLAN_SELECTED": (["Avunu, continue", "Vaddu"], ["Yes, continue", "No"]),
    "AWAITING_CONFIRMATION": (["Avunu", "250 plan kavali"], ["Yes", "Make it the 250 plan"]),
}


def _t(key: str, lang: str, **kw) -> str:
    return TX[key][0 if lang == "te-en" else 1].format(**kw)


def _read(plans, lang) -> str:
    return ", or ".join(f"₹{p['amount']} plan with {p['validity_days']} days validity" for p in plans)


def _payee(settings: Settings, mode: str):
    return {"name": settings.upi_merchant_name, "vpa": settings.upi_merchant_vpa} if mode == "upi_intent" else None


def _resp(s: Session, reply: str, settings: Settings, engine="rules", notices=None):
    mode, reason = effective_mode(settings)
    plans = dth.list_plans() if s.state in {"SHOWING_PLANS", "PLAN_SELECTED"} else []
    summary = None
    if s.state in {"AWAITING_CONFIRMATION"} | READY and s.selected_plan_id and s.subscriber:
        summary = dth.build_summary(dth.get_plan(s.selected_plan_id), s.subscriber, mode, _payee(settings, mode))
    sug = SUGGEST.get(s.state)
    notes = list(notices or [])
    if reason:
        notes.append(reason)
    return {
        "session_id": s.id, "state": s.state, "reply": reply, "language": s.language,
        "plans": plans, "selected_plan_id": s.selected_plan_id, "summary": summary,
        "confirmed": s.confirmed, "payment_mode": mode, "engine": engine, "notices": notes,
        "suggestions": (sug[0] if s.language == "te-en" else sug[1]) if sug else [],
    }


def _plans_msg(s, intro_key, settings, **kw):
    plans = dth.list_plans()
    return _t(intro_key, s.language, read=_read(plans, s.language), **kw)


def _select(s: Session, plan: dict, settings: Settings, engine):
    s.selected_plan_id, s.state, s.confirmed = plan["id"], "PLAN_SELECTED", False
    reply = _t("selected", s.language, provider=plan["provider"], name=s.subscriber["name"], amt=plan["amount"])
    return _resp(s, reply, settings, engine)


def _after_subscriber(s: Session, settings: Settings, engine):
    hint, s.amount_hint = s.amount_hint, None
    if hint is not None:
        plan = dth.find_plan_by_amount(hint)
        if plan:
            return _select(s, plan, settings, engine)
    s.state = "SHOWING_PLANS"
    plans = dth.list_plans()
    if hint is not None:  # amount was spoken but matches no mock plan
        return _resp(s, _t("no_plan", s.language, amt=hint, read=_read(plans, s.language)), settings, engine)
    reply = _t("plans", s.language, name=s.subscriber["name"], ref=s.subscriber["ref"], read=_read(plans, s.language))
    return _resp(s, reply, settings, engine)


def _collect(s: Session, it: Intent, settings: Settings):
    if it.amount is not None and s.amount_hint is None:
        s.amount_hint = it.amount
    if it.subscriber_ref:  # an explicit ID always wins over the word "demo" inside it
        sub = dth.get_subscriber(it.subscriber_ref)
        if not sub:
            return _resp(s, _t("sub_missing", s.language, ref=it.subscriber_ref), settings, it.engine)
        s.subscriber = sub
    elif it.use_demo:
        s.subscriber = dth.default_demo_subscriber()
    else:
        s.state = "COLLECTING_SUBSCRIBER"
        return _resp(s, _t("ask_sub", s.language), settings, it.engine)
    return _after_subscriber(s, settings, it.engine)


def _pick_plan(it: Intent):
    """Returns (plan | None, requested_but_missing_amount | None)."""
    plans = dth.list_plans()
    if it.amount is not None:
        p = dth.find_plan_by_amount(it.amount)
        return (p, None) if p else (None, it.amount)
    if it.ordinal and 1 <= it.ordinal <= len(plans):
        return plans[it.ordinal - 1], None
    return None, None


def handle(session_id, text: str, language: str, settings: Settings) -> dict:
    lang = language if language in LANGS else "te-en"
    s = get_session(session_id, lang)
    s.language = lang
    if not (text or "").strip():
        return _resp(s, _t("empty", lang), settings)

    it = get_intent_provider(settings).extract_intent(text, {"state": s.state})
    eng = it.engine

    if it.cancel:
        was_terminal = s.state in TERMINAL
        s.reset()
        return _resp(s, _t("restarted" if was_terminal else "cancelled", lang), settings, eng)

    if s.state in TERMINAL:
        if it.recharge or it.provider:
            s.reset()
        else:
            return _resp(s, _t("done", lang), settings, eng)

    fut = detect_future_service(text)
    if fut and s.state == "IDLE":
        return _resp(s, _t("future", lang, svc=fut.title()), settings, eng)

    st = s.state
    if st == "IDLE":
        if it.other_provider:
            return _resp(s, _t("unsupported", lang, p=it.other_provider), settings, eng)
        if not (it.recharge or it.provider):
            return _resp(s, _t("greet", lang), settings, eng)
        if it.amount is not None:
            s.amount_hint = it.amount
        if not it.provider:
            s.state = "IDENTIFYING_INTENT"
            return _resp(s, _t("ask_provider", lang), settings, eng)
        s.provider, s.state = dth.SUPPORTED_PROVIDER, "COLLECTING_SUBSCRIBER"
        return _collect(s, it, settings)

    if st == "IDENTIFYING_INTENT":
        if it.other_provider:
            return _resp(s, _t("unsupported", lang, p=it.other_provider), settings, eng)
        if it.provider:
            s.provider, s.state = dth.SUPPORTED_PROVIDER, "COLLECTING_SUBSCRIBER"
            return _collect(s, it, settings)
        return _resp(s, _t("ask_provider", lang), settings, eng)

    if st == "COLLECTING_SUBSCRIBER":
        return _collect(s, it, settings)

    if st == "SHOWING_PLANS":
        plan, missing = _pick_plan(it)
        if plan:
            return _select(s, plan, settings, eng)
        if missing is not None:
            return _resp(s, _plans_msg(s, "no_plan", settings, amt=missing), settings, eng)
        return _resp(s, _plans_msg(s, "ask_plan", settings), settings, eng)

    cur = dth.get_plan(s.selected_plan_id) if s.selected_plan_id else None

    if st in {"PLAN_SELECTED", "AWAITING_CONFIRMATION"} | READY:
        plan, missing = _pick_plan(it)
        if missing is not None:
            s.state, s.selected_plan_id, s.confirmed = "SHOWING_PLANS", None, False
            return _resp(s, _plans_msg(s, "no_plan", settings, amt=missing), settings, eng)
        if plan and plan["id"] != s.selected_plan_id:  # user corrected the plan/amount
            return _select(s, plan, settings, eng)
        if it.deny:
            s.state, s.selected_plan_id, s.confirmed = "SHOWING_PLANS", None, False
            return _resp(s, _plans_msg(s, "denied", settings), settings, eng)
        mode, _ = effective_mode(settings)

        if st == "PLAN_SELECTED":
            if it.affirm:
                s.state = "AWAITING_CONFIRMATION"
                mline = _t("mode_demo", lang) if mode == "demo" else _t("mode_upi", lang, payee=settings.upi_merchant_name)
                reply = _t("readback", lang, service=dth.SERVICE_NAME, ref=s.subscriber["ref"], plan=cur["name"],
                           amt=cur["amount"], days=cur["validity_days"], mode=mline)
                return _resp(s, reply, settings, eng)
            return _resp(s, _t("ask_continue", lang, amt=cur["amount"]), settings, eng)

        if st == "AWAITING_CONFIRMATION":
            if it.affirm:
                s.confirmed = True
                s.state = "DEMO_PAYMENT" if mode == "demo" else "PAYMENT_HANDOFF"
                return _resp(s, _t("confirmed_demo" if mode == "demo" else "confirmed_upi", lang), settings, eng)
            return _resp(s, _t("ambiguous", lang, amt=cur["amount"], service=dth.SERVICE_NAME), settings, eng)

        return _resp(s, _t("tap_button", lang), settings, eng)  # READY states: only the button moves forward

    s.reset()
    return _resp(s, _t("unclear", lang), settings, eng)
