import { synthesize } from "./api.js";

let audio = null;

export function stopSpeaking() {
  if (audio) { audio.pause(); audio = null; }
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
}

/** Returns which engine spoke: "provider" (Sarvam TTS), "browser" (fallback), or "none". Never fakes it. */
export async function speak(text, language, providerConfigured, onEnd) {
  stopSpeaking();
  if (providerConfigured) {
    try {
      const blob = await synthesize(text, language);
      audio = new Audio(URL.createObjectURL(blob));
      audio.onended = onEnd;
      await audio.play();
      return "provider";
    } catch { /* fall through to browser voice */ }
  }
  if ("speechSynthesis" in window) {
    const u = new SpeechSynthesisUtterance(text);
    u.lang = language === "en" ? "en-IN" : "te-IN";
    u.onend = onEnd;
    u.onerror = onEnd;
    window.speechSynthesis.speak(u);
    return "browser";
  }
  onEnd?.();
  return "none";
}
