# OneVoice

**Speak naturally. Get things done.** A voice-first, Telugu-English Sun Direct DTH recharge prototype
(Scaler x Wispr Flow - India Runs on Voice, Round 2).

> **This is a prototype.** Plans and subscribers are fictional sample data, not live Sun Direct offers.
> The default payment is a **simulated demo** - no money moves and no real recharge happens.

## Run it (no API keys needed)

```bash
docker compose up --build
```

| What | URL |
|---|---|
| App (open this) | http://localhost:5173 |
| API health | http://localhost:8000/health |
| API docs | http://localhost:8000/docs |

Without Docker:

```bash
# terminal 1
cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload --port 8000
# terminal 2
cd frontend && npm install && npm run dev        # http://localhost:5173 (proxies /api to :8000)
```

## Try the demo flow (works with no keys, via text or the suggestion chips)

1. `Naaku Sun Direct recharge cheyyali.` -> asks for a subscriber ID or demo account
2. `Demo account use cheyyi.` -> shows the two sample plans
3. `299 rupees plan select cheyyi.` -> asks to continue
4. `Avunu, continue` -> reads back service, account, plan, amount -> say `Avunu` or tap **Confirm**
5. Tap **Run demo payment** -> "Demo payment successful - no money was transferred"

Also try: `no, 250 plan kavali` (correct the amount), `cancel`, `Tata Play recharge`, an ambiguous reply like `hmm`.

## Configuration (`.env`, all optional - see `.env.example`)

- **Speech**: set `SARVAM_API_KEY` to enable microphone transcription and spoken replies. Without it the UI says
  "Speech service not configured", text input stays available, and replies use the browser's built-in voice
  (labelled as a fallback in code; quality for Telugu depends on your device).
- **LLM**: `LLM_PROVIDER=anthropic|openai` + `LLM_API_KEY`. The LLM only classifies intent; amounts and account IDs
  always come from regex on your own words, and the backend state machine controls every action.
- **Payments**: `PAYMENT_MODE=demo` (default). `upi_intent` enables a UPI deep-link only when a valid
  `UPI_MERCHANT_VPA`, `UPI_MERCHANT_NAME` and `UPI_MERCHANT_VERIFIED=true` are all set - otherwise it falls back to demo.
  Even then, opening a UPI app is **never** reported as success: the app shows "UPI app opened - payment not verified yet"
  and "Payment status not verified", because no gateway/server-side verification is integrated.

## Tests

```bash
cd backend && pip install -r requirements.txt && python -m pytest -q
```

## Layout

`backend/app/{api,agent,speech,services,payments,data,models}` - see `OneVoice_Round2_Build_Spec.md` (audit log at the bottom)
for the requirement-by-requirement status, deviations and known gaps.

## Safety

OneVoice never asks for or stores a UPI PIN, OTP, password or card detail. The frontend never supplies an amount; the
backend looks it up from the selected plan. The LLM cannot trigger payment or recharge.
