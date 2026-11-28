"""Routes a request to a service. Only DTH is implemented; others are future extensions."""
import re

FUTURE = {
    "electricity": r"electricity|current bill|bijli|కరెంట్|విద్యుత్",
    "shopping": r"shopping|compare product|product compar|order online",
}


def detect_future_service(text: str):
    t = (text or "").lower()
    for name, pat in FUTURE.items():
        if re.search(pat, t):
            return name
    return None


def route(service_key: str):
    if service_key == "dth":
        from . import dth_recharge
        return dth_recharge
    return None
