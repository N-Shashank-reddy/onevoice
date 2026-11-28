"""Backend-controlled conversation state machine.

The intent provider only *interprets* text. Every transition, plan lookup and amount is decided here,
against local mock data. Nothing in this module calls payment or recharge execution (see api/payments.py).
"""
import uuid
from dataclasses import dataclass
from typing import Optional

from ..config import Settings
from ..models.schemas import LANGS, REGION_OF
from ..payments.upi import effective_mode
from ..services import dth_recharge as dth
from ..services import pitch
from ..services.router import detect_future_service
from . import copy
from .intent import Intent, get_intent_provider
from .numbers import speechify

TERMINAL = {"DEMO_COMPLETE", "PAYMENT_PENDING", "PAYMENT_VERIFIED", "PAYMENT_NOT_VERIFIED", "RECHARGE_PENDING"}
READY = {"DEMO_PAYMENT", "PAYMENT_HANDOFF"}


@dataclass
class Session:
    id: str
    state: str = "IDLE"
    language: str = "te-en"
    region: str = "telugu"  # which regional pack family we are shopping in (follows the language)
    provider: Optional[str] = None
    subscriber: Optional[dict] = None
    amount_hint: Optional[int] = None
    selected_plan_id: Optional[str] = None
    confirmed: bool = False
    transaction_id: Optional[str] = None
    pref_months: Optional[int] = None  # remembered while we narrow the choice ("3 months" ... then "HD")
    pref_hd: Optional[bool] = None

    def reset(self):
        self.state, self.provider, self.subscriber = "IDLE", None, None
        self.amount_hint, self.selected_plan_id = None, None
        self.confirmed, self.transaction_id = False, None
        self.pref_months = self.pref_hd = None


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


def _t(key: str, lang: str, **kw) -> str:
    return copy.t(key, lang, **kw)


def _payee(settings: Settings, mode: str):
    return {"name": settings.upi_merchant_name, "vpa": settings.upi_merchant_vpa} if mode == "upi_intent" else None


def _resp(s: Session, reply: str, settings: Settings, engine="rules", notices=None):
    mode, reason = effective_mode(settings)
    plans = dth.list_plans(region=s.region) if s.state in {"SHOWING_PLANS", "PLAN_SELECTED"} else []
    summary = None
    if s.state in {"AWAITING_CONFIRMATION"} | READY and s.selected_plan_id and s.subscriber:
        summary = dth.build_summary(dth.get_plan(s.selected_plan_id), s.subscriber, mode, _payee(settings, mode))
    notes = list(notices or [])
    if reason:
        notes.append(reason)
    chip_plans = plans or (dth.list_plans(region=s.region) if s.state == "AWAITING_CONFIRMATION" else [])
    return {
        "session_id": s.id, "state": s.state, "reply": reply,
        # `reply` is what is shown (digits); `speech` is what the TTS voice is given (amounts as native-script words)
        "speech": speechify(reply, s.language),
        "language": s.language, "region": s.region,
        "plans": dth.public_plans(plans), "selected_plan_id": s.selected_plan_id, "summary": summary,
        "confirmed": s.confirmed, "payment_mode": mode, "engine": engine, "notices": notes,
        "suggestions": copy.suggestions(s.state, s.language, chip_plans),
    }


def _plans_msg(s: Session, lead_key: Optional[str], settings: Settings, **kw) -> str:
    """Optional lead sentence + the shopkeeper-style pitch for this region's plans."""
    plans = dth.list_plans(region=s.region)
    lead = _t(lead_key, s.language, **kw) if lead_key else ""
    return (lead + "\n" if lead else "") + pitch.plans_pitch(plans, s.language)


def _select(s: Session, plan: dict, settings: Settings, engine):
    s.selected_plan_id, s.state, s.confirmed = plan["id"], "PLAN_SELECTED", False
    s.pref_months = s.pref_hd = None
    return _resp(s, pitch.selected_pitch(plan, s.language), settings, engine)


def _after_subscriber(s: Session, settings: Settings, engine):
    hint, s.amount_hint = s.amount_hint, None
    if hint is not None:
        plan = dth.find_plan_by_amount(hint, region=s.region)
        if plan:
            return _select(s, plan, settings, engine)
    s.state = "SHOWING_PLANS"
    plans = dth.list_plans(region=s.region)
    if hint is not None:  # amount was spoken but matches no mock plan
        return _resp(s, _t("no_plan", s.language, amt=hint, read=pitch.amounts_read(plans)), settings, engine)
    reply = _t("plans_intro", s.language, ref=s.subscriber["ref"]) + "\n" + pitch.plans_pitch(plans, s.language)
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


@dataclass
class Pick:
    plan: Optional[dict] = None
    missing: Optional[int] = None   # an amount was asked for that no plan has
    ask: Optional[tuple] = None     # (copy key, kwargs): a follow-up question to narrow the choice


def _pick_plan(it: Intent, region: str) -> Pick:
    """Resolve what the user asked for against this region's real plans: amount, then position, then duration/HD."""
    plans = dth.list_plans(region=region)
    if it.amount is not None:
        p = dth.find_plan_by_amount(it.amount, region=region)
        return Pick(plan=p) if p else Pick(missing=it.amount)
    if it.ordinal and 1 <= it.ordinal <= len(plans):
        return Pick(plan=plans[it.ordinal - 1])
    if it.months is not None or it.hd is not None:
        c = [p for p in plans if (it.months is None or p["months"] == it.months) and (it.hd is None or p["hd"] == it.hd)]
        if len(c) == 1:
            return Pick(plan=c[0])
        if len(c) > 1:
            if it.months is None:
                return Pick(ask=("ask_months", {}))
            regular = next((p for p in c if not p["hd"]), None)
            hd = next((p for p in c if p["hd"]), None)
            if regular and hd:
                return Pick(ask=("ask_quality", {"a": regular["amount"], "b": hd["amount"]}))
    return Pick()


def _set_region(s: Session, lang: str, text: str):
    if lang in REGION_OF:
        s.region = REGION_OF[lang]
        return
    low = text.lower()  # English mode: follow an explicit mention, otherwise keep what we had
    if "kannada" in low or "ಕನ್ನಡ" in text:
        s.region = "kannada"
    elif "telugu" in low or "తెలుగు" in text:
        s.region = "telugu"


def handle(session_id, text: str, language: str, settings: Settings) -> dict:
    lang = language if language in LANGS else "te-en"
    s = get_session(session_id, lang)
    s.language = lang
    _set_region(s, lang, text or "")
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
        return _resp(s, _t("future", lang, svc=copy.FUTURE_NAMES[fut][copy.idx(lang)]), settings, eng)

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
        # merge with what was already said while narrowing down ("3 months" ... "HD")
        it.months = it.months if it.months is not None else s.pref_months
        it.hd = it.hd if it.hd is not None else s.pref_hd
        pick = _pick_plan(it, s.region)
        s.pref_months, s.pref_hd = (it.months, it.hd) if pick.ask else (None, None)
        if pick.plan:
            return _select(s, pick.plan, settings, eng)
        if pick.missing is not None:
            plans = dth.list_plans(region=s.region)
            return _resp(s, _t("no_plan", lang, amt=pick.missing, read=pitch.amounts_read(plans)), settings, eng)
        if pick.ask:
            return _resp(s, _t(pick.ask[0], lang, **pick.ask[1]), settings, eng)
        return _resp(s, _plans_msg(s, "ask_plan", settings), settings, eng)

    cur = dth.get_plan(s.selected_plan_id) if s.selected_plan_id else None

    if st in {"PLAN_SELECTED", "AWAITING_CONFIRMATION"} | READY:
        pick = _pick_plan(it, s.region)
        if pick.missing is not None:
            s.state, s.selected_plan_id, s.confirmed = "SHOWING_PLANS", None, False
            plans = dth.list_plans(region=s.region)
            return _resp(s, _t("no_plan", lang, amt=pick.missing, read=pitch.amounts_read(plans)), settings, eng)
        if pick.plan and pick.plan["id"] != s.selected_plan_id:  # user corrected the plan/amount
            return _select(s, pick.plan, settings, eng)
        if pick.ask:
            return _resp(s, _t(pick.ask[0], lang, **pick.ask[1]), settings, eng)
        if it.deny:
            s.state, s.selected_plan_id, s.confirmed = "SHOWING_PLANS", None, False
            return _resp(s, _plans_msg(s, "denied", settings), settings, eng)
        mode, _ = effective_mode(settings)

        if st == "PLAN_SELECTED":
            if it.affirm:
                s.state = "AWAITING_CONFIRMATION"
                mline = _t("mode_demo", lang) if mode == "demo" else _t("mode_upi", lang, payee=settings.upi_merchant_name)
                reply = _t("readback", lang, service=copy.SERVICE[copy.idx(lang)], ref=s.subscriber["ref"],
                           plan=pitch.pack_phrase(cur, lang), amt=cur["amount"], days=cur["validity_days"], mode=mline)
                return _resp(s, reply, settings, eng)
            return _resp(s, _t("ask_continue", lang, amt=cur["amount"]), settings, eng)

        if st == "AWAITING_CONFIRMATION":
            if it.affirm:
                s.confirmed = True
                s.state = "DEMO_PAYMENT" if mode == "demo" else "PAYMENT_HANDOFF"
                return _resp(s, _t("confirmed_demo" if mode == "demo" else "confirmed_upi", lang), settings, eng)
            return _resp(s, _t("ambiguous", lang, amt=cur["amount"], service=copy.SERVICE[copy.idx(lang)]), settings, eng)

        return _resp(s, _t("tap_button", lang), settings, eng)  # READY states: only the button moves forward

    s.reset()
    return _resp(s, _t("unclear", lang), settings, eng)
