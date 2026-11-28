"""Intent extraction behind a provider interface.

RuleIntentProvider is deterministic and needs no keys (the demo path).
LlmIntentProvider (Anthropic/OpenAI) only supplies *semantic flags*; amounts and subscriber refs always come
from regex on the user's own text, so an LLM cannot invent a number. The LLM never calls payment/recharge code.
"""
import json
import re
from dataclasses import dataclass, field
from typing import Optional

import httpx

from ..config import Settings

TOKEN_RE = re.compile(r"[A-Za-z0-9\u20B9\u0C00-\u0C7F]+")

AFFIRM = {"yes", "yeah", "yep", "ok", "okay", "sare", "sari", "avunu", "avnu", "ounu", "confirm", "continue",
          "proceed", "correct", "sure", "haan", "అవును", "సరే", "ఔను", "కన్ఫర్మ్", "కంటిన్యూ"}
DENY = {"no", "nope", "not", "vaddu", "vadhu", "kadu", "kaadu", "kaadhu", "kadhu", "wait", "aagandi", "ledu", "వద్దు", "కాదు", "ఆగండి", "లేదు"}
CANCEL = {"cancel", "restart", "reset", "stop", "quit", "exit", "raddu", "radhu", "రద్దు", "క్యాన్సిల్"}
OTHER_PROVIDERS = ["tata play", "tataplay", "tata sky", "dish tv", "dishtv", "airtel digital", "d2h", "videocon"]
SUN_PATTERNS = ["sun direct", "sundirect", "sun dth", "సన్ డైరెక్ట్", "సన్డైరెక్ట్"]
RECHARGE_WORDS = ["recharge", "rechage", "రీఛార్జ్", "రీచార్జ్", "రీఛార్జి", "renew"]
DEMO_WORDS = ["demo", "డెమో"]
ORD = {"first": 1, "1st": 1, "okati": 1, "modati": 1, "ఒకటి": 1, "మొదటి": 1,
       "second": 2, "2nd": 2, "rendu": 2, "rendo": 2, "రెండు": 2, "రెండవ": 2}
SUBREF_RE = re.compile(r"sd[\s-]?demo[\s-]?(\d{4})", re.I)
LONGNUM_RE = re.compile(r"\b\d{8,12}\b")
AMOUNT_RE = re.compile(r"(?<![\d])(\d{2,4})(?![\d])")


@dataclass
class Intent:
    recharge: bool = False
    cancel: bool = False
    affirm: bool = False
    deny: bool = False
    provider: Optional[str] = None
    other_provider: Optional[str] = None
    amount: Optional[int] = None
    subscriber_ref: Optional[str] = None
    use_demo: bool = False
    ordinal: Optional[int] = None
    engine: str = "rules"


def _extract_ref_and_amount(text: str):
    ref = None
    work = text
    m = SUBREF_RE.search(work)
    if m:
        ref = f"SD-DEMO-{m.group(1)}"
        work = work[:m.start()] + " " + work[m.end():]
    else:
        m = LONGNUM_RE.search(work)
        if m:
            ref = m.group(0)
            work = work[:m.start()] + " " + work[m.end():]
    amt = AMOUNT_RE.search(work.replace("\u20B9", " "))
    return ref, (int(amt.group(1)) if amt else None)


class RuleIntentProvider:
    name = "rules"

    def extract_intent(self, message: str, context: dict) -> Intent:
        text = (message or "").strip()
        low = text.lower()
        tokens = [t.lower() for t in TOKEN_RE.findall(text)]
        tokset = set(tokens)
        it = Intent(engine="rules")
        it.cancel = bool(tokset & CANCEL) or "start over" in low
        it.recharge = any(w in low for w in RECHARGE_WORDS)
        if any(p in low for p in SUN_PATTERNS):
            it.provider = "Sun Direct"
        for p in OTHER_PROVIDERS:
            if p in low:
                it.other_provider = p.title()
        it.use_demo = any(w in low for w in DEMO_WORDS)
        it.subscriber_ref, it.amount = _extract_ref_and_amount(text)
        has_digit = any(ch.isdigit() for ch in text)
        it.deny = bool(tokset & DENY) and not it.cancel
        # Strict affirm: short, has an affirmative token, no denial, no numbers (so "yes 250 not 299" never confirms).
        it.affirm = bool(tokset & AFFIRM) and not it.deny and not has_digit and len(tokens) <= 6 and not it.cancel
        for t in tokens:
            if t in ORD:
                it.ordinal = ORD[t]
                break
        if it.ordinal is None and len(tokens) == 1 and tokens[0] in {"1", "2"}:
            it.ordinal = int(tokens[0])
            it.amount = None
        return it


SYSTEM_PROMPT = (
    "You classify one user message in a Telugu-English (or English) DTH recharge voice assistant. "
    "Reply with ONLY a JSON object, no prose, with boolean keys recharge, cancel, affirm, deny, use_demo; "
    "provider (\"Sun Direct\" or null); other_provider (string or null); ordinal (1, 2 or null). "
    "affirm is true only for a clear, short 'yes/continue/confirm' with no numbers and no objection. "
    "Do not output amounts or account ids."
)


class LlmIntentProvider:
    def __init__(self, settings: Settings):
        self.s = settings
        self.name = settings.llm_provider
        self._rules = RuleIntentProvider()

    def _call(self, message: str, context: dict) -> dict:
        user = json.dumps({"state": context.get("state"), "message": message}, ensure_ascii=False)
        if self.s.llm_provider == "anthropic":
            r = httpx.post("https://api.anthropic.com/v1/messages", timeout=8,
                           headers={"x-api-key": self.s.llm_api_key, "anthropic-version": "2023-06-01"},
                           json={"model": self.s.llm_model, "max_tokens": 200, "system": SYSTEM_PROMPT,
                                 "messages": [{"role": "user", "content": user}]})
            r.raise_for_status()
            raw = "".join(b.get("text", "") for b in r.json().get("content", []))
        else:  # openai
            r = httpx.post("https://api.openai.com/v1/chat/completions", timeout=8,
                           headers={"Authorization": f"Bearer {self.s.llm_api_key}"},
                           json={"model": self.s.llm_model, "response_format": {"type": "json_object"},
                                 "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                                              {"role": "user", "content": user}]})
            r.raise_for_status()
            raw = r.json()["choices"][0]["message"]["content"]
        raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
        return json.loads(raw)

    def extract_intent(self, message: str, context: dict) -> Intent:
        base = self._rules.extract_intent(message, context)
        try:
            d = self._call(message, context)
            it = Intent(engine="llm")
            for k in ("recharge", "cancel", "affirm", "deny", "use_demo"):
                setattr(it, k, bool(d.get(k, False)))
            it.provider = "Sun Direct" if d.get("provider") == "Sun Direct" else None
            it.other_provider = d.get("other_provider") if isinstance(d.get("other_provider"), str) else None
            o = d.get("ordinal")
            it.ordinal = o if o in (1, 2) else None
            # numbers / ids only from regex on the user's own text
            it.amount, it.subscriber_ref = base.amount, base.subscriber_ref
            if base.amount is not None or base.subscriber_ref:
                it.affirm = False
            return it
        except Exception:
            base.engine = "rules (LLM unavailable, fell back)"
            return base


def get_intent_provider(s: Settings):
    if s.llm_provider in {"anthropic", "openai"} and s.llm_api_key and s.llm_model:
        return LlmIntentProvider(s)
    return RuleIntentProvider()
