import time
import uuid

TRANSACTIONS: dict = {}
_MAX = 1000


def create(session_id, plan, sub, mode) -> dict:
    if len(TRANSACTIONS) >= _MAX:
        TRANSACTIONS.pop(next(iter(TRANSACTIONS)))
    tid = "OV-" + uuid.uuid4().hex[:12].upper()
    txn = {
        "transaction_id": tid, "session_id": session_id, "provider": plan["provider"],
        "plan_id": plan["id"], "plan_name": plan["name"], "amount": plan["amount"],
        "account_ref": sub["ref"], "mode": mode, "status": "PREPARED",
        "status_label": "Prepared - awaiting user action", "verified": False,
        "recharge_executed": False, "created_at": time.time(),
    }
    TRANSACTIONS[tid] = txn
    return txn
