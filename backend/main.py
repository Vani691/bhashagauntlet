"""BhashaGauntlet FastAPI backend for Expressive TTS Arena (Beta Track)."""

from __future__ import annotations

import asyncio
import base64
import io
import os
import time
import wave
from typing import Any

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sarvamai import SarvamAI

import db
from linter import lint_script
from voices import EMOTION_TAGS, LANGUAGES, SOUND_TAGS, STRESS_PRESETS, VOICE_GROUPS

load_dotenv()
db.init_db()

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "").strip()
# Keep the unreleased beta model ID in local .env only (no hardcoded fallback).
BETA_TTS_MODEL = os.getenv("BETA_TTS_MODEL", "").strip()
BASELINE_TTS_MODEL = os.getenv("BASELINE_TTS_MODEL", "bulbul:v4-flash").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "sarvam-105b").strip()
PRISM_MODEL = os.getenv("PRISM_MODEL", "sarvam-prism").strip()
ALLOWED_ORIGINS = [
    o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",") if o.strip()
]

app = FastAPI(title="BhashaGauntlet API", version="1.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _get_api_key() -> str:
    key = os.getenv("SARVAM_API_KEY", "").strip() or SARVAM_API_KEY
    if not key or key == "your_sarvam_api_key_here":
        raise HTTPException(status_code=500, detail="SARVAM_API_KEY is not configured in backend/.env")
    return key


def _get_beta_model() -> str:
    model = os.getenv("BETA_TTS_MODEL", "").strip() or BETA_TTS_MODEL
    if not model or model == "your_beta_tts_model_id":
        raise HTTPException(status_code=500, detail="BETA_TTS_MODEL is not configured in backend/.env")
    return model


def _get_client() -> SarvamAI:
    key = _get_api_key()
    # Pro takes longer than Flash — always set timeout > 60s.
    return SarvamAI(api_subscription_key=key, timeout=90)


def _stitch_wav_base64(b64_list: list[str]) -> str:
    """Concatenate multiple base64 WAV clips into a single WAV (pure stdlib, no ffmpeg needed)."""
    if len(b64_list) == 1:
        return b64_list[0]

    frames: list[bytes] = []
    params = None
    for b64_audio in b64_list:
        raw = base64.b64decode(b64_audio)
        with wave.open(io.BytesIO(raw), "rb") as w:
            if params is None:
                params = w.getparams()
            frames.append(w.readframes(w.getnframes()))

    out = io.BytesIO()
    with wave.open(out, "wb") as w_out:
        w_out.setparams(params)
        for chunk in frames:
            w_out.writeframes(chunk)
    return base64.b64encode(out.getvalue()).decode("ascii")


def _extract_attr(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _run_tts_sync(
    *,
    model: str,
    text: str,
    language_code: str,
    speaker: str,
    pace: float,
    pitch: float,
    loudness: float,
    speech_sample_rate: int,
    chunks: list[str],
) -> dict[str, Any]:
    client = _get_client()
    t0 = time.perf_counter()
    clips: list[str] = []
    request_ids: list[str] = []
    all_warnings: list[Any] = []

    for part in chunks:
        resp = client.text_to_speech.convert(
            text=part,
            language_code=language_code,
            model=model,
            speaker=speaker,
            pace=pace,
            pitch=pitch,
            loudness=loudness,
            speech_sample_rate=speech_sample_rate,
            output_audio_codec="wav",
        )
        audios = _extract_attr(resp, "audios", []) or []
        if not audios:
            raise RuntimeError(f"Empty audio returned by {model}")
        clips.append(audios[0])

        req_id = _extract_attr(resp, "request_id", None)
        if req_id:
            request_ids.append(str(req_id))

        warns = _extract_attr(resp, "warnings", None) or []
        if warns:
            all_warnings.extend(warns)

    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    merged_b64 = _stitch_wav_base64(clips)
    return {
        "model": model,
        "audio_base64": merged_b64,
        "mime_type": "audio/wav",
        "latency_ms": elapsed_ms,
        "request_id": ", ".join(request_ids) if request_ids else None,
        "warnings": all_warnings,
        "chunks_sent": len(chunks),
    }


# --- Pydantic Schemas ---


class LintRequest(BaseModel):
    text: str


class DirectRequest(BaseModel):
    text: str
    language_code: str = "en-IN"
    mood_hint: str = ""


class ArenaRequest(BaseModel):
    text: str
    language_code: str = "en-IN"
    speaker: str = "aparna_en_companion"
    pace: float = Field(default=1.0, ge=0.5, le=2.0)
    pitch: float = Field(default=0.0, ge=-0.5, le=0.5)
    loudness: float = Field(default=1.0, ge=0.1, le=2.5)
    speech_sample_rate: int = 22050
    takes: int = Field(default=1, ge=1, le=3)
    run_baseline: bool = True


class AutoStressRequest(BaseModel):
    preset_ids: list[str] = Field(
        default_factory=lambda: [
            "happy_laugh",
            "whisper_fade",
            "horror_switch",
            "native_script",
            "hard_tags",
        ]
    )
    run_baseline: bool = True


class FeedbackRequest(BaseModel):
    language_code: str
    speaker: str
    script: str
    pro_request_id: str | None = ""
    pro_warnings: list[Any] = []
    pro_latency_ms: int = 0
    flash_latency_ms: int = 0
    emotion_landed: str = "yes"
    tag_spoken_aloud: str = "no"
    pronunciation_ok: str = "yes"
    fade_noticeable: str = "no"
    winner: str = "pro"
    notes: str = ""


# --- Routes ---


@app.get("/api/health")
def health() -> dict[str, Any]:
    key = os.getenv("SARVAM_API_KEY", "").strip() or SARVAM_API_KEY
    beta = os.getenv("BETA_TTS_MODEL", "").strip() or BETA_TTS_MODEL
    key_ok = bool(key and key != "your_sarvam_api_key_here")
    beta_ok = bool(beta and beta != "your_beta_tts_model_id")
    return {
        "status": "ok",
        "api_key_configured": key_ok,
        "beta_model_configured": beta_ok,
        "beta_model_alias": "Beta Model (Preview)",
        "baseline_model": BASELINE_TTS_MODEL,
        "llm_model": LLM_MODEL,
        "prism_model": PRISM_MODEL,
    }


@app.get("/api/meta")
def meta() -> dict[str, Any]:
    return {
        "languages": LANGUAGES,
        "emotion_tags": EMOTION_TAGS,
        "sound_tags": SOUND_TAGS,
        "voice_groups": VOICE_GROUPS,
        "presets": STRESS_PRESETS,
    }


@app.post("/api/lint")
def lint(req: LintRequest) -> dict[str, Any]:
    return lint_script(req.text)


@app.post("/api/direct")
async def auto_direct(req: DirectRequest) -> dict[str, Any]:
    """Use Sarvam 105B to rewrite plain/Romanized text into a native-script expressive script."""
    key = _get_api_key()
    lang_info = next((l for l in LANGUAGES if l["code"] == req.language_code), {"label": req.language_code})
    system_prompt = (
        "You are an expressive voice-performance script director for an Indian-language TTS model. "
        "Rewrite the user's text into a vivid, spoken-style script using ONLY these 12 English tags:\n"
        "Emotions (before sentence, optionally close with </tag>): <happy>, <sad>, <angry>, <fear>, <confused>, <lust>, <whisper>, <shout>\n"
        "Sounds (inline at pauses, NEVER close): [LAUGH], [CRY], [SIGH], [COUGH]\n"
        "Strict rules:\n"
        f"1. Target language: {lang_info['label']} ({req.language_code}). Write Indic words and Indian names/places in native script (e.g. वाराणसी instead of Varanasi).\n"
        "2. Write out dates/numbers in words (e.g. '3 November', not '3/11').\n"
        "3. Use punctuation for timing (commas, '...', '!').\n"
        "4. At most 1 emotion and 1-2 sound tags per sentence. NO SSML, NO HTML, NO markdown, NO parentheses stage directions.\n"
        "5. Keep it punchy and under 420 characters total.\n"
        "Output ONLY the final directed script, nothing else."
    )
    user_msg = f"Mood hint: {req.mood_hint or 'match the text naturally'}\nText: {req.text}"

    try:
        async with httpx.AsyncClient(timeout=45) as http:
            r = await http.post(
                "https://api.sarvam.ai/v1/chat/completions",
                headers={"api-subscription-key": key, "Content-Type": "application/json"},
                json={
                    "model": LLM_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_msg},
                    ],
                    "temperature": 0.6,
                    "max_tokens": 1200,
                },
            )
            r.raise_for_status()
            msg = r.json()["choices"][0]["message"]
            directed = (msg.get("content") or "").strip()
            if not directed:
                raise RuntimeError("Model returned empty content.")
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Sarvam 105B Auto-Direct failed: {exc}")

    return {"directed_script": directed, "lint": lint_script(directed)}


@app.post("/api/prism-check")
async def prism_check(req: LintRequest) -> dict[str, Any]:
    """Sarvam Prism decisions API check on expressive script quality."""
    key = _get_api_key()
    try:
        async with httpx.AsyncClient(timeout=30) as http:
            r = await http.post(
                "https://api.sarvam.ai/v2/systemone",
                headers={"api-subscription-key": key, "Content-Type": "application/json"},
                json={
                    "model": PRISM_MODEL,
                    "state": req.text,
                    "questions": {
                        "emotion_fit": {
                            "type": "noul",
                            "instructions": "Do the words match the emotion tags well?",
                        },
                        "natural_spoken": {
                            "type": "noul",
                            "instructions": "Does this read like natural spoken dialogue?",
                        },
                        "fade_risk": {
                            "type": "noul",
                            "instructions": "Is there a risk the emotion tag fades over long sentences?",
                        },
                    },
                },
            )
            r.raise_for_status()
            return {"ok": True, "model": PRISM_MODEL, "result": r.json()}
    except Exception as exc:
        return {"ok": False, "model": PRISM_MODEL, "error": str(exc)}


@app.post("/api/arena")
async def run_arena(req: ArenaRequest) -> dict[str, Any]:
    """Run Beta TTS Model (1–3 takes) and Baseline Flash in parallel."""
    beta_model = _get_beta_model()
    check = lint_script(req.text)
    if not check["ok"]:
        raise HTTPException(status_code=400, detail={"message": "Script lint failed", "errors": check["errors"]})

    pro_chunks = check["chunks"]
    flash_chunks = [c for c in lint_script(check["flash_text"])["chunks"] if c.strip()] or [check["flash_text"]]

    tasks = []
    for _ in range(req.takes):
        tasks.append(
            asyncio.to_thread(
                _run_tts_sync,
                model=beta_model,
                text=req.text,
                language_code=req.language_code,
                speaker=req.speaker,
                pace=req.pace,
                pitch=req.pitch,
                loudness=req.loudness,
                speech_sample_rate=req.speech_sample_rate,
                chunks=pro_chunks,
            )
        )

    if req.run_baseline:
        tasks.append(
            asyncio.to_thread(
                _run_tts_sync,
                model=BASELINE_TTS_MODEL,
                text=check["flash_text"],
                language_code=req.language_code,
                speaker=req.speaker,
                pace=req.pace,
                pitch=req.pitch,
                loudness=req.loudness,
                speech_sample_rate=req.speech_sample_rate,
                chunks=flash_chunks,
            )
        )

    try:
        results = await asyncio.gather(*tasks, return_exceptions=True)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Arena execution failed: {exc}")

    pro_takes = []
    pro_errors = []
    for item in results[: req.takes]:
        if isinstance(item, Exception):
            pro_errors.append(str(item))
        else:
            # Redact raw unreleased model name from API payload for UI cleanliness
            item["label"] = "Beta Model (Preview)"
            item["model"] = "beta-tts-preview"
            pro_takes.append(item)

    baseline_result = None
    baseline_error = None
    if req.run_baseline:
        last = results[-1]
        if isinstance(last, Exception):
            baseline_error = str(last)
        else:
            last["label"] = "Bulbul v4 Flash"
            baseline_result = last

    if not pro_takes and pro_errors:
        raise HTTPException(status_code=502, detail=f"Beta TTS error: {'; '.join(pro_errors)}")

    return {
        "lint": check,
        "pro_takes": pro_takes,
        "pro_errors": pro_errors,
        "baseline": baseline_result,
        "baseline_error": baseline_error,
    }


@app.post("/api/auto-stress")
async def run_auto_stress(req: AutoStressRequest) -> dict[str, Any]:
    """Autonomous stress-test agent: executes a multi-preset suite and summarizes results via Sarvam 105B."""
    key = _get_api_key()
    beta_model = _get_beta_model()

    selected = [p for p in STRESS_PRESETS if p["id"] in req.preset_ids][:6]
    if not selected:
        selected = STRESS_PRESETS[:5]

    suite_results: list[dict[str, Any]] = []
    for preset in selected:
        check = lint_script(preset["text"])
        pro_chunks = check["chunks"]
        flash_chunks = [c for c in lint_script(check["flash_text"])["chunks"] if c.strip()] or [check["flash_text"]]

        tasks = [
            asyncio.to_thread(
                _run_tts_sync,
                model=beta_model,
                text=preset["text"],
                language_code=preset["language_code"],
                speaker=preset["speaker"],
                pace=1.0,
                pitch=0.0,
                loudness=1.0,
                speech_sample_rate=22050,
                chunks=pro_chunks,
            )
        ]
        if req.run_baseline:
            tasks.append(
                asyncio.to_thread(
                    _run_tts_sync,
                    model=BASELINE_TTS_MODEL,
                    text=check["flash_text"],
                    language_code=preset["language_code"],
                    speaker=preset["speaker"],
                    pace=1.0,
                    pitch=0.0,
                    loudness=1.0,
                    speech_sample_rate=22050,
                    chunks=flash_chunks,
                )
            )

        res = await asyncio.gather(*tasks, return_exceptions=True)
        pro_out = res[0]
        flash_out = res[1] if req.run_baseline and len(res) > 1 else None

        row: dict[str, Any] = {
            "id": preset["id"],
            "title": preset["title"],
            "category": preset["category"],
            "language_code": preset["language_code"],
            "speaker": preset["speaker"],
            "goal": preset["goal"],
            "script": preset["text"],
            "pro_ok": not isinstance(pro_out, Exception),
            "pro_latency_ms": 0 if isinstance(pro_out, Exception) else pro_out["latency_ms"],
            "pro_request_id": "" if isinstance(pro_out, Exception) else (pro_out.get("request_id") or ""),
            "pro_warnings": [] if isinstance(pro_out, Exception) else pro_out.get("warnings", []),
            "pro_error": str(pro_out) if isinstance(pro_out, Exception) else None,
            "pro_audio_base64": None if isinstance(pro_out, Exception) else pro_out["audio_base64"],
            "flash_latency_ms": 0 if (not flash_out or isinstance(flash_out, Exception)) else flash_out["latency_ms"],
            "flash_audio_base64": None if (not flash_out or isinstance(flash_out, Exception)) else flash_out["audio_base64"],
        }
        suite_results.append(row)

    # Build compact telemetry summary for Sarvam 105B
    telemetry_lines = []
    for r in suite_results:
        telemetry_lines.append(
            f"- {r['title']} ({r['category']}, {r['language_code']}, {r['speaker']}): "
            f"status={'OK' if r['pro_ok'] else 'ERR'}, "
            f"beta_ms={r['pro_latency_ms']}, flash_ms={r['flash_latency_ms']}, "
            f"req_id={r['pro_request_id'] or 'none'}, "
            f"warnings={r['pro_warnings'] or 'none'}"
            + (f", err={r['pro_error']}" if r["pro_error"] else "")
        )

    summary_md = ""
    try:
        async with httpx.AsyncClient(timeout=45) as http:
            r = await http.post(
                "https://api.sarvam.ai/v1/chat/completions",
                headers={"api-subscription-key": key, "Content-Type": "application/json"},
                json={
                    "model": LLM_MODEL,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You are a concise QA & Evaluation Agent analyzing automated stress-test telemetry "
                                "for an expressive Indian-language TTS preview model (referred to only as 'Beta Model (Preview)'). "
                                "Write a crisp 4-bullet summary covering: latency comparison vs Flash, API warnings/errors, "
                                "which test cases need manual listening most (e.g. whisper fade or hard tags), "
                                "and 1 actionable product recommendation for the model team. Never guess audio quality you didn't hear."
                            ),
                        },
                        {
                            "role": "user",
                            "content": "Automated suite results:\n" + "\n".join(telemetry_lines),
                        },
                    ],
                    "temperature": 0.3,
                    "max_tokens": 1200,
                },
            )
            r.raise_for_status()
            msg = r.json()["choices"][0]["message"]
            summary_md = (msg.get("content") or "").strip()
            if not summary_md:
                ok_n = sum(1 for x in suite_results if x["pro_ok"])
                avg_pro = sum(x["pro_latency_ms"] for x in suite_results if x["pro_ok"]) / max(ok_n, 1) / 1000
                avg_fl = sum(x["flash_latency_ms"] for x in suite_results if x["flash_latency_ms"]) / max(ok_n, 1) / 1000
                warns = sum(len(x["pro_warnings"]) for x in suite_results)
                slowest = max(suite_results, key=lambda x: x["pro_latency_ms"])
                summary_md = (
                    f"- **Latency:** Beta Model (Preview) averaged **{avg_pro:.2f}s** vs Flash **{avg_fl:.2f}s** "
                    f"(slowest: **{slowest['title']}** at {slowest['pro_latency_ms']/1000:.2f}s).\n"
                    f"- **API Health:** **{ok_n}/{len(suite_results)}** succeeded with **{warns}** API warnings.\n"
                    f"- **Listen first:** Prioritize **Whisper Fade** (fade risk) and **Cry & Cough** (hard sound tags) for manual QA.\n"
                    f"- **Recommendation:** Reduce inference overhead on longer edge-case prompts and keep logging `request_id`s for any missed tag cues."
                )
    except Exception as exc:
        summary_md = f"_Auto-summary unavailable ({exc}). Raw telemetry is shown in the table above._"

    return {
        "total_runs": len(suite_results),
        "results": suite_results,
        "agent_summary": summary_md,
    }


@app.post("/api/feedback")
def save_feedback(req: FeedbackRequest) -> dict[str, Any]:
    fid = db.insert_feedback(req.model_dump())
    return {"id": fid, "total": len(db.list_feedback())}


@app.get("/api/feedback")
def get_feedback() -> dict[str, Any]:
    rows = db.list_feedback()
    return {"total": len(rows), "items": rows}


@app.get("/api/feedback/export")
def export_feedback(fmt: str = "md") -> PlainTextResponse:
    if fmt.lower() == "csv":
        return PlainTextResponse(
            content=db.export_csv(),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="bhashagauntlet-feedback.csv"'},
        )
    return PlainTextResponse(
        content=db.export_markdown(),
        media_type="text/markdown",
        headers={"Content-Disposition": 'attachment; filename="bhashagauntlet-feedback.md"'},
    )
