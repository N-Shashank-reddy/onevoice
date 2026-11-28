"""Numbers <-> words for Telugu and Kannada, plus `speechify` (text prepared for the TTS engine).

Why this exists: a TTS engine reads "₹299" with an English/neutral accent unless the amount is written the way a
local speaker would say it. `speechify` rewrites digits and the rupee sign into native-script number words so the
voice sounds regional. The on-screen text keeps digits.

`parse_amount_words` goes the other way: it understands spoken amounts such as "రెండు వందల యాభై" (250) in STT output.
"""
import re
from typing import Optional

# ----------------------------------------------------------------------------------------- Telugu
TE_UNITS = {1: "ఒకటి", 2: "రెండు", 3: "మూడు", 4: "నాలుగు", 5: "ఐదు", 6: "ఆరు", 7: "ఏడు", 8: "ఎనిమిది", 9: "తొమ్మిది"}
TE_TEENS = {10: "పది", 11: "పదకొండు", 12: "పన్నెండు", 13: "పదమూడు", 14: "పద్నాలుగు", 15: "పదిహేను",
            16: "పదహారు", 17: "పదిహేడు", 18: "పద్దెనిమిది", 19: "పంతొమ్మిది"}
TE_TENS = {2: "ఇరవై", 3: "ముప్పై", 4: "నలభై", 5: "యాభై", 6: "అరవై", 7: "డెబ్బై", 8: "ఎనభై", 9: "తొంభై"}
TE_DIGITS = ["సున్నా"] + [TE_UNITS[i] for i in range(1, 10)]

# ----------------------------------------------------------------------------------------- Kannada
KN_UNITS = {1: "ಒಂದು", 2: "ಎರಡು", 3: "ಮೂರು", 4: "ನಾಲ್ಕು", 5: "ಐದು", 6: "ಆರು", 7: "ಏಳು", 8: "ಎಂಟು", 9: "ಒಂಬತ್ತು"}
KN_TEENS = {10: "ಹತ್ತು", 11: "ಹನ್ನೊಂದು", 12: "ಹನ್ನೆರಡು", 13: "ಹದಿಮೂರು", 14: "ಹದಿನಾಲ್ಕು", 15: "ಹದಿನೈದು",
            16: "ಹದಿನಾರು", 17: "ಹದಿನೇಳು", 18: "ಹದಿನೆಂಟು", 19: "ಹತ್ತೊಂಬತ್ತು"}
# tens as a *stem* (ends in an inherent "a"); a unit is fused on with vowel sandhi, e.g. ಎಪ್ಪತ್ತ + ಐದು = ಎಪ್ಪತ್ತೈದು
KN_TENS_STEM = {2: "ಇಪ್ಪತ್ತ", 3: "ಮೂವತ್ತ", 4: "ನಲವತ್ತ", 5: "ಐವತ್ತ", 6: "ಅರವತ್ತ", 7: "ಎಪ್ಪತ್ತ", 8: "ಎಂಬತ್ತ", 9: "ತೊಂಬತ್ತ"}
KN_HUND_STEM = {1: "ನೂರ", 2: "ಇನ್ನೂರ", 3: "ಮುನ್ನೂರ", 4: "ನಾನೂರ", 5: "ಐನೂರ", 6: "ಆರುನೂರ", 7: "ಏಳುನೂರ", 8: "ಎಂಟುನೂರ", 9: "ಒಂಬೈನೂರ"}
KN_DIGITS = ["ಸೊನ್ನೆ"] + [KN_UNITS[i] for i in range(1, 10)]
_KN_MATRA = {"ಒ": "\u0CCA", "ಎ": "\u0CC6", "ಐ": "\u0CC8", "ಆ": "\u0CBE", "ಏ": "\u0CC7"}
_U = "\u0CC1"  # Kannada vowel sign u: stem + u = standalone form (ಎಪ್ಪತ್ತ -> ಎಪ್ಪತ್ತು)


def _kn_fuse(stem: str, unit: str) -> str:
    first = unit[0]
    return stem + _KN_MATRA[first] + unit[1:] if first in _KN_MATRA else stem + unit


def _te_below100(n: int) -> str:
    if n < 10:
        return TE_UNITS[n]
    if n < 20:
        return TE_TEENS[n]
    t, u = divmod(n, 10)
    return TE_TENS[t] + (" " + TE_UNITS[u] if u else "")


def _kn_below100(n: int) -> str:
    if n < 10:
        return KN_UNITS[n]
    if n < 20:
        return KN_TEENS[n]
    t, u = divmod(n, 10)
    return _kn_fuse(KN_TENS_STEM[t], KN_UNITS[u]) if u else KN_TENS_STEM[t] + _U


def _te_words(n: int) -> str:
    if n < 100:
        return _te_below100(n)
    h, r = divmod(n, 100)
    if r == 0:
        return "వంద" if h == 1 else f"{TE_UNITS[h]} వందలు"
    return ("నూట" if h == 1 else f"{TE_UNITS[h]} వందల") + " " + _te_below100(r)


def _kn_words(n: int) -> str:
    if n < 100:
        return _kn_below100(n)
    h, r = divmod(n, 100)
    return KN_HUND_STEM[h] + _U if r == 0 else KN_HUND_STEM[h] + " " + _kn_below100(r)


def digits_spoken(s: str, lang: str) -> str:
    table = TE_DIGITS if lang == "te-en" else KN_DIGITS if lang == "kn-en" else None
    return " ".join(table[int(ch)] if table else ch for ch in s if ch.isdigit())


def number_words(n: int, lang: str) -> str:
    """1..999 as native-script words; anything else is read digit by digit."""
    if lang in ("te-en", "kn-en") and 1 <= n <= 999:
        return _te_words(n) if lang == "te-en" else _kn_words(n)
    return digits_spoken(str(n), lang)


RUPEES = {"te-en": "రూపాయలు", "kn-en": "ರೂಪಾಯಿ", "en": "rupees"}
_REF = {"te-en": "ఎస్ డి డెమో", "kn-en": "ಎಸ್ ಡಿ ಡೆಮೊ", "en": "S D demo"}
_REF_RE = re.compile(r"SD-DEMO-(\d{4})", re.I)
_RUPEE_RE = re.compile(r"₹\s?(\d+)")
_NUM_RE = re.compile(r"\d+")


def speechify(text: str, lang: str) -> str:
    """Prepare reply text for TTS: account IDs read digit by digit, rupee amounts and other numbers as native words."""
    t = _REF_RE.sub(lambda m: f"{_REF[lang]} {digits_spoken(m.group(1), lang)}", text)
    if lang == "en":
        t = _RUPEE_RE.sub(lambda m: f"{m.group(1)} rupees", t)
        return t.replace("₹", "")
    t = _RUPEE_RE.sub(lambda m: f"{number_words(int(m.group(1)), lang)} {RUPEES[lang]}", t)
    return _NUM_RE.sub(lambda m: number_words(int(m.group(0)), lang), t)


# ----------------------------------------------------------------------------------------- parsing (STT -> number)
def _build_word_values():
    vals = {}
    for n in range(1, 100):
        vals[_te_below100(n)] = n
        vals[_kn_below100(n)] = n
    vals.update({"ఒక": 1, "అయిదు": 5, "పది": 10})
    # Kannada hundreds are single words (fused), both standalone and "stem" forms
    for h, stem in KN_HUND_STEM.items():
        vals[stem] = 100 * h
        vals[stem + _U] = 100 * h
    return vals


_WORD_VALUES = _build_word_values()
_TE_HUNDRED = {"వంద", "వందల", "వందలు", "నూరు", "నూట"}
_KN_HUNDRED_VALUES = {w: v for w, v in _WORD_VALUES.items() if v >= 100}


def parse_amount_words(tokens: list) -> Optional[int]:
    """Find a spoken amount of 100-999 in Telugu/Kannada number words. Returns None if there isn't one.

    Only amounts >= 100 are returned, so a lone "రెండు" (two) stays an ordinal ("the second plan"), not an amount.
    """
    best = None
    i = 0
    n = len(tokens)
    while i < n:
        total, cur, seen_num, j = 0, 0, False, i
        while j < n:
            tok = tokens[j]
            if tok in _TE_HUNDRED:
                total += (cur or 1) * 100
                cur, seen_num = 0, True
            elif tok in _KN_HUNDRED_VALUES:
                total += _KN_HUNDRED_VALUES[tok]
                cur, seen_num = 0, True
            elif tok in _WORD_VALUES and _WORD_VALUES[tok] < 100:
                cur += _WORD_VALUES[tok]
                seen_num = True
            else:
                break
            j += 1
        total += cur
        if seen_num and 100 <= total <= 999:
            best = total
            break
        i = max(j, i + 1)
    return best


def small_number(token: str) -> Optional[int]:
    """A single token as a number 1-12 (digits, or Telugu/Kannada/English words); used for 'three months'."""
    if token.isdigit():
        return int(token)
    v = _WORD_VALUES.get(token)
    if v and v <= 12:
        return v
    return {"one": 1, "two": 2, "three": 3, "oka": 1, "moodu": 3, "mudu": 3, "mooru": 3, "ondu": 1}.get(token)
