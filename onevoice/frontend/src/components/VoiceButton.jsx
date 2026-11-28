const LABELS = {
  idle: "Speak to OneVoice",
  listening: "Listening - tap to send",
  processing: "Working on it...",
  speaking: "Speaking - tap to stop",
};

export default function VoiceButton({ phase, onClick, disabled }) {
  return (
    <div className="voice">
      <button
        type="button"
        className={`mic mic-${phase}`}
        onClick={onClick}
        disabled={disabled}
        aria-label={LABELS[phase]}
        aria-pressed={phase === "listening"}
      >
        <span className="ring r1" aria-hidden="true" />
        <span className="ring r2" aria-hidden="true" />
        <svg viewBox="0 0 24 24" width="38" height="38" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
          <rect x="9" y="3" width="6" height="11" rx="3" fill="currentColor" stroke="none" />
          <path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3" />
        </svg>
      </button>
      <p className="voice-label" aria-live="polite">{LABELS[phase]}</p>
    </div>
  );
}
