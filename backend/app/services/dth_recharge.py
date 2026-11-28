"""Sun Direct DTH recharge service (MOCK data only). All amounts come from plans.json."""
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Optional

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SUPPORTED_PROVIDER = "Sun Direct"
SERVICE_NAME = "Sun Direct DTH recharge"


@lru_cache(maxsize=1)
def _plans() -> list:
    return json.loads((DATA_DIR / "plans.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _subscribers() -> list:
    return json.loads((DATA_DIR / "subscribers.json").read_text(encoding="utf-8"))


def list_plans(provider: str = SUPPORTED_PROVIDER, region: Optional[str] = None) -> list:
    """Plans for a provider, optionally only one regional pack family ("telugu" / "kannada")."""
    return [p for p in _plans() if p["provider"].lower() == provider.lower() and (region is None or p["region"] == region)]


def get_plan(plan_id: str) -> Optional[dict]:
    return next((p for p in _plans() if p["id"] == plan_id), None)


def find_plan_by_amount(amount: int, provider: str = SUPPORTED_PROVIDER, region: Optional[str] = None) -> Optional[dict]:
    return next((p for p in list_plans(provider, region) if p["amount"] == amount), None)


def saving_vs_monthly(plan: dict) -> int:
    """Rupees saved by this multi-month plan compared with buying the same pack month by month (0 if none)."""
    if plan["months"] <= 1:
        return 0
    monthly = next((p for p in list_plans(plan["provider"], plan["region"])
                    if p["months"] == 1 and p["hd"] == plan["hd"]), None)
    return max(0, monthly["amount"] * plan["months"] - plan["amount"]) if monthly else 0


def _norm_ref(ref: str) -> str:
    return re.sub(r"[\s\-_]", "", ref or "").upper()


def get_subscriber(ref: str) -> Optional[dict]:
    n = _norm_ref(ref)
    return next((s for s in _subscribers() if _norm_ref(s["ref"]) == n), None)


def public_plans(plans: list) -> list:
    """Plans as sent to the UI: the stored fields plus the computed saving vs month-by-month."""
    return [{**p, "saving": saving_vs_monthly(p)} for p in plans]


def default_demo_subscriber() -> dict:
    return next(s for s in _subscribers() if s.get("is_default_demo"))


def validate_selection(provider: str, plan_id: str, subscriber_ref: str):
    """Returns (ok, errors, plan, subscriber). Backend is the source of truth."""
    errors = []
    if (provider or "").strip().lower() != SUPPORTED_PROVIDER.lower():
        errors.append("Unsupported provider. This demo supports Sun Direct only.")
    plan = get_plan(plan_id)
    if plan is None:
        errors.append("Unknown plan.")
    elif plan["provider"].lower() != (provider or "").strip().lower():
        errors.append("Plan does not belong to the selected provider.")
    sub = get_subscriber(subscriber_ref)
    if sub is None:
        errors.append("Subscriber reference not found in demo data.")
    return (not errors, errors, plan, sub)


def build_summary(plan: dict, sub: dict, mode: str, payee: Optional[dict] = None) -> dict:
    if mode == "upi_intent" and payee:
        disclosure = (f"You will pay {payee['name']} ({payee['vpa']}) inside your UPI app. "
                      "Opening the UPI app does not by itself prove payment or complete the recharge.")
    else:
        disclosure = "DEMO MODE - simulated payment. No money will be transferred and no real recharge happens."
    return {
        "service": SERVICE_NAME,
        "account_ref": sub["ref"],
        "account_name": sub["name"],
        "plan_id": plan["id"],
        "plan_name": plan["name"],
        "amount": plan["amount"],
        "validity_days": plan["validity_days"],
        "mode": mode,
        "payee": payee,
        "disclosure": disclosure,
        "data_notice": "Sample/demo plan data - not a live Sun Direct offer.",
    }
