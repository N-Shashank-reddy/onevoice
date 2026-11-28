# OneVoice

**Speak naturally. Get things done.** A voice-first Telugu / Kannada / English Sun Direct DTH recharge prototype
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

Pick a language at the top right (Telugu, Kannada or English). Replies are written in the language's own script, and
the voice is given native-script text with prices spoken as words, so it sounds regional rather than like English
read out in a Telugu accent.

Telugu: `నాకు సన్ డైరెక్ట్ రీఛార్జ్ చేయాలి` (or the romanised `Naaku Sun Direct recharge cheyyali.`)

1. Say/type the request -> asks for a subscriber ID or the demo account
2. `డెమో అకౌంట్ వాడండి` / `Demo account use cheyyi.` -> **explains the plans like a shopkeeper**: "take this 3-month Telugu
   pack, it has these channels, price ...; or if you want HD, take this one ...", then offers the monthly plans
3. Choose by **price** (`699`, `రెండు వందల యాభై`), by **duration / quality** (`3 నెలల`, `HD`, `3 nelalu`), or tap a card
   (if you give only one of duration/quality it asks the other: "regular or HD?")
4. `అవును` -> reads back service, account, plan and amount -> say `అవును` or tap **Confirm**
5. The **review / payment buttons pop up pinned at the top of the screen**; tap **Run demo payment** ->
   "Demo payment successful - no money was transferred"

Kannada: `ನನಗೆ ಸನ್ ಡೈರೆಕ್ಟ್ ರೀಚಾರ್ಜ್ ಮಾಡಬೇಕು` -> `ಡೆಮೊ ಖಾತೆ ಬಳಸಿ` -> same flow with Kannada packs (Udaya, Colors Kannada ...).

Also try: `no`, `cancel`, `Tata Play recharge`, an ambiguous reply like `hmm`, a price that does not exist (`350`).

> Plans, prices and **channel lists are fictional sample data** (real channel names are used only as illustrative
> examples). They are not live Sun Direct offers.

## Configuration (`.env`, all optional - see `.env.example`)

- **Speech**: set `SARVAM_API_KEY` to enable microphone transcription and spoken replies (`te-IN`, `kn-IN`, `en-IN`).
  To change the voice set `SARVAM_TTS_SPEAKER` (check Sarvam's docs for the speakers your model supports). Without it the UI says
  "Speech service not configured", text input stays available, and replies use the browser's built-in voice
  (labelled as a fallback in code; quality for Telugu depends on your device).
- **LLM**: `LLM_PROVIDER=anthropic|openai` + `LLM_API_KEY`. The LLM only classifies intent; amounts and account IDs
  always come from regex on your own words, and the backend state machine controls every action.
- **Payments**: `PAYMENT_MODE=demo` (default). `upi_intent` enables a UPI deep-link only when a valid
  `UPI_MERCHANT_VPA`, `UPI_MERCHANT_NAME` and `UPI_MERCHANT_VERIFIED=true` are all set - otherwise it falls back to demo.
  Even then, opening a UPI app is **never** reported as success: the app shows "UPI app opened - payment not verified yet"
  and "Payment status not verified", because no gateway/server-side verification is integrated.

## Live demo on Render (optional)

`render.yaml` + `Dockerfile.render` deploy the whole app as one web service. On render.com: **New -> Blueprint** ->
pick this repo -> **Apply**. Do **not** add `SARVAM_API_KEY` or an LLM key to a public deployment (no rate limiting);
without keys it runs in demo mode with the browser's voice. The free tier sleeps when idle (first load can be slow).

## Tests

```bash
# backend (33 tests, no keys needed)
cd backend && pip install -r requirements.txt && python -m pytest -q

# frontend UI tests: start the backend first (uvicorn app.main:app --port 8000), then
cd frontend && npm install && VITE_API_BASE=http://localhost:8000 npm test
```

## Layout

`backend/app/{api,agent,speech,services,payments,data,models}` - see `OneVoice_Round2_Build_Spec.md` (audit log at the bottom)
for the requirement-by-requirement status, deviations and known gaps.

## Safety

OneVoice never asks for or stores a UPI PIN, OTP, password or card detail. The frontend never supplies an amount; the
backend looks it up from the selected plan. The LLM cannot trigger payment or recharge.
