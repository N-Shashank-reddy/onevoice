import { useCallback, useEffect, useRef, useState } from "react";
import ConversationView from "./components/ConversationView.jsx";
import PaymentOptions from "./components/PaymentOptions.jsx";
import PlanCard from "./components/PlanCard.jsx";
import RechargeSummary from "./components/RechargeSummary.jsx";
import StatusMessage from "./components/StatusMessage.jsx";
import TextComposer from "./components/TextComposer.jsx";
import VoiceButton from "./components/VoiceButton.jsx";
import { browserRecognitionSupported, useVoiceInput } from "./hooks/useVoiceInput.js";
import * as api from "./services/api.js";
import { speak, stopSpeaking } from "./services/speak.js";

const READY = ["DEMO_PAYMENT", "PAYMENT_HANDOFF"];
const LANGS = [
  { id: "te-en", label: "Telugu-English (తెలుగు)" },
  { id: "kn-en", label: "Kannada-English (ಕನ್ನಡ)" },
  { id: "en", label: "English" },
];
const START_PROMPT = {
  "te-en": "నాకు సన్ డైరెక్ట్ రీఛార్జ్ చేయాలి",
  "kn-en": "ನನಗೆ ಸನ್ ಡೈರೆಕ್ಟ್ ರೀಚಾರ್ಜ್ ಮಾಡಬೇಕು",
  en: "I want a Sun Direct recharge.",
};

export default function App() {
  const [health, setHealth] = useState(null);
  const [lang, setLang] = useState("te-en");
  const [messages, setMessages] = useState([]);
  const [turn, setTurn] = useState(null);
  const [payment, setPayment] = useState(null);
  const [txn, setTxn] = useState(null);
  const [busy, setBusy] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [muted, setMuted] = useState(false);
  const [notice, setNotice] = useState(null);
  const [draft, setDraft] = useState("");
  const sid = useRef(null);
  const sheet = useRef(null);
  const langRef = useRef(lang);
  langRef.current = lang;

  useEffect(() => {
    api.getHealth().then(setHealth).catch(() => setNotice({ kind: "error", text: "Cannot reach the OneVoice server. Start the backend, then reload." }));
  }, []);

  const caps = health?.capabilities;
  const ttsLive = !!caps?.tts.configured;
  const sttLive = !!caps?.stt.configured;

  const say = useCallback(async (text) => {
    if (muted) return;
    setSpeaking(true);
    const via = await speak(text, langRef.current, ttsLive, () => setSpeaking(false));
    if (via === "none") setSpeaking(false);
  }, [muted, ttsLive]);

  const preparePay = async (explicit) => {
    try {
      const p = await api.preparePayment(sid.current, explicit);
      setPayment(p);
      setTxn(p.transaction);
      setTurn((t) => (t ? { ...t, confirmed: true, state: p.transaction.mode === "upi_intent" ? "PAYMENT_HANDOFF" : "DEMO_PAYMENT" } : t));
    } catch (e) {
      setNotice({ kind: "error", text: e.message });
    }
  };

  const send = useCallback(async (text, voice = false) => {
    setNotice(null);
    setDraft("");
    stopSpeaking();
    setMessages((m) => [...m, { role: "user", text, voice }]);
    setBusy(true);
    try {
      const r = await api.sendMessage({ session_id: sid.current, text, language: langRef.current, input_mode: voice ? "voice" : "text" });
      sid.current = r.session_id;
      setTurn(r);
      setMessages((m) => [...m, { role: "bot", text: r.reply }]);
      if (r.state === "IDLE") { setPayment(null); setTxn(null); }
      if (READY.includes(r.state)) await preparePay(false);
      say(r.speech || r.reply);  // `speech` = native-script wording with amounts as words, so the voice sounds regional
    } catch (e) {
      setNotice({ kind: "error", text: e.message });
    } finally {
      setBusy(false);
    }
  }, [say]); // eslint-disable-line react-hooks/exhaustive-deps

  const onAudio = useCallback(async (blob) => {
    setBusy(true);
    try {
      const { transcript } = await api.transcribe(blob, langRef.current);
      if (!transcript) { setNotice({ kind: "warn", text: "I couldn't make out any words. Please try again, or type." }); setBusy(false); return; }
      setBusy(false);
      await send(transcript, true);
    } catch (e) {
      setBusy(false);
      setNotice({ kind: e.code === "stt_not_configured" ? "warn" : "error", text: e.message });
    }
  }, [send]);

  const onBrowserText = useCallback((t) => send(t, true), [send]);
  // Provider STT (Sarvam) when configured; otherwise the browser's own recognition, clearly labelled as a fallback.
  const sttMode = sttLive ? "recorder" : "browser";
  const voice = useVoiceInput({ onAudio, onText: onBrowserText, mode: sttMode, language: lang });
  const phase = voice.listening ? "listening" : busy ? "processing" : speaking ? "speaking" : "idle";

  const onMic = () => {
    if (phase === "listening") return voice.stop();
    if (phase === "speaking") { stopSpeaking(); setSpeaking(false); return; }
    if (phase === "idle") {
      if (!health) {
        setNotice({ kind: "warn", text: "Still connecting to the OneVoice server. Try again in a moment." });
        return;
      }
      if (!sttLive && !browserRecognitionSupported) {
        setNotice({ kind: "warn", text: "Speech service not configured, and this browser has no built-in speech recognition. Use Chrome or Edge, or type below." });
        return;
      }
      stopSpeaking();
      voice.start();
    }
  };

  const restart = () => {
    voice.cancel();
    stopSpeaking();
    setSpeaking(false);
    sid.current = null;
    setMessages([]); setTurn(null); setPayment(null); setTxn(null); setNotice(null); setDraft("");
  };

  const confirmByButton = async () => { setBusy(true); await preparePay(true); setBusy(false); };

  const act = async (fn) => {
    setBusy(true);
    try {
      const r = await fn();
      setTxn(r.transaction);
      return r;
    } catch (e) {
      setNotice({ kind: "error", text: e.message });
    } finally {
      setBusy(false);
    }
  };
  const onDemo = () => act(() => api.runDemoPayment(txn.transaction_id));
  const onCheck = () => act(() => api.checkPayment(txn.transaction_id));
  const onUpi = async () => {
    const r = await act(() => api.markHandoff(txn.transaction_id));
    if (r) window.location.href = payment.upi.uri;
  };

  const mode = turn?.payment_mode || caps?.payment.effective || "demo";
  const showSummary = turn?.summary && ["AWAITING_CONFIRMATION", ...READY].includes(turn.state);
  const showPay = payment && txn && (READY.includes(turn?.state) || ["DEMO_COMPLETE", "PAYMENT_PENDING", "PAYMENT_NOT_VERIFIED"].includes(turn?.state) || txn.status !== "PREPARED");
  const started = messages.length > 0;
  const showSheet = !!(showSummary || showPay);

  // When the review / payment buttons appear, pop them up at the top of the screen instead of leaving them below the chat.
  useEffect(() => {
    if (!showSheet) return;
    window.scrollTo({ top: 0, behavior: "smooth" });
    sheet.current?.focus({ preventScroll: true });
  }, [showSheet, turn?.confirmed, txn?.status]);

  return (
    <div className="app">
      <header className="top">
        <div>
          <h1>OneVoice</h1>
          <p className="tag">Speak naturally. Get things done.</p>
        </div>
        <div className="top-ctl">
          <label className="sr" htmlFor="lang">Language</label>
          <select id="lang" value={lang} onChange={(e) => setLang(e.target.value)}>
            {LANGS.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
          </select>
          <button type="button" className="btn btn-sm" onClick={() => { setMuted(!muted); stopSpeaking(); setSpeaking(false); }} aria-pressed={muted}>{muted ? "Voice replies off" : "Voice replies on"}</button>
        </div>
      </header>

      <div className="badges" aria-label="Service status">
        <span className={`badge ${mode === "demo" ? "badge-demo" : "badge-real"}`}>{mode === "demo" ? "DEMO MODE - no real money" : "UPI handoff enabled"}</span>
        <span className="badge">Sample Sun Direct data</span>
        {health && <span className="badge">{sttLive ? "Speech: Sarvam" : browserRecognitionSupported ? "Speech: browser fallback" : "Speech: unavailable - type"}</span>}
        {health && <span className="badge">{caps.llm.configured ? "AI: live" : "AI: demo rules"}</span>}
      </div>

      {showSheet && (
        <div className="paysheet" ref={sheet} tabIndex={-1} role="region" aria-label="Payment" aria-live="polite">
          {showSummary && <RechargeSummary summary={turn.summary} confirmed={turn.confirmed} busy={busy} onConfirm={confirmByButton} onChange={() => send("no")} />}
          {showPay && <PaymentOptions payment={payment} txn={txn} busy={busy} onDemo={onDemo} onUpi={onUpi} onCheck={onCheck} />}
        </div>
      )}

      {notice && <StatusMessage kind={notice.kind}>{notice.text}</StatusMessage>}
      {voice.error && <StatusMessage kind="warn">{voice.error}</StatusMessage>}
      {health && !sttLive && browserRecognitionSupported && !started && <StatusMessage kind="info">Voice uses your browser's built-in recognition (Sarvam is not configured). It needs internet and works best in Chrome or Edge. Tap the mic once, speak, and pause.</StatusMessage>}
      {turn?.notices?.map((n, i) => <StatusMessage key={i} kind="info">{n}</StatusMessage>)}

      <main>
        <ConversationView messages={messages} busy={busy && !voice.listening} onEdit={setDraft} lang={lang} />

        {turn?.plans?.length > 0 && (
          <section className="plans" aria-label="Available plans">
            <p className="muted">Sample demo plans and channel lists - not live Sun Direct offers. Tap one, or say what you want (for example the price, or "3 months" / "HD").</p>
            {turn.plans.map((p) => (
              <PlanCard key={p.id} plan={p} lang={lang} selected={turn.selected_plan_id === p.id} disabled={busy} onSelect={(pl) => send(`₹${pl.amount}`)} />
            ))}
          </section>
        )}

      </main>

      <footer className="dock">
        {turn?.suggestions?.length > 0 && !busy && (
          <div className="chips" aria-label="Suggested replies">
            {turn.suggestions.map((s) => <button key={s} type="button" className="chip" lang={lang === "te-en" ? "te" : lang === "kn-en" ? "kn" : "en"} onClick={() => send(s)}>{s}</button>)}
          </div>
        )}
        {!started && (
          <div className="chips" aria-label="Start with an example">
            <button type="button" className="chip" lang={lang === "te-en" ? "te" : lang === "kn-en" ? "kn" : "en"} onClick={() => send(START_PROMPT[lang])}>
              {START_PROMPT[lang]}
            </button>
          </div>
        )}
        <VoiceButton phase={phase} onClick={onMic} disabled={phase === "processing"} />
        <TextComposer value={draft} onChange={setDraft} onSend={(t) => send(t)} disabled={busy || voice.listening} />
        <button type="button" className="link restart" onClick={restart}>{started ? "Cancel and restart" : "Reset"}</button>
        <p className="muted fine">OneVoice never asks for your UPI PIN, OTP or passwords. Don't share them here.</p>
      </footer>
    </div>
  );
}
