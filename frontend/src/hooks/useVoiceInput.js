import { useCallback, useRef, useState } from "react";

const MAX_MS = 15000;
const SR_LANG = { "te-en": "te-IN", "kn-en": "kn-IN", en: "en-IN" };
const SR = typeof window !== "undefined" ? window.SpeechRecognition || window.webkitSpeechRecognition : null;
export const browserRecognitionSupported = !!SR;

/**
 * Two honest modes:
 *  - "recorder": record audio and send it to the backend STT provider (Sarvam) via onAudio(blob)
 *  - "browser":  the browser's own SpeechRecognition (Chrome/Edge; sends audio to the browser vendor) via onText(text)
 */
export function useVoiceInput({ onAudio, onText, mode, language }) {
  const [listening, setListening] = useState(false);
  const [error, setError] = useState(null);
  const rec = useRef(null);
  const chunks = useRef([]);
  const timer = useRef(null);
  const cancelled = useRef(false);

  const cleanup = () => {
    clearTimeout(timer.current);
    rec.current?.stream?.getTracks?.().forEach((t) => t.stop());
    rec.current = null;
    setListening(false);
  };

  const startBrowser = () => {
    if (!SR) { setError("This browser has no built-in speech recognition. Use Chrome or Edge, or type instead."); return; }
    const r = new SR();
    r.lang = SR_LANG[language] || "en-IN";
    r.interimResults = false;
    r.maxAlternatives = 1;
    r.continuous = false;
    let heard = "";
    cancelled.current = false;
    r.onresult = (e) => { heard = e.results[0][0].transcript; };
    r.onerror = (e) => {
      const msg = {
        "not-allowed": "Microphone permission was denied. Click the lock icon in the address bar, allow the microphone, then try again - or type instead.",
        "service-not-allowed": "Microphone or speech service is blocked in this browser. Type instead.",
        "no-speech": "I didn't hear anything. Tap the microphone and try again.",
        "audio-capture": "No microphone was found. Check your device, or type instead.",
        "network": "Browser speech recognition needs an internet connection. Type instead.",
        "language-not-supported": "This browser can't recognise that language. Try English, or type.",
      }[e.error];
      if (msg && e.error !== "aborted") setError(msg);
    };
    r.onend = () => {
      const skip = cancelled.current;
      cleanup();
      if (!skip && heard.trim()) onText(heard.trim());
    };
    try {
      r.start();
      rec.current = r;
      setListening(true);
      timer.current = setTimeout(() => { try { r.stop(); } catch { /* already stopped */ } }, MAX_MS);
    } catch {
      setError("Couldn't start speech recognition. Please type instead.");
    }
  };

  const startRecorder = async () => {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setError("This browser can't record audio. Please type instead.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const r = new MediaRecorder(stream);
      chunks.current = [];
      cancelled.current = false;
      r.ondataavailable = (e) => e.data.size && chunks.current.push(e.data);
      r.onstop = () => {
        const blob = new Blob(chunks.current, { type: r.mimeType || "audio/webm" });
        const skip = cancelled.current;
        cleanup();
        if (!skip && blob.size > 0) onAudio(blob);
      };
      r.start();
      rec.current = r;
      setListening(true);
      timer.current = setTimeout(() => r.state === "recording" && r.stop(), MAX_MS);
    } catch (e) {
      setError(
        e?.name === "NotAllowedError" || e?.name === "SecurityError"
          ? "Microphone permission was denied. Allow microphone access in your browser, or type instead."
          : "Couldn't start the microphone. Please type instead."
      );
    }
  };

  const start = useCallback(() => {
    setError(null);
    return mode === "browser" ? startBrowser() : startRecorder();
  }, [mode, language, onAudio, onText]); // eslint-disable-line react-hooks/exhaustive-deps

  const stop = useCallback(() => {
    const r = rec.current;
    if (!r) return;
    if (mode === "browser") { try { r.stop(); } catch { /* ignore */ } }
    else if (r.state === "recording") r.stop();
  }, [mode]);

  const cancel = useCallback(() => {
    cancelled.current = true;
    const r = rec.current;
    if (!r) return cleanup();
    if (mode === "browser") { try { r.abort(); } catch { /* ignore */ } }
    else if (r.state === "recording") r.stop();
    else cleanup();
  }, [mode]);

  return { listening, error, start, stop, cancel };
}
