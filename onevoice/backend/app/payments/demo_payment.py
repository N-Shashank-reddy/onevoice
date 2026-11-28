DEMO_LABEL = "Demo payment successful - no money was transferred"


def complete(txn: dict) -> dict:
    txn["status"] = "DEMO_COMPLETE"
    txn["status_label"] = DEMO_LABEL
    txn["executed_mode"] = "demo"
    txn["verified"] = False          # a simulation is never "verified"
    txn["recharge_executed"] = False  # no real recharge happened
    txn["notice"] = "Simulated only. No real payment or Sun Direct recharge took place."
    return txn
