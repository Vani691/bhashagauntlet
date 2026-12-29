"""Zero-credit pre-flight tag linter, 500-char sentence chunker, and Flash tag stripper."""

from __future__ import annotations

import re
from typing import Any

from voices import VALID_EMOTIONS, VALID_SOUNDS

ANGLE_TAG_RE = re.compile(r"<(/?)([a-zA-Z0-9_-]+)>")
BRACKET_TAG_RE = re.compile(r"\[(/?)([a-zA-Z0-9_-]+)\]")
DATE_SLASH_RE = re.compile(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b")
PAREN_STAGE_DIR_RE = re.compile(r"\((whispering|laughing|crying|sighing|coughing|shouting|angry|sad|happy)\)", re.I)

MAX_CHARS = 500


def strip_all_tags(text: str) -> str:
    """Remove emotion/sound tags so the baseline Flash model reads clean text."""
    cleaned = ANGLE_TAG_RE.sub("", text)
    cleaned = BRACKET_TAG_RE.sub("", cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    return cleaned.strip()


def _split_sentences(text: str) -> list[str]:
    """Split on English/Indic sentence terminators and newlines while preserving delimiters."""
    parts = re.split(r"(?<=[.!?।॥\n])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def chunk_script(text: str, max_chars: int = MAX_CHARS) -> list[str]:
    """Split scripts > max_chars at sentence boundaries and repeat active opening emotion tag."""
    text = text.strip()
    if len(text) <= max_chars:
        return [text] if text else []

    sentences = _split_sentences(text)
    chunks: list[str] = []
    current = ""
    active_emotion: str | None = None

    for sent in sentences:
        # Track opening/closing emotion tags within the sentence
        if not current and active_emotion and not re.match(r"^<[a-zA-Z]+>", sent):
            candidate = f"<{active_emotion}>{sent}"
        else:
            candidate = sent

        if len(candidate) > max_chars:
            if current:
                chunks.append(current.strip())
                current = ""
            # Hard-split oversized single sentence on spaces
            words = candidate.split(" ")
            sub = ""
            for w in words:
                trial = f"{sub} {w}".strip() if sub else w
                if len(trial) <= max_chars:
                    sub = trial
                else:
                    if sub:
                        chunks.append(sub)
                    sub = f"<{active_emotion}>{w}" if active_emotion and len(w) + len(active_emotion) + 2 <= max_chars else w
            if sub:
                current = sub
        elif not current:
            current = candidate
        elif len(current) + 1 + len(sent) <= max_chars:
            current = f"{current} {sent}"
        else:
            chunks.append(current.strip())
            current = f"<{active_emotion}>{sent}" if active_emotion and not re.match(r"^<[a-zA-Z]+>", sent) else sent

        # Update active emotion state after processing sentence
        for m in ANGLE_TAG_RE.finditer(sent):
            is_close, name = m.group(1) == "/", m.group(2).lower()
            if name in VALID_EMOTIONS:
                if is_close:
                    if active_emotion == name:
                        active_emotion = None
                else:
                    active_emotion = name

    if current.strip():
        chunks.append(current.strip())

    return chunks


def lint_script(text: str) -> dict[str, Any]:
    """Validate script against official Bulbul v4 Pro rules before spending credits."""
    errors: list[str] = []
    warnings: list[str] = []
    detected_emotions: list[str] = []
    detected_sounds: list[str] = []

    raw = text or ""
    char_count = len(raw)

    if not raw.strip():
        errors.append("Script is empty.")

    if not strip_all_tags(raw):
        errors.append("Script contains only tags and no spoken words (API will return 400).")

    # Check angle tags
    for m in ANGLE_TAG_RE.finditer(raw):
        is_close, name = m.group(1) == "/", m.group(2).lower()
        if name not in VALID_EMOTIONS:
            errors.append(
                f"Unsupported tag <{'/' if is_close else ''}{m.group(2)}>. Only the 8 emotion tags are allowed (unknown tags may be read aloud)."
            )
        elif not is_close:
            detected_emotions.append(name)

    # Check bracket tags
    for m in BRACKET_TAG_RE.finditer(raw):
        is_close, name = m.group(1) == "/", m.group(2).upper()
        if is_close:
            errors.append(f"Sound tag [/{name}] must never be closed.")
        elif name not in VALID_SOUNDS:
            errors.append(
                f"Unsupported sound tag [{m.group(2)}]. Use only [LAUGH], [CRY], [SIGH], or [COUGH]."
            )
        else:
            detected_sounds.append(name)

    # Check stage directions in parentheses
    if PAREN_STAGE_DIR_RE.search(raw):
        warnings.append("Detected parenthetical direction like (whispering) — it will be spoken aloud. Replace with official tags.")

    # Check slash dates
    if DATE_SLASH_RE.search(raw):
        warnings.append("Found numeric slash date (e.g. 3/11). Write it out like '3 November' for natural speech.")

    # Check whisper fade risk
    sentences = _split_sentences(raw)
    if "whisper" in detected_emotions and len(sentences) >= 2:
        warnings.append("<whisper> can fade in multi-sentence requests. Consider splitting or toggling auto-chunking per sentence.")

    # Check hard/low-reliability tags
    low_rel = [t for t in detected_emotions if t == "lust"] + [s for s in detected_sounds if s in {"CRY", "COUGH"}]
    if low_rel:
        warnings.append(f"Tags {sorted(set(low_rel))} can be inconsistent — try 2–3 takes to pick the best clip.")

    # Check length
    chunks = chunk_script(raw)
    if char_count > MAX_CHARS:
        warnings.append(f"Text is {char_count} chars (over {MAX_CHARS} limit). Auto-chunker will send {len(chunks)} sequential requests and stitch the audio.")

    return {
        "char_count": char_count,
        "max_chars": MAX_CHARS,
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "detected_emotions": detected_emotions,
        "detected_sounds": detected_sounds,
        "chunk_count": len(chunks),
        "chunks": chunks,
        "flash_text": strip_all_tags(raw),
    }
