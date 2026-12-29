"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  Copy,
  Download,
  Gauge,
  Loader2,
  Play,
  Sparkles,
  Volume2,
  Wand2,
} from "lucide-react";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

type Lang = { code: string; short: string; label: string; native: string };
type TagInfo = { tag: string; close?: string; desc: string; reliability: string };
type VoiceGroup = { group: string; voices: { id: string; label: string }[] };
type Preset = {
  id: string;
  title: string;
  category: string;
  language_code: string;
  speaker: string;
  text: string;
  goal: string;
};
type LintResult = {
  char_count: number;
  max_chars: number;
  ok: boolean;
  errors: string[];
  warnings: string[];
  detected_emotions: string[];
  detected_sounds: string[];
  chunk_count: number;
  chunks: string[];
  flash_text: string;
};
type AudioResult = {
  label: string;
  model: string;
  audio_base64: string;
  mime_type: string;
  latency_ms: number;
  request_id: string | null;
  warnings: unknown[];
  chunks_sent: number;
};
type StressRow = {
  id: string;
  title: string;
  category: string;
  language_code: string;
  speaker: string;
  goal: string;
  script: string;
  pro_ok: boolean;
  pro_latency_ms: number;
  pro_request_id: string;
  pro_warnings: unknown[];
  pro_error: string | null;
  pro_audio_base64: string | null;
  flash_latency_ms: number;
  flash_audio_base64: string | null;
};

export default function HomePage() {
  const [languages, setLanguages] = useState<Lang[]>([]);
  const [emotionTags, setEmotionTags] = useState<TagInfo[]>([]);
  const [soundTags, setSoundTags] = useState<TagInfo[]>([]);
  const [voiceGroups, setVoiceGroups] = useState<VoiceGroup[]>([]);
  const [presets, setPresets] = useState<Preset[]>([]);
  const [apiReady, setApiReady] = useState<boolean | null>(null);
  const [betaReady, setBetaReady] = useState<boolean | null>(null);

  const [languageCode, setLanguageCode] = useState("en-IN");
  const [speaker, setSpeaker] = useState("aparna_en_companion");
  const [script, setScript] = useState(
    "<happy>You actually came back! [LAUGH] Wait, I knew you would make it before midnight."
  );
  const [pace, setPace] = useState(1.0);
  const [pitch, setPitch] = useState(0.0);
  const [loudness, setLoudness] = useState(1.0);
  const [takes, setTakes] = useState(1);
  const [runBaseline, setRunBaseline] = useState(true);

  const [lint, setLint] = useState<LintResult | null>(null);
  const [directing, setDirecting] = useState(false);
  const [prismLoading, setPrismLoading] = useState(false);
  const [prismResult, setPrismResult] = useState<{ ok: boolean; result?: unknown; error?: string } | null>(null);
  const [running, setRunning] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [proTakes, setProTakes] = useState<AudioResult[]>([]);
  const [activeTakeIdx, setActiveTakeIdx] = useState(0);
  const [baseline, setBaseline] = useState<AudioResult | null>(null);
  const [baselineErr, setBaselineErr] = useState<string | null>(null);

  // Feedback state
  const [emotionLanded, setEmotionLanded] = useState("yes");
  const [tagSpokenAloud, setTagSpokenAloud] = useState("no");
  const [pronunciationOk, setPronunciationOk] = useState("yes");
  const [fadeNoticeable, setFadeNoticeable] = useState("no");
  const [winner, setWinner] = useState("pro");
  const [notes, setNotes] = useState("");
  const [savedCount, setSavedCount] = useState(0);
  const [saveToast, setSaveToast] = useState<string | null>(null);

  // Autonomous Stress-Test Agent state
  const [agentRunning, setAgentRunning] = useState(false);
  const [agentRows, setAgentRows] = useState<StressRow[]>([]);
  const [agentSummary, setAgentSummary] = useState<string>("");
  const [copiedSummary, setCopiedSummary] = useState(false);

  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    fetch(`${API_URL}/api/health`)
      .then((r) => r.json())
      .then((d) => {
        setApiReady(Boolean(d.api_key_configured));
        setBetaReady(Boolean(d.beta_model_configured));
      })
      .catch(() => setApiReady(false));

    fetch(`${API_URL}/api/meta`)
      .then((r) => r.json())
      .then((d) => {
        setLanguages(d.languages || []);
        setEmotionTags(d.emotion_tags || []);
        setSoundTags(d.sound_tags || []);
        setVoiceGroups(d.voice_groups || []);
        setPresets(d.presets || []);
      })
      .catch(() => setErrorMsg("Backend not reachable at " + API_URL));

    fetch(`${API_URL}/api/feedback`)
      .then((r) => r.json())
      .then((d) => setSavedCount(d.total || 0))
      .catch(() => {});
  }, []);

  // Debounced zero-credit live lint
  useEffect(() => {
    const id = setTimeout(() => {
      fetch(`${API_URL}/api/lint`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: script }),
      })
        .then((r) => r.json())
        .then((d) => setLint(d))
        .catch(() => {});
    }, 200);
    return () => clearTimeout(id);
  }, [script]);

  const activePro = proTakes[activeTakeIdx] || null;
  const activeProUrl = useMemo(() => {
    if (!activePro) return null;
    return `data:${activePro.mime_type};base64,${activePro.audio_base64}`;
  }, [activePro]);
  const baselineUrl = useMemo(() => {
    if (!baseline) return null;
    return `data:${baseline.mime_type};base64,${baseline.audio_base64}`;
  }, [baseline]);

  function insertTag(tag: string) {
    const el = textareaRef.current;
    if (!el) {
      setScript((prev) => `${prev}${prev.endsWith(" ") || !prev ? "" : " "}${tag}`);
      return;
    }
    const start = el.selectionStart;
    const end = el.selectionEnd;
    const next = script.slice(0, start) + tag + script.slice(end);
    setScript(next);
    setTimeout(() => {
      el.focus();
      el.setSelectionRange(start + tag.length, start + tag.length);
    }, 10);
  }

  function loadPreset(p: Preset) {
    setLanguageCode(p.language_code);
    setSpeaker(p.speaker);
    setScript(p.text);
    setErrorMsg(null);
  }

  async function handleAutoDirect() {
    setDirecting(true);
    setErrorMsg(null);
    try {
      const r = await fetch(`${API_URL}/api/direct`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: script, language_code: languageCode }),
      });
      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || "Auto-Direct failed");
      setScript(data.directed_script);
      setLint(data.lint);
    } catch (e: unknown) {
      setErrorMsg(e instanceof Error ? e.message : "Auto-Direct failed");
    } finally {
      setDirecting(false);
    }
  }

  async function handlePrismCheck() {
    setPrismLoading(true);
    setPrismResult(null);
    try {
      const r = await fetch(`${API_URL}/api/prism-check`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: script }),
      });
      const data = await r.json();
      setPrismResult(data);
    } catch (e: unknown) {
      setPrismResult({ ok: false, error: e instanceof Error ? e.message : "Prism check failed" });
    } finally {
      setPrismLoading(false);
    }
  }

  async function handleRunArena() {
    setRunning(true);
    setErrorMsg(null);
    setBaselineErr(null);
    setSaveToast(null);
    try {
      const r = await fetch(`${API_URL}/api/arena`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: script,
          language_code: languageCode,
          speaker,
          pace,
          pitch,
          loudness,
          speech_sample_rate: 22050,
          takes,
          run_baseline: runBaseline,
        }),
      });
      const data = await r.json();
      if (!r.ok) {
        const msg =
          typeof data.detail === "string"
            ? data.detail
            : data.detail?.errors?.join(" ") || "Arena request failed";
        throw new Error(msg);
      }
      setProTakes(data.pro_takes || []);
      setActiveTakeIdx(0);
      setBaseline(data.baseline || null);
      setBaselineErr(data.baseline_error || null);
    } catch (e: unknown) {
      setErrorMsg(e instanceof Error ? e.message : "Arena run failed");
    } finally {
      setRunning(false);
    }
  }

  async function handleRunAgentSuite() {
    setAgentRunning(true);
    setErrorMsg(null);
    setCopiedSummary(false);
    try {
      const r = await fetch(`${API_URL}/api/auto-stress`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          preset_ids: ["happy_laugh", "whisper_fade", "horror_switch", "native_script", "hard_tags"],
          run_baseline: true,
        }),
      });
      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || "Auto-Stress Agent failed");
      setAgentRows(data.results || []);
      setAgentSummary(data.agent_summary || "");
    } catch (e: unknown) {
      setErrorMsg(e instanceof Error ? e.message : "Auto-Stress Agent failed");
    } finally {
      setAgentRunning(false);
    }
  }

  async function handleSaveFeedback() {
    setSaveToast(null);
    try {
      const r = await fetch(`${API_URL}/api/feedback`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          language_code: languageCode,
          speaker,
          script,
          pro_request_id: activePro?.request_id || "",
          pro_warnings: activePro?.warnings || [],
          pro_latency_ms: activePro?.latency_ms || 0,
          flash_latency_ms: baseline?.latency_ms || 0,
          emotion_landed: emotionLanded,
          tag_spoken_aloud: tagSpokenAloud,
          pronunciation_ok: pronunciationOk,
          fade_noticeable: fadeNoticeable,
          winner,
          notes,
        }),
      });
      const data = await r.json();
      if (!r.ok) throw new Error("Could not save feedback");
      setSavedCount(data.total || savedCount + 1);
      setNotes("");
      setSaveToast("Saved to feedback log!");
    } catch {
      setErrorMsg("Failed to save feedback.");
    }
  }

  function copyAgentSummary() {
    if (!agentSummary) return;
    navigator.clipboard.writeText(agentSummary);
    setCopiedSummary(true);
    setTimeout(() => setCopiedSummary(false), 1800);
  }

  return (
    <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
      {/* Top Bar */}
      <header className="mb-6 flex flex-col gap-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-4 backdrop-blur lg:flex-row lg:items-center lg:justify-between">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-400 text-slate-950 font-black text-lg">
            BG
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-bold tracking-tight">BhashaGauntlet</h1>
              <span className="rounded-full bg-amber-400/20 px-2.5 py-0.5 text-xs font-semibold text-amber-300 border border-amber-400/40">
                Beta Track
              </span>
              {apiReady === false && (
                <span className="rounded-full bg-rose-500/20 px-2.5 py-0.5 text-xs font-medium text-rose-300 border border-rose-500/40">
                  Add SARVAM_API_KEY in backend/.env
                </span>
              )}
              {apiReady === true && betaReady === false && (
                <span className="rounded-full bg-amber-500/20 px-2.5 py-0.5 text-xs font-medium text-amber-300 border border-amber-500/40">
                  Add BETA_TTS_MODEL in backend/.env
                </span>
              )}
            </div>
            <p className="text-xs text-slate-400">
              Expressive TTS Stress-Test Arena · Beta Model (Preview) vs Bulbul v4 Flash · Sarvam 105B & Prism
            </p>
          </div>
        </div>

        {/* 11 Languages Selector Pills */}
        <div className="flex flex-wrap gap-1.5">
          {languages.map((l) => (
            <button
              key={l.code}
              onClick={() => setLanguageCode(l.code)}
              title={`${l.label} (${l.native})`}
              className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                languageCode === l.code
                  ? "bg-sky-400 text-slate-950"
                  : "bg-slate-800 text-slate-300 hover:bg-slate-700"
              }`}
            >
              {l.short}
            </button>
          ))}
        </div>
      </header>

      {errorMsg && (
        <div className="mb-4 flex items-center gap-2 rounded-xl border border-rose-500/40 bg-rose-950/50 px-4 py-3 text-sm text-rose-200">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Main 3-Panel Grid matching Checkpoint 1 Sketch */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* Panel 1: Script Studio */}
        <section className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-5 lg:col-span-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold uppercase tracking-wider text-amber-300">
              1. Script Studio
            </h2>
            <span
              className={`rounded-full px-2 py-0.5 text-xs font-mono ${
                (lint?.char_count || script.length) > 500
                  ? "bg-amber-500/20 text-amber-300"
                  : "bg-slate-800 text-slate-300"
              }`}
            >
              {lint?.char_count ?? script.length}/500 chars
              {lint && lint.chunk_count > 1 ? ` · ${lint.chunk_count} chunks` : ""}
            </span>
          </div>

          {/* Stress-Test Presets */}
          <div>
            <p className="mb-1.5 text-xs font-medium text-slate-400">Stress-test presets</p>
            <div className="flex flex-wrap gap-1.5">
              {presets.map((p) => (
                <button
                  key={p.id}
                  onClick={() => loadPreset(p)}
                  title={p.goal}
                  className="rounded-lg border border-slate-700 bg-slate-800/70 px-2.5 py-1 text-xs text-slate-200 hover:border-amber-400/60 hover:text-amber-200 transition"
                >
                  {p.title}
                </button>
              ))}
            </div>
          </div>

          {/* Tag Insertion Toolbar */}
          <div className="space-y-2">
            <div className="flex flex-wrap gap-1.5">
              {emotionTags.map((t) => (
                <button
                  key={t.tag}
                  onClick={() => insertTag(t.tag)}
                  title={t.desc}
                  className="rounded-md border border-sky-500/30 bg-sky-500/10 px-2 py-0.5 font-mono text-xs text-sky-300 hover:bg-sky-500/25"
                >
                  {t.tag}
                </button>
              ))}
            </div>
            <div className="flex flex-wrap gap-1.5">
              {soundTags.map((t) => (
                <button
                  key={t.tag}
                  onClick={() => insertTag(t.tag)}
                  title={t.desc}
                  className="rounded-md border border-purple-500/30 bg-purple-500/10 px-2 py-0.5 font-mono text-xs text-purple-300 hover:bg-purple-500/25"
                >
                  {t.tag}
                </button>
              ))}
            </div>
          </div>

          {/* Script Textarea */}
          <textarea
            ref={textareaRef}
            rows={5}
            value={script}
            onChange={(e) => setScript(e.target.value)}
            placeholder="Write your expressive script here (Indic words in native script)..."
            className="w-full rounded-xl border border-slate-700 bg-slate-950 p-3 text-sm leading-relaxed text-slate-100 placeholder-slate-500 focus:border-amber-400 focus:outline-none"
          />

          {/* Live Linter Feedback */}
          {lint && (lint.errors.length > 0 || lint.warnings.length > 0) && (
            <div className="space-y-1 rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-xs">
              {lint.errors.map((e, i) => (
                <p key={i} className="text-rose-400">
                  • {e}
                </p>
              ))}
              {lint.warnings.map((w, i) => (
                <p key={i} className="text-amber-300">
                  • {w}
                </p>
              ))}
            </div>
          )}

          {/* Prism Check output */}
          {prismResult && (
            <div
              className={`rounded-xl border p-3 text-xs ${
                prismResult.ok
                  ? "border-sky-500/30 bg-sky-950/30 text-sky-200"
                  : "border-slate-700 bg-slate-950/70 text-slate-300"
              }`}
            >
              <div className="mb-1 flex items-center gap-1.5 font-semibold">
                <Gauge className="h-3.5 w-3.5" /> Sarvam Prism Check
              </div>
              {prismResult.ok ? (
                <pre className="overflow-x-auto whitespace-pre-wrap font-mono text-[11px] text-sky-100">
                  {JSON.stringify(prismResult.result, null, 2)}
                </pre>
              ) : (
                <p className="text-amber-300">{prismResult.error}</p>
              )}
            </div>
          )}

          {/* Voice Picker */}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-400">Voice (Pro-safe)</label>
              <select
                value={speaker}
                onChange={(e) => setSpeaker(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
              >
                {voiceGroups.map((g) => (
                  <optgroup key={g.group} label={g.group}>
                    {g.voices.map((v) => (
                      <option key={v.id} value={v.id}>
                        {v.label}
                      </option>
                    ))}
                  </optgroup>
                ))}
              </select>
            </div>
            <div className="flex items-end gap-2">
              <div className="flex-1">
                <label className="mb-1 block text-xs font-medium text-slate-400">Takes</label>
                <select
                  value={takes}
                  onChange={(e) => setTakes(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-100"
                >
                  <option value={1}>1 take</option>
                  <option value={2}>2 takes</option>
                  <option value={3}>3 takes</option>
                </select>
              </div>
              <label className="mb-2 flex cursor-pointer items-center gap-1.5 text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={runBaseline}
                  onChange={(e) => setRunBaseline(e.target.checked)}
                  className="accent-amber-400"
                />
                Compare Flash
              </label>
            </div>
          </div>

          {/* Prosody Sliders */}
          <div className="grid grid-cols-3 gap-3 text-xs text-slate-400">
            <label>
              Pace: <span className="text-slate-200">{pace.toFixed(1)}</span>
              <input
                type="range"
                min={0.5}
                max={2.0}
                step={0.1}
                value={pace}
                onChange={(e) => setPace(Number(e.target.value))}
                className="w-full accent-amber-400"
              />
            </label>
            <label>
              Pitch: <span className="text-slate-200">{pitch.toFixed(1)}</span>
              <input
                type="range"
                min={-0.5}
                max={0.5}
                step={0.1}
                value={pitch}
                onChange={(e) => setPitch(Number(e.target.value))}
                className="w-full accent-amber-400"
              />
            </label>
            <label>
              Loudness: <span className="text-slate-200">{loudness.toFixed(1)}</span>
              <input
                type="range"
                min={0.1}
                max={2.5}
                step={0.1}
                value={loudness}
                onChange={(e) => setLoudness(Number(e.target.value))}
                className="w-full accent-amber-400"
              />
            </label>
          </div>

          {/* Actions */}
          <div className="flex flex-wrap gap-2 pt-1">
            <button
              onClick={handleAutoDirect}
              disabled={directing || !script.trim()}
              title="Use Sarvam 105B to rewrite into native script + expressive tags"
              className="flex items-center justify-center gap-1.5 rounded-xl border border-slate-700 bg-slate-800 px-3 py-2.5 text-xs font-semibold text-slate-100 hover:bg-slate-700 disabled:opacity-50"
            >
              {directing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wand2 className="h-4 w-4" />}
              Auto-Direct
            </button>
            <button
              onClick={handlePrismCheck}
              disabled={prismLoading || !script.trim()}
              title="Score emotion fit & fade risk using Sarvam Prism"
              className="flex items-center justify-center gap-1.5 rounded-xl border border-sky-500/40 bg-sky-500/10 px-3 py-2.5 text-xs font-semibold text-sky-300 hover:bg-sky-500/20 disabled:opacity-50"
            >
              {prismLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Gauge className="h-4 w-4" />}
              Prism Check
            </button>
            <button
              onClick={handleRunArena}
              disabled={running || (lint ? !lint.ok : false)}
              className="flex flex-1 items-center justify-center gap-2 rounded-xl bg-amber-400 px-4 py-2.5 text-sm font-bold text-slate-950 hover:bg-amber-300 disabled:opacity-50 transition"
            >
              {running ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" /> Generating...
                </>
              ) : (
                <>
                  <Play className="h-4 w-4 fill-current" /> RUN GAUNTLET
                </>
              )}
            </button>
          </div>
        </section>

        {/* Right Side: Panel 2 (Arena) + Panel 3 (Evaluation & Feedback) */}
        <div className="space-y-5 lg:col-span-7">
          {/* Panel 2: Side-by-Side Arena */}
          <section className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-sm font-bold uppercase tracking-wider text-sky-300">
                2. Side-by-Side Arena
              </h2>
              {proTakes.length > 1 && (
                <div className="flex gap-1">
                  {proTakes.map((_, idx) => (
                    <button
                      key={idx}
                      onClick={() => setActiveTakeIdx(idx)}
                      className={`rounded-md px-2 py-0.5 text-xs font-semibold ${
                        activeTakeIdx === idx
                          ? "bg-amber-400 text-slate-950"
                          : "bg-slate-800 text-slate-300"
                      }`}
                    >
                      Take {idx + 1}
                    </button>
                  ))}
                </div>
              )}
            </div>

            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {/* Beta Model Card */}
              <div className="rounded-xl border border-amber-400/40 bg-slate-950/90 p-4">
                <div className="mb-2 flex items-center justify-between">
                  <div className="flex items-center gap-1.5 text-sm font-bold text-amber-300">
                    <Sparkles className="h-4 w-4" /> Beta Model (Preview)
                  </div>
                  {activePro && (
                    <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[11px] text-slate-300">
                      {(activePro.latency_ms / 1000).toFixed(2)}s
                    </span>
                  )}
                </div>

                {activeProUrl ? (
                  <div className="space-y-3">
                    <audio controls src={activeProUrl} />
                    <div className="space-y-1 text-[11px] text-slate-400 font-mono">
                      <div>req_id: {activePro?.request_id || "—"}</div>
                      <div>chunks: {activePro?.chunks_sent}</div>
                      {activePro?.warnings && activePro.warnings.length > 0 && (
                        <div className="rounded bg-amber-500/10 p-2 text-amber-300">
                          warnings: {JSON.stringify(activePro.warnings)}
                        </div>
                      )}
                    </div>
                  </div>
                ) : (
                  <div className="flex h-24 items-center justify-center rounded-lg border border-dashed border-slate-800 text-xs text-slate-500">
                    Click RUN GAUNTLET to hear the directed performance
                  </div>
                )}
              </div>

              {/* Baseline Flash Card */}
              <div className="rounded-xl border border-slate-800 bg-slate-950/90 p-4">
                <div className="mb-2 flex items-center justify-between">
                  <div className="flex items-center gap-1.5 text-sm font-bold text-slate-200">
                    <Volume2 className="h-4 w-4 text-sky-400" /> Bulbul v4 Flash
                  </div>
                  {baseline && (
                    <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[11px] text-slate-300">
                      {(baseline.latency_ms / 1000).toFixed(2)}s
                    </span>
                  )}
                </div>

                {baselineUrl ? (
                  <div className="space-y-3">
                    <audio controls src={baselineUrl} />
                    <p className="text-[11px] text-slate-400 line-clamp-2">
                      Clean text: <span className="text-slate-300">{lint?.flash_text}</span>
                    </p>
                  </div>
                ) : baselineErr ? (
                  <div className="rounded-lg bg-rose-950/50 p-3 text-xs text-rose-300">{baselineErr}</div>
                ) : (
                  <div className="flex h-24 items-center justify-center rounded-lg border border-dashed border-slate-800 text-xs text-slate-500">
                    Tags stripped automatically for fair baseline comparison
                  </div>
                )}
              </div>
            </div>
          </section>

          {/* Panel 3: Evaluation & Feedback Exporter */}
          <section className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-bold uppercase tracking-wider text-emerald-300">
                3. Evaluation & Sarvam Feedback Log ({savedCount})
              </h2>
              <div className="flex gap-2">
                <a
                  href={`${API_URL}/api/feedback/export?fmt=md`}
                  className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-200 hover:bg-slate-700"
                >
                  <Download className="h-3.5 w-3.5" /> Report (.md)
                </a>
                <a
                  href={`${API_URL}/api/feedback/export?fmt=csv`}
                  className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-200 hover:bg-slate-700"
                >
                  <Download className="h-3.5 w-3.5" /> CSV
                </a>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-5">
              <label className="space-y-1">
                <span className="text-slate-400">Winner</span>
                <select
                  value={winner}
                  onChange={(e) => setWinner(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 p-1.5"
                >
                  <option value="pro">Beta Pro</option>
                  <option value="flash">Flash</option>
                  <option value="tie">Tie</option>
                </select>
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Emotion landed?</span>
                <select
                  value={emotionLanded}
                  onChange={(e) => setEmotionLanded(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 p-1.5"
                >
                  <option value="yes">Yes</option>
                  <option value="partial">Partial</option>
                  <option value="no">No</option>
                </select>
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Tag spoken?</span>
                <select
                  value={tagSpokenAloud}
                  onChange={(e) => setTagSpokenAloud(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 p-1.5"
                >
                  <option value="no">No</option>
                  <option value="yes">Yes (bug)</option>
                </select>
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Names right?</span>
                <select
                  value={pronunciationOk}
                  onChange={(e) => setPronunciationOk(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 p-1.5"
                >
                  <option value="yes">Yes</option>
                  <option value="no">No</option>
                </select>
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Fade seen?</span>
                <select
                  value={fadeNoticeable}
                  onChange={(e) => setFadeNoticeable(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 p-1.5"
                >
                  <option value="no">No</option>
                  <option value="yes">Yes</option>
                </select>
              </label>
            </div>

            <div className="mt-3 flex gap-2">
              <input
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Quick observation (e.g. 'whisper faded after sentence 2', 'great laugh timing')"
                className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:border-emerald-400 focus:outline-none"
              />
              <button
                onClick={handleSaveFeedback}
                className="rounded-xl bg-emerald-400 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-emerald-300"
              >
                Log Result
              </button>
            </div>
            {saveToast && (
              <p className="mt-2 flex items-center gap-1 text-xs text-emerald-300">
                <CheckCircle2 className="h-3.5 w-3.5" /> {saveToast}
              </p>
            )}
          </section>
        </div>
      </div>

      {/* Panel 4: Autonomous Stress-Test Agent */}
      <section className="mt-5 rounded-2xl border border-violet-500/30 bg-slate-900/80 p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-sm font-bold uppercase tracking-wider text-violet-300">
              <Bot className="h-4 w-4" /> 4. Autonomous Stress-Test Agent
            </h2>
            <p className="text-xs text-slate-400">
              Runs 5 targeted edge-case tests (Joy+Laugh, Whisper Fade, Fear→Happy, Native Script, Hard Tags) vs Flash and summarizes telemetry with Sarvam 105B.
            </p>
          </div>
          <button
            onClick={handleRunAgentSuite}
            disabled={agentRunning}
            className="flex items-center gap-2 rounded-xl bg-violet-500 px-4 py-2 text-xs font-bold text-white hover:bg-violet-400 disabled:opacity-50 transition"
          >
            {agentRunning ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" /> Running 5-Test Suite...
              </>
            ) : (
              <>
                <Bot className="h-4 w-4" /> Run Auto-Stress Agent
              </>
            )}
          </button>
        </div>

        {agentSummary && (
          <div className="mb-4 rounded-xl border border-violet-500/30 bg-slate-950/80 p-4">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-semibold text-violet-300">Agent QA Summary (Sarvam 105B)</span>
              <button
                onClick={copyAgentSummary}
                className="flex items-center gap-1 rounded-md border border-slate-700 bg-slate-800 px-2 py-0.5 text-[11px] text-slate-200 hover:bg-slate-700"
              >
                <Copy className="h-3 w-3" /> {copiedSummary ? "Copied!" : "Copy Summary"}
              </button>
            </div>
            <div className="whitespace-pre-wrap text-xs leading-relaxed text-slate-200">{agentSummary}</div>
          </div>
        )}

        {agentRows.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="py-2 pr-3">Test</th>
                  <th className="py-2 pr-3">Lang</th>
                  <th className="py-2 pr-3">Pro / Flash</th>
                  <th className="py-2 pr-3">Request ID</th>
                  <th className="py-2 pr-3">Warnings</th>
                  <th className="py-2">Audio (Beta Pro)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {agentRows.map((row) => (
                  <tr key={row.id}>
                    <td className="py-2.5 pr-3">
                      <div className="font-semibold text-slate-200">{row.title}</div>
                      <div className="text-[11px] text-slate-500">{row.category}</div>
                    </td>
                    <td className="py-2.5 pr-3 font-mono text-slate-300">{row.language_code}</td>
                    <td className="py-2.5 pr-3 font-mono text-slate-300">
                      {row.pro_ok ? `${(row.pro_latency_ms / 1000).toFixed(2)}s` : "ERR"} /{" "}
                      {row.flash_latency_ms ? `${(row.flash_latency_ms / 1000).toFixed(2)}s` : "—"}
                    </td>
                    <td className="py-2.5 pr-3 font-mono text-[11px] text-slate-400">
                      {row.pro_request_id || "—"}
                    </td>
                    <td className="py-2.5 pr-3 text-[11px] text-amber-300">
                      {row.pro_error
                        ? row.pro_error
                        : row.pro_warnings.length > 0
                        ? JSON.stringify(row.pro_warnings)
                        : "none"}
                    </td>
                    <td className="py-2.5 min-w-[200px]">
                      {row.pro_audio_base64 ? (
                        <audio controls src={`data:audio/wav;base64,${row.pro_audio_base64}`} />
                      ) : (
                        <span className="text-rose-400">No audio</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <footer className="mt-6 text-center text-xs text-slate-500">
        Audio clips generated by BhashaGauntlet are AI-generated. Always label AI voices where listeners could mistake them for a real person.
      </footer>
    </main>
  );
}
