import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.payments.upi import build_upi_uri

c = TestClient(app)
ENV = ["PAYMENT_MODE", "UPI_MERCHANT_VPA", "UPI_MERCHANT_NAME", "UPI_MERCHANT_VERIFIED", "SARVAM_API_KEY",
       "LLM_PROVIDER", "LLM_API_KEY"]


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for k in ENV:
        monkeypatch.delenv(k, raising=False)


def say(text, sid=None, lang="te-en"):
    r = c.post("/api/conversation/message", json={"session_id": sid, "text": text, "language": lang})
    assert r.status_code == 200
    return r.json()


def to_confirmation():
    r = say("Naaku Sun Direct recharge cheyyali.")
    assert r["state"] == "COLLECTING_SUBSCRIBER" and "subscriber ID" in r["reply"]
    sid = r["session_id"]
    r = say("Demo account use cheyyi.", sid)
    assert r["state"] == "SHOWING_PLANS" and len(r["plans"]) == 2 and "₹250" in r["reply"] and "₹299" in r["reply"]
    r = say("299 rupees plan select cheyyi.", sid)
    assert r["state"] == "PLAN_SELECTED" and r["selected_plan_id"] == "SD299"
    r = say("Avunu, continue", sid)
    assert r["state"] == "AWAITING_CONFIRMATION" and r["summary"]["amount"] == 299
    return sid


def test_health_without_keys():
    h = c.get("/health").json()
    assert h["status"] == "ok"
    assert not h["capabilities"]["stt"]["configured"]
    assert h["capabilities"]["payment"]["effective"] == "demo"
    assert h["capabilities"]["llm"]["mode"] == "deterministic-rules"


def test_stt_tts_not_configured_is_explicit():
    r = c.post("/api/speech/transcribe", files={"audio": ("a.webm", b"123", "audio/webm")})
    assert r.status_code == 503 and "not configured" in r.json()["detail"]["message"]
    r = c.post("/api/speech/synthesize", json={"text": "hi"})
    assert r.status_code == 503


def test_full_demo_flow_and_labelling():
    sid = to_confirmation()
    r = say("Avunu", sid)
    assert r["state"] == "DEMO_PAYMENT" and r["confirmed"]
    p = c.post("/api/payments/prepare", json={"session_id": sid}).json()
    assert p["upi"]["available"] is False and "DEMO MODE" in p["summary"]["disclosure"]
    tid = p["transaction"]["transaction_id"]
    d = c.post("/api/payments/demo", json={"transaction_id": tid}).json()["transaction"]
    assert d["status"] == "DEMO_COMPLETE" and "no money was transferred" in d["status_label"]
    assert d["verified"] is False and d["recharge_executed"] is False
    assert c.post("/api/payments/demo", json={"transaction_id": tid}).status_code == 409


def test_missing_subscriber_asks_followup():
    r = say("Sun Direct recharge")
    assert r["state"] == "COLLECTING_SUBSCRIBER"
    r2 = say("SD-DEMO-9999", r["session_id"])
    assert "dorakaledu" in r2["reply"] and r2["state"] == "COLLECTING_SUBSCRIBER"


def test_only_valid_plans_and_misheard_amount_recovery():
    r = say("Sun Direct recharge demo account")
    sid = r["session_id"]
    r = say("350 plan", sid)
    assert r["state"] == "SHOWING_PLANS" and r["selected_plan_id"] is None and "ledu" in r["reply"]
    r = say("first one", sid)
    assert r["selected_plan_id"] == "SD250"


def test_amount_correction_at_confirmation():
    sid = to_confirmation()
    r = say("no, 250 plan kavali", sid)
    assert r["state"] == "PLAN_SELECTED" and r["selected_plan_id"] == "SD250" and not r["confirmed"]


@pytest.mark.parametrize("utt", ["hmm", "yes 250 not 299", "maybe later", "Avunu kaadu"])
def test_ambiguous_confirmation_does_not_proceed(utt):
    sid = to_confirmation()
    r = say(utt, sid)
    assert r["state"] != "DEMO_PAYMENT" and not r["confirmed"]
    assert c.post("/api/payments/prepare", json={"session_id": sid}).status_code == 409


def test_prepare_requires_confirmation_but_accepts_button():
    sid = to_confirmation()
    assert c.post("/api/payments/prepare", json={"session_id": sid}).status_code == 409
    ok = c.post("/api/payments/prepare", json={"session_id": sid, "explicit_confirm": True})
    assert ok.status_code == 200 and ok.json()["transaction"]["amount"] == 299


def test_client_cannot_inject_amount():
    sid = to_confirmation()
    r = c.post("/api/payments/prepare", json={"session_id": sid, "explicit_confirm": True, "amount": 1})
    assert r.json()["transaction"]["amount"] == 299


def test_cancel_before_payment():
    sid = to_confirmation()
    r = say("cancel", sid)
    assert r["state"] == "IDLE" and "No payment" in r["reply"] or "Payment jaragaledu" in r["reply"]
    assert c.post("/api/payments/prepare", json={"session_id": sid}).status_code == 409


def test_unsupported_provider_and_future_service():
    assert "support cheyyadam ledu" in say("Tata Play recharge cheyyali")["reply"]
    assert "future extension" in say("electricity bill pay cheyyali")["reply"]


def test_upi_requires_valid_configuration(monkeypatch):
    monkeypatch.setenv("PAYMENT_MODE", "upi_intent")
    assert c.get("/health").json()["capabilities"]["payment"]["effective"] == "demo"
    sid = to_confirmation()
    p = c.post("/api/payments/prepare", json={"session_id": sid, "explicit_confirm": True}).json()
    assert p["upi"]["available"] is False


def test_upi_handoff_is_never_reported_as_success(monkeypatch):
    monkeypatch.setenv("PAYMENT_MODE", "upi_intent")
    monkeypatch.setenv("UPI_MERCHANT_VPA", "test.merchant@examplebank")  # placeholder for the test only
    monkeypatch.setenv("UPI_MERCHANT_NAME", "Test Merchant")
    monkeypatch.setenv("UPI_MERCHANT_VERIFIED", "true")
    sid = to_confirmation()
    r = say("Avunu", sid)
    assert r["state"] == "PAYMENT_HANDOFF"
    p = c.post("/api/payments/prepare", json={"session_id": sid}).json()
    assert p["upi"]["available"] and p["upi"]["uri"].startswith("upi://pay?pa=test.merchant%40examplebank")
    assert "am=299.00" in p["upi"]["uri"] and "cu=INR" in p["upi"]["uri"]
    tid = p["transaction"]["transaction_id"]
    h = c.post(f"/api/payments/{tid}/handoff").json()["transaction"]
    assert h["status"] == "PAYMENT_PENDING" and h["verified"] is False
    k = c.post(f"/api/payments/{tid}/check").json()["transaction"]
    assert k["status"] == "PAYMENT_NOT_VERIFIED" and "not verified" in k["status_label"]
    assert k["status"] != "PAYMENT_VERIFIED" and k["recharge_executed"] is False


def test_upi_uri_is_encoded():
    u = build_upi_uri("a@b", "Name & Co", 299, "x y&z=1")
    assert "&z=1" not in u and "Name%20%26%20Co" in u


def test_validate_selection_endpoint():
    ok = c.post("/api/dth/validate-selection", json={"provider": "Sun Direct", "plan_id": "SD299", "subscriber_ref": "sd demo 1001"})
    assert ok.json()["valid"]
    bad = c.post("/api/dth/validate-selection", json={"provider": "Dish TV", "plan_id": "XX", "subscriber_ref": "nope"})
    assert not bad.json()["valid"] and len(bad.json()["errors"]) == 3


def test_english_language_and_empty_input():
    r = say("I want a Sun Direct recharge", lang="en")
    assert "subscriber ID" in r["reply"] and "Sure" in r["reply"]
    assert "didn't hear" in say("   ", lang="en")["reply"]
