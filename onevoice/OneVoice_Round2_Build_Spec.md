# OneVoice — Round 2 Build Specification

**Hackathon:** Scaler × Wispr Flow — India Runs on Voice  
**Theme:** Everyday Access for All  
**Prototype focus:** Telugu-English voice-first DTH recharge  
**Product promise:** Speak naturally in your preferred language. OneVoice guides you through a digital service without making you navigate multiple screens.

---

## 1. What to build

Build a mobile-first web application called **OneVoice**. Its primary task must be completed mainly through voice:

1. User speaks a DTH recharge request.
2. OneVoice transcribes the speech and shows the recognized text.
3. The backend identifies the intent, provider, amount and missing details.
4. OneVoice asks conversational follow-up questions.
5. The backend retrieves matching plans from local mock data.
6. User selects a plan by voice or text.
7. OneVoice reads back the provider, subscriber/account reference, plan and amount.
8. User explicitly confirms.
9. OneVoice hands off to a UPI payment app (PhonePe, Google Pay or another supported UPI app) when a valid payment configuration exists.
10. The app handles the return from the payment app and reports only what can be verified.
11. For the hackathon's offline/demo mode, provide a clearly labelled simulated payment path. Never represent a simulated payment as a real payment or recharge.

This is a **working prototype**, not a production recharge platform. The DTH plans, subscriber lookup and recharge execution may use mock data. Voice capture, transcription integration, conversation handling, plan selection, confirmation and the app's own transaction state should be real working code.

## 2. Scope: keep it focused

### Required core flow

- Sun Direct DTH recharge (mock service data)
- Telugu-English code-mixed voice input
- Text input fallback
- Speech-to-text (STT)
- Conversational clarification
- Plan retrieval and selection
- Text-to-speech (TTS) response
- Explicit confirmation
- UPI app handoff demonstration
- Simulated payment/recharge fallback
- Clear status and error handling

### Optional extensions

Do not build these before the DTH flow works end to end:

- Shopping/product comparison
- Electricity bill lookup/payment
- Other DTH providers
- Hindi, Tamil, Kannada and English UI/locales

Show optional services as future extensions only if time permits. Do not let them distract from the primary flow.

## 3. Recommended technology

| Layer | Suggested technology | Responsibility |
|---|---|---|
| Frontend | React + Vite | Mobile-first interface and voice controls |
| Backend | Python + FastAPI | Conversation orchestration and service APIs |
| Speech-to-text | Sarvam AI (or another Indian-language STT provider) | Convert speech to text |
| Text-to-speech | Sarvam AI (or another Indian-language TTS provider) | Speak assistant responses |
| LLM | GPT or Claude, behind a provider adapter | Interpret natural language and manage dialogue |
| Data | Local JSON initially; PostgreSQL only if needed | Mock subscribers, plans and demo transactions |
| Containerization | Docker + Docker Compose | Reproducible local startup |

Keep the application usable at startup without API keys. The home screen and demo workflow must load even if external AI credentials are absent.

### Provider adapters

Keep provider-specific code behind small interfaces, for example:

- `SpeechToTextProvider.transcribe(audio, language_hint)`
- `TextToSpeechProvider.synthesize(text, language)`
- `ConversationProvider.extract_intent(message, conversation_context)`

If a key is missing or a provider is unavailable:

- Show a clear message such as `Speech service not configured`.
- Keep text input available.
- Provide a deterministic demo conversation path so judges can test the DTH workflow without secrets.
- Never silently pretend that live STT/TTS/LLM processing occurred when it did not.

## 4. Suggested repository structure

```text
onevoice/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── VoiceButton.jsx
│   │   │   ├── TextComposer.jsx
│   │   │   ├── ConversationView.jsx
│   │   │   ├── PlanCard.jsx
│   │   │   ├── RechargeSummary.jsx
│   │   │   ├── PaymentOptions.jsx
│   │   │   └── StatusMessage.jsx
│   │   ├── services/
│   │   │   └── api.js
│   │   ├── hooks/
│   │   │   └── useVoiceInput.js
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── Dockerfile
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   │   ├── conversation.py
│   │   │   ├── plans.py
│   │   │   └── payments.py
│   │   ├── agent/
│   │   │   ├── intent.py
│   │   │   └── conversation.py
│   │   ├── speech/
│   │   │   ├── stt.py
│   │   │   └── tts.py
│   │   ├── services/
│   │   │   ├── router.py
│   │   │   └── dth_recharge.py
│   │   ├── payments/
│   │   │   ├── upi.py
│   │   │   └── demo_payment.py
│   │   ├── data/
│   │   │   ├── plans.json
│   │   │   └── subscribers.json
│   │   └── models/
│   │       └── schemas.py
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

You may simplify this structure. Keep modules separate enough that speech, intent handling, DTH plan lookup and payment handoff are not all mixed into one file.

## 5. User experience and screen requirements

### Home screen

- Product name: **OneVoice**
- Tagline: **Speak naturally. Get things done.**
- Large microphone button labelled **Speak to OneVoice**
- Text input as an alternative
- Language selector, with Telugu-English as the default demo mode
- Conversation transcript
- Clear listening, processing and speaking indicators
- Cancel/restart control
- Mobile-first responsive layout

Do not make users fill out a long form. Ask for one missing detail at a time in conversation.

### Conversation behavior

Example:

**User:** "Naaku Sun Direct recharge cheyyali."

**OneVoice:** "Sure! Mee subscriber ID cheppandi, leda demo account use cheyyala?"

**User:** "Demo account use cheyyi."

**OneVoice:** "Okay. Mee account kosam available plans chupisthanu."

Show plan cards and read the options aloud.

**OneVoice:** "₹250 plan with 30 days validity, or ₹299 plan with 30 days validity. Renditilo edi kavali?"

**User:** "299 rupees plan select cheyyi."

**OneVoice:** "Sun Direct demo account ki ₹299 plan select chesaru. Continue cheyyala?"

After the user selects continue, show the payment summary and ask for explicit confirmation before opening a payment app.

## 6. DTH mock data

Use clearly fictional demo subscriber data and sample plans. Do not use real customer information.

Example plan data:

```json
[
  {
    "id": "SD250",
    "provider": "Sun Direct",
    "name": "Demo Value Pack",
    "amount": 250,
    "validity_days": 30,
    "description": "Sample demo plan"
  },
  {
    "id": "SD299",
    "provider": "Sun Direct",
    "name": "Demo Family Pack",
    "amount": 299,
    "validity_days": 30,
    "description": "Sample demo plan"
  }
]
```

Label all plans as sample/demo data in the interface and pitch. Do not imply that these are current live Sun Direct offers.

## 7. UPI handoff: PhonePe / Google Pay

### Important distinction

The prototype should demonstrate a **UPI app handoff**, not pretend to be a payment gateway.

A UPI payment intent can ask the user's device to open an installed UPI app. The user must review the payment details and authorize payment inside that app using its own secure flow.

OneVoice must never collect or store:

- UPI PIN
- OTP
- Payment passwords
- Card PIN or banking credentials

Never ask the user to share these details in the chat or voice conversation.

### Before opening a UPI app

Show a clear confirmation summary:

- Service: Sun Direct DTH recharge
- Demo subscriber/account reference
- Selected plan
- Amount
- Payee/merchant name and verified UPI ID, if a legitimate payment integration has been configured
- A statement explaining whether this is a real payment or a demo

Require an explicit user action such as **Continue to UPI app**. A spoken confirmation can be accepted only if the app clearly reads back the exact amount and service first. Do not open a payment app based solely on an ambiguous request.

### UPI intent format

For a legitimate merchant integration, a UPI deep link commonly follows this shape:

```text
upi://pay?pa=MERCHANT_VPA&pn=MERCHANT_NAME&am=299.00&cu=INR&tn=SunDirectRecharge
```

Parameters:

- `pa`: verified merchant UPI ID (payee VPA)
- `pn`: merchant/payee name
- `am`: amount in INR
- `cu`: currency, usually INR
- `tn`: transaction note

Build the URI with a URL-encoding library. Do not concatenate untrusted user text directly into a URI.

**Do not invent a merchant VPA or use a personal UPI ID.** A real payment requires a valid, authorized merchant/payee setup and a real service-provider/recharge arrangement. A UPI deep link by itself does not perform the DTH recharge.

### Choosing PhonePe or Google Pay

On supported Android devices, a generic UPI intent may show compatible UPI apps for the user to choose from. If you implement app-specific schemes, verify the current scheme and platform behavior before relying on them. Do not promise that a particular app will open on every device.

For the prototype:

1. Provide a **Pay with UPI app** action only when valid merchant configuration is present.
2. On supported mobile devices, launch the UPI intent.
3. If no compatible app is available, show a helpful fallback message.
4. On desktop or unsupported browsers, explain that UPI app handoff is available on a compatible mobile device.
5. Include a separate **Run demo payment** option for judges and local testing.

### Payment result and return handling

Do not treat the fact that the UPI app opened as proof of payment.

Do not mark a payment as successful merely because:

- The user tapped the UPI button.
- The app was launched.
- The browser returned to OneVoice.
- The user says "I paid."

A production-grade integration needs a trusted payment provider/gateway or merchant-side verification of the transaction. A client-side UPI return/deep-link response is not, by itself, authoritative proof of settlement.

For this hackathon prototype:

- If using mock mode, label the result **Demo payment successful — no money was transferred**.
- If using a real authorized payment provider, show success only after server-side verification using that provider's documented mechanism.
- If the result cannot be verified, show **Payment status not verified** and let the user retry or check status.
- Do not automatically trigger a DTH recharge unless an authorized DTH service integration confirms that it is supported.

### Recommended prototype payment modes

Use an explicit configuration flag:

- `PAYMENT_MODE=demo` (default): no external payment app and no real money. Demonstrate the confirmation and simulated completion.
- `PAYMENT_MODE=upi_intent`: enabled only when a verified merchant VPA and an authorized payment/recharge setup are configured.

The app must start safely with `PAYMENT_MODE=demo` and no secrets.

## 8. Backend workflow and safety rules

Use a simple state machine rather than relying entirely on free-form LLM output.

Suggested states:

```text
IDLE
  -> IDENTIFYING_INTENT
  -> COLLECTING_SUBSCRIBER
  -> SHOWING_PLANS
  -> PLAN_SELECTED
  -> AWAITING_CONFIRMATION
  -> PAYMENT_HANDOFF or DEMO_PAYMENT
  -> PAYMENT_PENDING / PAYMENT_VERIFIED / PAYMENT_NOT_VERIFIED
  -> RECHARGE_PENDING / DEMO_COMPLETE
```

Rules:

1. Validate provider, plan ID, amount and subscriber reference on the backend.
2. Never trust an amount supplied by the frontend; look it up from the selected plan.
3. Require explicit confirmation before payment handoff.
4. Allow the user to cancel at any point before payment.
5. Do not store OTPs, UPI PINs or payment credentials.
6. Do not claim that a real recharge succeeded without authoritative service confirmation.
7. Keep demo and real-payment states visually distinct.
8. Ask the user to repeat only the unclear part if speech recognition is uncertain.
9. Preserve the recognized transcript so users can correct mistakes.
10. Do not let an LLM directly call payment or recharge execution. The backend must validate and control those actions.

## 9. Suggested API endpoints

Keep the API small:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/conversation/message` | Process text/transcribed message |
| POST | `/api/speech/transcribe` | Transcribe uploaded audio |
| POST | `/api/speech/synthesize` | Generate assistant audio |
| GET | `/api/dth/plans` | Retrieve mock plans |
| POST | `/api/dth/validate-selection` | Validate selected plan/account |
| POST | `/api/payments/prepare` | Prepare a payment summary/UPI intent |
| POST | `/api/payments/demo` | Run a clearly labelled demo payment |
| GET | `/api/payments/{transaction_id}` | Retrieve payment status |

The frontend should call the backend for plan and transaction logic. Do not hardcode the whole conversation as a sequence of frontend messages.

## 10. Docker and startup requirements

The repository must include:

- `docker-compose.yml`
- Frontend Dockerfile
- Backend Dockerfile
- `.env.example`
- `.gitignore`
- README with exact startup commands

The app must start without API keys. Example local setup:

```bash
docker compose up --build
```

Document the local frontend and backend URLs in the README. Add a health endpoint and make sure the frontend can reach the backend in the Docker network.

Do not commit `.env`, API keys, private credentials, real subscriber data or payment secrets.

## 11. Testing checklist

Before submitting, test these cases:

- App starts with no API keys.
- Home screen loads on desktop and mobile.
- Text-based demo flow works even if STT is not configured.
- Microphone permission denial is handled gracefully.
- Telugu-English speech transcript is displayed when STT is configured.
- User can correct a misheard amount.
- Missing subscriber details trigger a follow-up question.
- Only valid mock plans are shown.
- User can select a plan by voice or text.
- Incorrect or ambiguous confirmation does not proceed.
- User can cancel before payment.
- Demo payment is visibly labelled as simulated.
- UPI handoff is available only with valid configuration.
- Opening a UPI app is not reported as payment success.
- Payment status is not marked successful without trusted verification.
- No OTP or UPI PIN is requested or stored.
- Docker Compose starts the project from a fresh clone.

Ask a friend to clone the public GitHub repository and run the documented command on their machine.

## 12. Three-minute demo video outline

**0:00–0:20 — Problem**

Show how a user who is more comfortable speaking Telugu can struggle with text-heavy digital service flows.

**0:20–0:45 — Start conversation**

Say: "Naaku Sun Direct recharge cheyyali." Show the transcript and OneVoice's spoken follow-up.

**0:45–1:30 — Complete the flow**

Use the demo subscriber, retrieve sample plans, select the ₹299 plan and show the summary.

**1:30–2:00 — Payment confirmation**

Show the explicit confirmation screen. Demonstrate the demo payment path. If a legitimate UPI setup is available, demonstrate the UPI app handoff without exposing private payment information.

**2:00–2:30 — Language and recovery**

Demonstrate a Telugu-English follow-up, correction of a misunderstood amount, or text fallback.

**2:30–3:00 — Architecture and impact**

Briefly explain STT, conversation handling, DTH service routing, TTS and the opportunity to extend the same pattern to other everyday services.

## 13. Pitch deck points

Cover the four items requested by the hackathon:

1. **Problem and solution:** Regional-language users face friction when everyday services require typing and navigating text-heavy apps. OneVoice provides a voice-first conversational interface.
2. **Who it is for and potential reach:** Start with Telugu-speaking users who prefer voice interaction, including older adults and first-time digital-service users. Present any user estimates as assumptions unless supported by a cited source.
3. **Dependencies and resilience:** Explain the STT, TTS and LLM providers; disclose costs and API dependency risks; describe text fallback, mock mode and provider adapters.
4. **Launch plan:** Pilot with a small group of Telugu-speaking families and users in the local community; observe task completion, recognition errors and trust; improve before expanding to other languages and services.

## 14. Definition of done

The prototype is ready when a new user can open OneVoice, speak or type a DTH recharge request, receive a relevant follow-up, view sample plans, select one, review the exact amount, explicitly confirm and complete a clearly labelled demo transaction. If a legitimate payment integration is configured, the app may hand off to a UPI app, but it must never claim payment success without trusted verification.

**Build one reliable voice-first workflow. Do not spend the remaining time building a full super-app.**


---
---

# AUDIT LOG (appended by Claude — original spec above is unmodified)

This section is updated on every build or change. Newest entry first. Each entry lists what changed, which spec clauses it
touches, how it was verified, and what is **not** verified.

## Change log

### v0.1.0 — 2026-11-27 — Initial build
**Changed:** Created the full project from sections 1–11 of this spec (backend, frontend, Docker, README, tests).
**Files added:** 52 including seven empty `__init__.py` and `package-lock.json` (see "File inventory", which omits those).
**Bugs found by my own tests and fixed before delivery:**
1. A typed ID such as `SD-DEMO-9999` was treated as "use the demo account" because it contains the word "demo". Fix: an explicit ID now takes priority over the word "demo" (`agent/conversation.py::_collect`).
2. The Telugu spelling `kaadu` ("no") was not in the denial list, so `Avunu kaadu` ("yes, no") confirmed. Fix: added `kaadu/kaadhu/kadhu` (`agent/intent.py`).

## Verification status (be sceptical of anything not in the "verified" column)

| Check | Result | How |
|---|---|---|
| Backend unit/flow tests | **19/19 pass** | `cd backend && python -m pytest -q` |
| Backend starts and answers with no keys | **Verified** | live `uvicorn` run; `/health` and a conversation turn returned correct JSON |
| Frontend compiles | **Verified** | `npm run build` (Vite) succeeded |
| `docker compose up --build` from a fresh clone | **NOT RUN** | No Docker in my build environment. Files are written to spec but unexecuted. §11 requires a friend to run this. |
| UI in a real browser (layout, mic, plan cards, mobile) | **NOT RUN** | I compiled the UI but did not open or screenshot it. |
| Microphone permission denial handling | **Code written, not exercised** | `hooks/useVoiceInput.js` |
| Sarvam STT/TTS live calls | **NOT TESTED** | No API key. Endpoint shapes were written from my recollection of Sarvam's public docs; they may need adjustment. |
| LLM adapter (Anthropic/OpenAI) live calls | **NOT TESTED** | No key. Falls back to rules on any error and labels `engine` accordingly. |
| UPI deep link on a real Android device | **NOT TESTED** | URI building and encoding are unit-tested; launching an app is not. |
| Accessibility / keyboard audit | **NOT DONE** | Focus styles, ARIA labels and reduced-motion are present but unaudited. |

## Requirement traceability

| Spec § | Requirement | Status | Where / note |
|---|---|---|---|
| 1.1–1.2 | Speak request; show recognised text | Partial | Mic → `/api/speech/transcribe` → transcript shown. Needs `SARVAM_API_KEY`; untested live. |
| 1.3 | Backend identifies intent/provider/amount/missing details | Done | `agent/intent.py`, `agent/conversation.py` |
| 1.4 | Conversational follow-ups, one at a time | Done | State machine; tested |
| 1.5 | Plans from local mock data | Done | `data/plans.json`, `services/dth_recharge.py` |
| 1.6 | Select plan by voice or text | Done | Text/voice message or tap a plan card (sends a message; backend decides) |
| 1.7 | Read back provider, account, plan, amount | Done | `readback` reply + summary card |
| 1.8 | Explicit confirmation | Done | Spoken "yes" after readback, or Confirm button; ambiguous input rejected (tested) |
| 1.9 | UPI app handoff when valid config exists | Done (untested on device) | `payments/upi.py`, `api/payments.py` |
| 1.10 | Report only what can be verified | Done | `PAYMENT_VERIFIED` is **never** set; see Deviations |
| 1.11 | Labelled simulated payment | Done | "Demo payment successful - no money was transferred" |
| 2 | Scope: Sun Direct only; extras not built | Done | Electricity/shopping and other DTH providers get a "future extension / unsupported" reply. Hindi/Tamil/Kannada not built. |
| 3 | Works with no keys; provider adapters; no faking live AI | Done | Adapters in `speech/`, `agent/intent.py`; `/health` and UI badges show what is live |
| 4 | Repo structure | Done with additions | See Deviations |
| 5 | Home screen elements | Done (unviewed) | Name, tagline, big mic "Speak to OneVoice", text input, language selector (Telugu-English default, English), transcript, listening/processing/speaking states, cancel/restart |
| 6 | Mock data, labelled as sample | Done | Fictional accounts `SD-DEMO-1001/1002`; "Sample demo plan" tags |
| 7 | UPI rules (no PIN/OTP, summary first, no invented VPA, `PAYMENT_MODE`) | Done | Default `demo`; `upi_intent` falls back to demo unless VPA format, name and `UPI_MERCHANT_VERIFIED=true` are all set |
| 8 | State machine and 10 safety rules | Done | Rule 10: the LLM only returns intent flags; numbers/IDs come from regex on the user's text; payment code is reachable only via payment endpoints |
| 9 | API endpoints | Done + 2 extra | `/health`, `/api/conversation/message`, `/api/speech/transcribe`, `/api/speech/synthesize`, `/api/dth/plans`, `/api/dth/validate-selection`, `/api/payments/prepare`, `/api/payments/demo`, `/api/payments/{id}`. Extra: `POST /api/payments/{id}/handoff`, `POST /api/payments/{id}/check` |
| 10 | Docker, `.env.example`, `.gitignore`, README | Written, Docker unexecuted | |
| 11 | Testing checklist | See below | |
| 12–13 | Demo video / pitch deck | **Not in scope of this build** | Not produced |

### §11 testing checklist
| Item | Status |
|---|---|
| App starts with no API keys | Verified (live run + tests) |
| Home screen loads desktop/mobile | Compiled only; not viewed |
| Text demo flow works without STT | Verified (tests) |
| Mic permission denial handled | Code only |
| Telugu-English transcript shown when STT configured | Not testable without key |
| User can correct a misheard amount | Verified (tests: unknown amount, and mid-confirmation correction) |
| Missing subscriber triggers follow-up | Verified |
| Only valid mock plans shown | Verified |
| Select plan by voice or text | Verified (text); voice path depends on STT |
| Ambiguous confirmation doesn't proceed | Verified (`hmm`, `yes 250 not 299`, `maybe later`, `Avunu kaadu`) |
| Cancel before payment | Verified |
| Demo payment visibly labelled | Verified |
| UPI handoff only with valid config | Verified |
| Opening UPI app not reported as success | Verified (status stays `PAYMENT_PENDING`) |
| Never marked successful without trusted verification | Verified (`PAYMENT_VERIFIED` unreachable) |
| No OTP/UPI PIN requested or stored | Verified by inspection (no such fields or prompts exist) |
| Docker Compose from fresh clone | **Not run** |

## Deviations from the spec and known limitations
1. **Added files** not in the suggested tree: `backend/app/api/speech.py` (needed for the speech endpoints), `backend/app/payments/store.py`, `backend/app/config.py`, `frontend/nginx.conf`, `backend/tests/test_flow.py`.
2. **Two extra endpoints** (`/handoff`, `/check`) to record "UPI app launched" and "status check" without ever claiming success.
3. **Spoken confirmation does not execute payment.** A spoken "yes" only marks the order confirmed; the user must still tap **Run demo payment** / **Pay with UPI app**. Chosen deliberately for safety; a voice-only payment trigger can be added if you want it.
4. **`PAYMENT_VERIFIED` and `RECHARGE_PENDING` states exist in the vocabulary but are unreachable** — no payment gateway or authorised DTH recharge integration exists, so the app can never claim a real payment or recharge.
5. **Browser voice fallback:** if Sarvam TTS isn't configured, replies are spoken with the browser's built-in `speechSynthesis` (not a pretend-Sarvam voice). Telugu quality depends on the device; users can mute.
6. **Telugu understanding is limited:** rules handle Latin-script code-mixed text (as in the spec's examples) plus a small set of Telugu-script words. Spoken-out Telugu number words (e.g. "రెండు వందల యాభై") are **not** parsed into amounts; digits are.
7. **STT language hint:** Telugu-English uses `te-IN`, English uses `en-IN`. Code-mixed accuracy is unmeasured.
8. **State is in memory** (sessions and demo transactions are lost on backend restart). Acceptable for a prototype; no database was added.
9. **Replies are Telugu written in Latin script** (matching the spec's examples). Sarvam's pronunciation of romanised Telugu is untested.
10. **Plan data is only two plans** (SD250, SD299), exactly as in the spec example.

## File inventory (v0.1.0)
```
.env.example  .gitignore  README.md  docker-compose.yml  OneVoice_Round2_Build_Spec.md
backend/  Dockerfile  requirements.txt  tests/test_flow.py
  app/  main.py  config.py
    api/ conversation.py plans.py speech.py payments.py
    agent/ intent.py conversation.py
    speech/ stt.py tts.py
    services/ router.py dth_recharge.py
    payments/ upi.py demo_payment.py store.py
    data/ plans.json subscribers.json
    models/ schemas.py
frontend/  Dockerfile nginx.conf package.json package-lock.json vite.config.js index.html
  src/ main.jsx App.jsx styles.css
    components/ VoiceButton TextComposer ConversationView PlanCard RechargeSummary PaymentOptions StatusMessage (.jsx)
    hooks/ useVoiceInput.js    services/ api.js speak.js
```

## How to keep this log honest
Each future change gets a new entry above "v0.1.0" with: what changed, files touched, spec clauses affected, how it was verified, and what remains unverified.
