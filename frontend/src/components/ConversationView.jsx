import { useEffect, useRef } from "react";

export default function ConversationView({ messages, onEdit, busy, lang }) {
  const box = useRef(null);
  const example = { "te-en": "నాకు సన్ డైరెక్ట్ రీఛార్జ్ చేయాలి", "kn-en": "ನನಗೆ ಸನ್ ಡೈರೆಕ್ಟ್ ರೀಚಾರ್ಜ್ ಮಾಡಬೇಕು", en: "I want a Sun Direct recharge." }[lang];
  // Scroll only the chat box itself - never the page - so the payment sheet at the top is not pushed out of view.
  useEffect(() => { const b = box.current; if (b) b.scrollTop = b.scrollHeight; }, [messages, busy]);
  const lastVoice = [...messages].map((m, i) => ({ m, i })).reverse().find((x) => x.m.role === "user" && x.m.voice)?.i;

  return (
    <section className="convo" ref={box} aria-label="Conversation" aria-live="polite">
      {messages.length === 0 && (
        <p className="empty">Tap the microphone and say what you need, or type below. Try: <em>{example}</em></p>
      )}
      {messages.map((m, i) => (
        <div key={i} className={`bubble bubble-${m.role}`}>
          <span className="who">{m.role === "user" ? (m.voice ? "You said" : "You typed") : "OneVoice"}</span>
          <p className="msg" lang={m.role === "user" ? undefined : lang === "kn-en" ? "kn" : lang === "en" ? "en" : "te"}>{m.text}</p>
          {m.role === "user" && m.voice && i === lastVoice && (
            <button type="button" className="link" onClick={() => onEdit(m.text)}>Not right? Edit and resend</button>
          )}
        </div>
      ))}
      {busy && <div className="bubble bubble-bot"><span className="who">OneVoice</span><p className="dots" aria-label="Thinking">...</p></div>}
    </section>
  );
}
