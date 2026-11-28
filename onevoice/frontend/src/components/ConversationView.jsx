import { useEffect, useRef } from "react";

export default function ConversationView({ messages, onEdit, busy }) {
  const end = useRef(null);
  useEffect(() => { end.current?.scrollIntoView({ block: "end", behavior: "smooth" }); }, [messages, busy]);
  const lastVoice = [...messages].map((m, i) => ({ m, i })).reverse().find((x) => x.m.role === "user" && x.m.voice)?.i;

  return (
    <section className="convo" aria-label="Conversation" aria-live="polite">
      {messages.length === 0 && (
        <p className="empty">Tap the microphone and say what you need, or type below. Try: <em>Naaku Sun Direct recharge cheyyali.</em></p>
      )}
      {messages.map((m, i) => (
        <div key={i} className={`bubble bubble-${m.role}`}>
          <span className="who">{m.role === "user" ? (m.voice ? "You said" : "You typed") : "OneVoice"}</span>
          <p lang={m.role === "user" ? undefined : "te"}>{m.text}</p>
          {m.role === "user" && m.voice && i === lastVoice && (
            <button type="button" className="link" onClick={() => onEdit(m.text)}>Not right? Edit and resend</button>
          )}
        </div>
      ))}
      {busy && <div className="bubble bubble-bot"><span className="who">OneVoice</span><p className="dots" aria-label="Thinking">...</p></div>}
      <div ref={end} />
    </section>
  );
}
