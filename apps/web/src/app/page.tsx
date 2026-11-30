"use client";

import React, { useCallback, useEffect, useState } from "react";
import AIHighlightedText from "../components/AIHighlightedText";
import AIScoreGauge from "../components/AIScoreGauge";
import DiffViewer from "../components/DiffViewer";
import { MetricCard } from "../components/MetricCard";
import { PerplexityGraph } from "../components/PerplexityGraph";
import { ProfilePanel } from "../components/ProfilePanel";
import {
  AIDetectionReport,
  analyzeBasic,
  analyzeCoherence,
  analyzeLinguistic,
  analyzePerplexity,
  analyzeStylometry,
  detectAI,
  executeRevision,
  fetchHealth,
  listRevisionLogs,
} from "../lib/api";
import {
  AnalysisResult,
  AuthorProfile,
  PerplexityReport,
  RevisionExecutionResult,
  RevisionLogEntry,
  SemanticCoherenceReport,
} from "../types/api";

type WorkspaceTab = "detector" | "stylometry" | "profiles" | "history";
type EngineOption = "antigravity" | "local" | "ollama";
type ToneOption = "balanced" | "casual" | "editorial";

const SAMPLE_PRESETS: Array<{ id: string; label: string; text: string }> = [
  {
    id: "ai_buzzwords",
    label: "AI Buzzword Sample",
    text:
      "In the ever-evolving landscape of technology, it is paramount that we delve deep into the rich tapestry of innovation. " +
      "Furthermore, artificial intelligence serves as a testament to modern human ingenuity. " +
      "Moreover, these models play a pivotal role in shaping how organizations foster collaborative synergy. " +
      "Additionally, leaders must leverage dynamic frameworks to seamlessly transform contemporary workflows. " +
      "In conclusion, the multifaceted potential of this domain underscores our commitment to sustainable progress.",
  },
  {
    id: "ai_uniform",
    label: "Uniform Corporate AI",
    text:
      "Artificial intelligence is transforming many industries across the world. " +
      "Modern algorithms process large volumes of data with high precision. " +
      "These automated systems provide significant efficiencies for business operations. " +
      "Machine learning models continue to improve through extensive training datasets. " +
      "Organizations adopt advanced technologies to enhance operational productivity.",
  },
  {
    id: "human_prose",
    label: "Human Literary Prose",
    text:
      "Call me Ishmael. Some years ago—never mind how long precisely—having little or no money in my purse, " +
      "and nothing particular to interest me on shore, I thought I would sail about a little and see the watery part of the world. " +
      "It is a way I have of driving off the spleen and regulating the circulation. " +
      "Whenever I find myself growing grim about the mouth, I quietly take to the ship.",
  },
];

const GEMINI_MODELS = [
  { value: "gemini-3.8-flash-low", label: "Gemini 3.8 Flash (Low)" },
  { value: "gemini-3.8-flash-medium", label: "Gemini 3.8 Flash (Medium)" },
  { value: "gemini-4-hydrogen-low", label: "Gemini 4 Hydrogen (Low)" },
  { value: "gemini-4-hydrogen-medium", label: "Gemini 4 Hydrogen (Medium)" },
];

export default function Page() {
  const [text, setText] = useState("");
  const [activeTab, setActiveTab] = useState<WorkspaceTab>("detector");
  const [healthStatus, setHealthStatus] = useState<"checking" | "ok" | "error">("checking");

  // Detector & Humanizer state
  const [detecting, setDetecting] = useState(false);
  const [humanizing, setHumanizing] = useState(false);
  const [copied, setCopied] = useState(false);
  const [aiReport, setAiReport] = useState<AIDetectionReport | null>(null);
  const [detectorSubView, setDetectorSubView] = useState<"signals" | "heatmap">("signals");
  const [revisionResult, setRevisionResult] = useState<RevisionExecutionResult | null>(null);
  const [revisedAiReport, setRevisedAiReport] = useState<AIDetectionReport | null>(null);
  const [diffViewMode, setDiffViewMode] = useState<"side-by-side" | "raw">("side-by-side");

  // Engine & Tone options
  const [engine, setEngine] = useState<EngineOption>("local");
  const [geminiModel, setGeminiModel] = useState("gemini-3.8-flash-low");
  const [ollamaModel, setOllamaModel] = useState("llama3");
  const [ollamaUrl, setOllamaUrl] = useState("http://localhost:11434");
  const [tone, setTone] = useState<ToneOption>("balanced");

  // Deep Stylometry & Cadence state
  const [analyzingDeep, setAnalyzingDeep] = useState(false);
  const [basicResult, setBasicResult] = useState<AnalysisResult | null>(null);
  const [linguisticResult, setLinguisticResult] = useState<AnalysisResult | null>(null);
  const [stylometryResult, setStylometryResult] = useState<AnalysisResult | null>(null);
  const [coherenceReport, setCoherenceReport] = useState<SemanticCoherenceReport | null>(null);
  const [perplexityReport, setPerplexityReport] = useState<PerplexityReport | null>(null);

  // Author Profile & Revision History state
  const [activeProfile, setActiveProfile] = useState<AuthorProfile | null>(null);
  const [revisionLogs, setRevisionLogs] = useState<RevisionLogEntry[]>([]);
  const [loadingLogs, setLoadingLogs] = useState(false);

  const [error, setError] = useState<string | null>(null);

  const checkHealth = useCallback(() => {
    setHealthStatus("checking");
    fetchHealth()
      .then(() => setHealthStatus("ok"))
      .catch(() => setHealthStatus("error"));
  }, []);

  useEffect(() => {
    checkHealth();
  }, [checkHealth]);

  const loadHistory = useCallback(async () => {
    setLoadingLogs(true);
    try {
      const logs = await listRevisionLogs();
      setRevisionLogs(logs);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load revision history.");
    } finally {
      setLoadingLogs(false);
    }
  }, []);

  useEffect(() => {
    if (activeTab === "history") {
      loadHistory();
    }
  }, [activeTab, loadHistory]);

  const handleDetectAI = async (overrideText?: string) => {
    const target = overrideText ?? text;
    if (!target.trim()) return;
    setDetecting(true);
    setError(null);
    try {
      const report = await detectAI(target);
      setAiReport(report);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to detect AI.");
    } finally {
      setDetecting(false);
    }
  };

  const handleHumanize = async () => {
    if (!text.trim()) return;
    setHumanizing(true);
    setError(null);
    setRevisedAiReport(null);

    try {
      const provider = engine === "local" ? "mock" : engine;
      const model = engine === "ollama" ? ollamaModel : geminiModel;

      const [result, origReport] = await Promise.all([
        executeRevision(text, {
          profile: activeProfile,
          provider,
          model,
          endpointUrl: ollamaUrl,
          tone,
          useMock: engine === "local",
        }),
        aiReport ? Promise.resolve(aiReport) : detectAI(text).catch(() => null),
      ]);

      setRevisionResult(result);
      if (origReport) {
        setAiReport(origReport);
      }

      if (!result.success) {
        setError(result.error_message || "Humanization failed.");
        return;
      }

      if (result.revised_text) {
        try {
          const revReport = await detectAI(result.revised_text);
          setRevisedAiReport(revReport);
        } catch {
          setRevisedAiReport(null);
        }
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to humanize text.");
    } finally {
      setHumanizing(false);
    }
  };

  const handleRunDeepAnalysis = async () => {
    if (!text.trim()) return;
    setAnalyzingDeep(true);
    setError(null);
    try {
      const [basic, ling, stylo, coh, ppl] = await Promise.all([
        analyzeBasic(text),
        analyzeLinguistic(text),
        analyzeStylometry(text),
        analyzeCoherence(text),
        analyzePerplexity(text),
      ]);
      setBasicResult(basic);
      setLinguisticResult(ling);
      setStylometryResult(stylo);
      setCoherenceReport(coh);
      setPerplexityReport(ppl);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Deep stylometry analysis failed.");
    } finally {
      setAnalyzingDeep(false);
    }
  };

  const handleCopy = async () => {
    if (!revisionResult?.revised_text) return;
    try {
      if (navigator?.clipboard?.writeText) {
        await navigator.clipboard.writeText(revisionResult.revised_text);
      } else {
        const temp = document.createElement("textarea");
        temp.value = revisionResult.revised_text;
        document.body.appendChild(temp);
        temp.select();
        document.execCommand("copy");
        document.body.removeChild(temp);
      }
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setError("Could not access clipboard automatically. Please select and copy the revised text manually.");
    }
  };

  const handleUseRevised = () => {
    if (revisionResult?.revised_text) {
      setText(revisionResult.revised_text);
      setRevisionResult(null);
      if (revisedAiReport) {
        setAiReport(revisedAiReport);
      }
      setRevisedAiReport(null);
    }
  };

  const loadPreset = (presetText: string) => {
    setText(presetText);
    setAiReport(null);
    setRevisionResult(null);
    setRevisedAiReport(null);
    setError(null);
  };

  const charCount = text.length;
  const wordCount = text.trim() ? text.trim().split(/\s+/).length : 0;
  const sentenceEstimate = text.trim() ? text.split(/[.!?]+/).filter((s) => s.trim()).length : 0;

  const getMetricVal = (res: AnalysisResult | null, key: string): number => {
    const val = res?.metrics?.[key]?.value;
    return typeof val === "number" ? val : 0;
  };

  const tabs: Array<{ id: WorkspaceTab; label: string }> = [
    { id: "detector", label: "Detector & Humanizer" },
    { id: "stylometry", label: "Stylometry & Cadence" },
    { id: "profiles", label: "Author Profiles" },
    { id: "history", label: "Revision History" },
  ];

  return (
    <div
      style={{
        minHeight: "100vh",
        backgroundColor: "var(--bg-color)",
        color: "var(--text-main)",
        display: "flex",
        flexDirection: "column",
      }}
    >
      {/* Top Navigation Header */}
      <header
        style={{
          padding: "0.9rem 2rem",
          borderBottom: "1px solid var(--border-color)",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          flexWrap: "wrap",
          gap: "1rem",
          backgroundColor: "var(--card-bg)",
        }}
      >
        <div style={{ display: "flex", alignItems: "baseline", gap: "0.85rem", flexWrap: "wrap" }}>
          <h1 style={{ margin: 0, fontSize: "1.4rem", fontWeight: 700, letterSpacing: "-0.02em" }}>
            WriteForge
          </h1>
          <span style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>
            AI Detector, Humanizer & Stylometry Studio
          </span>
        </div>

        {/* Navigation Tabs */}
        <nav style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
          {tabs.map((tab) => {
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                style={{
                  padding: "0.45rem 0.9rem",
                  borderRadius: "6px",
                  border: active ? "1px solid var(--accent-color)" : "1px solid transparent",
                  backgroundColor: active ? "rgba(79, 128, 255, 0.16)" : "transparent",
                  color: active ? "#ffffff" : "var(--text-muted)",
                  fontSize: "0.84rem",
                  fontWeight: active ? 600 : 500,
                  cursor: "pointer",
                }}
              >
                {tab.label}
              </button>
            );
          })}
        </nav>

        {/* Active Profile + System Health */}
        <div style={{ display: "flex", alignItems: "center", gap: "0.9rem" }}>
          {activeProfile && (
            <span
              style={{
                fontSize: "0.75rem",
                padding: "0.2rem 0.6rem",
                borderRadius: "9999px",
                backgroundColor: "rgba(52, 211, 153, 0.14)",
                border: "1px solid rgba(52, 211, 153, 0.35)",
                color: "var(--success-color)",
                fontWeight: 600,
              }}
            >
              Voice: {activeProfile.author_name}
            </span>
          )}
          <button
            onClick={checkHealth}
            title="Click to re-check API connection"
            style={{
              display: "flex",
              alignItems: "center",
              gap: "0.45rem",
              background: "none",
              border: "1px solid var(--border-color)",
              borderRadius: "9999px",
              padding: "0.25rem 0.65rem",
              cursor: "pointer",
              color: "var(--text-muted)",
              fontSize: "0.78rem",
            }}
          >
            <span
              style={{
                width: "8px",
                height: "8px",
                borderRadius: "50%",
                backgroundColor:
                  healthStatus === "ok"
                    ? "var(--success-color)"
                    : healthStatus === "checking"
                    ? "#eab308"
                    : "#ef4444",
              }}
            />
            {healthStatus === "ok"
              ? "API Online"
              : healthStatus === "checking"
              ? "Checking..."
              : "API Offline"}
          </button>
        </div>
      </header>

      {/* Main Container */}
      <main
        style={{
          flex: 1,
          padding: "1.75rem 2rem",
          maxWidth: "1440px",
          margin: "0 auto",
          width: "100%",
          display: "flex",
          flexDirection: "column",
          gap: "1.5rem",
        }}
      >
        {error && (
          <div
            style={{
              backgroundColor: "rgba(239, 68, 68, 0.1)",
              border: "1px solid #ef4444",
              color: "#fca5a5",
              padding: "0.75rem 1rem",
              borderRadius: "8px",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              fontSize: "0.88rem",
            }}
          >
            <span>{error}</span>
            <button
              onClick={() => setError(null)}
              style={{
                background: "none",
                border: "none",
                color: "#fca5a5",
                cursor: "pointer",
                fontWeight: 700,
              }}
            >
              Dismiss
            </button>
          </div>
        )}

        {/* TAB 1: DETECTOR & HUMANIZER */}
        {activeTab === "detector" && (
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(460px, 1fr))",
              gap: "1.75rem",
              alignItems: "start",
            }}
          >
            {/* Left Editor & Controls Column */}
            <section style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              {/* Sample Preset Bar */}
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  flexWrap: "wrap",
                  gap: "0.5rem",
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: "0.4rem", flexWrap: "wrap" }}>
                  <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>Samples:</span>
                  {SAMPLE_PRESETS.map((preset) => (
                    <button
                      key={preset.id}
                      onClick={() => loadPreset(preset.text)}
                      style={{
                        backgroundColor: "var(--card-bg)",
                        border: "1px solid var(--border-color)",
                        color: "var(--text-main)",
                        borderRadius: "9999px",
                        padding: "0.22rem 0.65rem",
                        fontSize: "0.76rem",
                        cursor: "pointer",
                      }}
                    >
                      {preset.label}
                    </button>
                  ))}
                </div>
                <button
                  onClick={() => {
                    setText("");
                    setAiReport(null);
                    setRevisionResult(null);
                    setRevisedAiReport(null);
                    setError(null);
                  }}
                  style={{
                    background: "none",
                    border: "none",
                    color: "var(--text-muted)",
                    cursor: "pointer",
                    fontSize: "0.8rem",
                    textDecoration: "underline",
                  }}
                >
                  Clear
                </button>
              </div>

              <textarea
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Paste your draft or AI-generated text here to inspect markers, sentence cadence, or humanize..."
                rows={13}
                style={{
                  width: "100%",
                  backgroundColor: "var(--card-bg)",
                  border: "1px solid var(--border-color)",
                  borderRadius: "8px",
                  padding: "1rem",
                  color: "var(--text-main)",
                  fontSize: "0.97rem",
                  lineHeight: "1.6",
                  resize: "vertical",
                }}
              />

              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  color: "var(--text-muted)",
                  fontSize: "0.82rem",
                }}
              >
                <span>
                  {wordCount} words &bull; {sentenceEstimate} sentences &bull; {charCount} chars
                </span>
                {activeProfile && (
                  <span style={{ color: "var(--success-color)" }}>
                    Aligning to {activeProfile.author_name}
                  </span>
                )}
              </div>

              {/* Engine & Tone Configuration Card */}
              <div
                style={{
                  backgroundColor: "var(--card-bg)",
                  border: "1px solid var(--border-color)",
                  borderRadius: "8px",
                  padding: "0.85rem 1rem",
                  display: "flex",
                  flexDirection: "column",
                  gap: "0.75rem",
                }}
              >
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
                    gap: "0.75rem",
                  }}
                >
                  <label style={{ display: "flex", flexDirection: "column", gap: "0.25rem", fontSize: "0.78rem", color: "var(--text-muted)" }}>
                    Rewriting Engine
                    <select
                      value={engine}
                      onChange={(e) => setEngine(e.target.value as EngineOption)}
                      style={{
                        backgroundColor: "var(--bg-color)",
                        border: "1px solid var(--border-color)",
                        borderRadius: "6px",
                        padding: "0.45rem 0.6rem",
                        color: "var(--text-main)",
                        fontSize: "0.84rem",
                      }}
                    >
                      <option value="local">Local Rule Humanizer (Instant)</option>
                      <option value="antigravity">Gemini (Antigravity CLI)</option>
                      <option value="ollama">Local Ollama Daemon</option>
                    </select>
                  </label>

                  <label style={{ display: "flex", flexDirection: "column", gap: "0.25rem", fontSize: "0.78rem", color: "var(--text-muted)" }}>
                    Voice & Tone
                    <select
                      value={tone}
                      onChange={(e) => setTone(e.target.value as ToneOption)}
                      style={{
                        backgroundColor: "var(--bg-color)",
                        border: "1px solid var(--border-color)",
                        borderRadius: "6px",
                        padding: "0.45rem 0.6rem",
                        color: "var(--text-main)",
                        fontSize: "0.84rem",
                      }}
                    >
                      <option value="balanced">Balanced (Natural)</option>
                      <option value="casual">Casual (Conversational)</option>
                      <option value="editorial">Editorial (Crisp Prose)</option>
                    </select>
                  </label>

                  {engine === "antigravity" && (
                    <label style={{ display: "flex", flexDirection: "column", gap: "0.25rem", fontSize: "0.78rem", color: "var(--text-muted)" }}>
                      Gemini Model
                      <select
                        value={geminiModel}
                        onChange={(e) => setGeminiModel(e.target.value)}
                        style={{
                          backgroundColor: "var(--bg-color)",
                          border: "1px solid var(--border-color)",
                          borderRadius: "6px",
                          padding: "0.45rem 0.6rem",
                          color: "var(--text-main)",
                          fontSize: "0.84rem",
                        }}
                      >
                        {GEMINI_MODELS.map((m) => (
                          <option key={m.value} value={m.value}>
                            {m.label}
                          </option>
                        ))}
                      </select>
                    </label>
                  )}

                  {engine === "ollama" && (
                    <>
                      <label style={{ display: "flex", flexDirection: "column", gap: "0.25rem", fontSize: "0.78rem", color: "var(--text-muted)" }}>
                        Ollama Model
                        <input
                          type="text"
                          value={ollamaModel}
                          onChange={(e) => setOllamaModel(e.target.value)}
                          style={{
                            backgroundColor: "var(--bg-color)",
                            border: "1px solid var(--border-color)",
                            borderRadius: "6px",
                            padding: "0.42rem 0.6rem",
                            color: "var(--text-main)",
                            fontSize: "0.84rem",
                          }}
                        />
                      </label>
                      <label style={{ display: "flex", flexDirection: "column", gap: "0.25rem", fontSize: "0.78rem", color: "var(--text-muted)" }}>
                        Ollama Endpoint
                        <input
                          type="text"
                          value={ollamaUrl}
                          onChange={(e) => setOllamaUrl(e.target.value)}
                          style={{
                            backgroundColor: "var(--bg-color)",
                            border: "1px solid var(--border-color)",
                            borderRadius: "6px",
                            padding: "0.42rem 0.6rem",
                            color: "var(--text-main)",
                            fontSize: "0.84rem",
                          }}
                        />
                      </label>
                    </>
                  )}
                </div>
              </div>

              {/* Action Buttons */}
              <div style={{ display: "flex", gap: "0.85rem" }}>
                <button
                  onClick={() => handleDetectAI()}
                  disabled={detecting || !text.trim()}
                  style={{
                    flex: 1,
                    padding: "0.8rem 1.25rem",
                    backgroundColor: "var(--accent-color)",
                    color: "#ffffff",
                    border: "none",
                    borderRadius: "7px",
                    fontSize: "0.95rem",
                    fontWeight: 700,
                    cursor: detecting || !text.trim() ? "not-allowed" : "pointer",
                    opacity: detecting || !text.trim() ? 0.65 : 1,
                  }}
                >
                  {detecting ? "Analyzing Signals..." : "Detect AI"}
                </button>
                <button
                  onClick={handleHumanize}
                  disabled={humanizing || !text.trim()}
                  style={{
                    flex: 1,
                    padding: "0.8rem 1.25rem",
                    backgroundColor: "var(--success-color)",
                    color: "#0b0e14",
                    border: "none",
                    borderRadius: "7px",
                    fontSize: "0.95rem",
                    fontWeight: 700,
                    cursor: humanizing || !text.trim() ? "not-allowed" : "pointer",
                    opacity: humanizing || !text.trim() ? 0.65 : 1,
                  }}
                >
                  {humanizing ? "Humanizing..." : "Humanize Text"}
                </button>
              </div>
            </section>

            {/* Right Diagnostic & Diff Results Column */}
            <section style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
              {!aiReport && !revisionResult && !detecting && !humanizing && (
                <div
                  style={{
                    minHeight: "340px",
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "center",
                    justifyContent: "center",
                    gap: "0.5rem",
                    border: "2px dashed var(--border-color)",
                    borderRadius: "8px",
                    color: "var(--text-muted)",
                    padding: "2rem",
                    textAlign: "center",
                  }}
                >
                  <p style={{ fontSize: "0.98rem", color: "var(--text-main)", fontWeight: 600 }}>
                    Ready to inspect or humanize your draft
                  </p>
                  <p style={{ fontSize: "0.85rem", maxWidth: "420px" }}>
                    Select a sample preset or paste your own text, then run <strong>Detect AI</strong> for
                    multi-signal diagnostics or <strong>Humanize Text</strong> for live before/after rewriting.
                  </p>
                </div>
              )}

              {aiReport && (
                <div
                  style={{
                    backgroundColor: "var(--card-bg)",
                    border: "1px solid var(--border-color)",
                    borderRadius: "8px",
                    padding: "1.35rem",
                    display: "flex",
                    flexDirection: "column",
                    gap: "1.25rem",
                  }}
                >
                  <AIScoreGauge
                    score={aiReport.ai_score_percent}
                    verdict={aiReport.verdict}
                    confidence={aiReport.confidence}
                  />

                  {/* Sub-view switcher: Signal Breakdown vs Sentence Heatmap */}
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      borderBottom: "1px solid var(--border-color)",
                      paddingBottom: "0.65rem",
                      flexWrap: "wrap",
                      gap: "0.5rem",
                    }}
                  >
                    <h4 style={{ margin: 0, fontSize: "0.95rem" }}>Diagnostic Breakdown</h4>
                    <div
                      style={{
                        display: "flex",
                        gap: "0.3rem",
                        backgroundColor: "var(--bg-color)",
                        padding: "0.2rem",
                        borderRadius: "6px",
                        border: "1px solid var(--border-color)",
                      }}
                    >
                      <button
                        onClick={() => setDetectorSubView("signals")}
                        style={{
                          padding: "0.25rem 0.6rem",
                          fontSize: "0.78rem",
                          borderRadius: "4px",
                          border: "none",
                          backgroundColor: detectorSubView === "signals" ? "var(--accent-color)" : "transparent",
                          color: detectorSubView === "signals" ? "#fff" : "var(--text-muted)",
                          cursor: "pointer",
                          fontWeight: 600,
                        }}
                      >
                        Signal Weights
                      </button>
                      <button
                        onClick={() => setDetectorSubView("heatmap")}
                        style={{
                          padding: "0.25rem 0.6rem",
                          fontSize: "0.78rem",
                          borderRadius: "4px",
                          border: "none",
                          backgroundColor: detectorSubView === "heatmap" ? "var(--accent-color)" : "transparent",
                          color: detectorSubView === "heatmap" ? "#fff" : "var(--text-muted)",
                          cursor: "pointer",
                          fontWeight: 600,
                        }}
                      >
                        Sentence Heatmap
                      </button>
                    </div>
                  </div>

                  {detectorSubView === "signals" ? (
                    <div style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
                      {aiReport.signals.map((sig, idx) => (
                        <div key={idx} style={{ display: "flex", flexDirection: "column", gap: "0.22rem" }}>
                          <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.84rem" }}>
                            <span>
                              {sig.name}{" "}
                              <span style={{ color: "var(--text-muted)", fontSize: "0.76rem" }}>
                                ({Math.round(sig.weight * 100)}%)
                              </span>
                            </span>
                            <span style={{ fontWeight: 600 }}>{Math.round(sig.sub_score * 100)}%</span>
                          </div>
                          <div
                            style={{
                              height: "7px",
                              backgroundColor: "var(--bg-color)",
                              borderRadius: "4px",
                              overflow: "hidden",
                            }}
                          >
                            <div
                              style={{
                                height: "100%",
                                width: `${sig.sub_score * 100}%`,
                                backgroundColor:
                                  sig.sub_score > 0.6
                                    ? "var(--danger-color)"
                                    : sig.sub_score > 0.35
                                    ? "var(--warning-color)"
                                    : "var(--success-color)",
                                transition: "width 0.45s ease-out",
                              }}
                            />
                          </div>
                          <span style={{ fontSize: "0.74rem", color: "var(--text-muted)" }}>
                            {sig.description}
                          </span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <AIHighlightedText
                      sentences={aiReport.sentence_scores || []}
                      matchedWords={aiReport.matched_words || []}
                      matchedPhrases={aiReport.matched_phrases || []}
                    />
                  )}

                  {/* Detected Lexical Fingerprints Pills */}
                  {((aiReport.matched_words?.length ?? 0) > 0 ||
                    (aiReport.matched_phrases?.length ?? 0) > 0 ||
                    (aiReport.matched_starters?.length ?? 0) > 0) && (
                    <div
                      style={{
                        backgroundColor: "var(--bg-color)",
                        border: "1px solid var(--border-color)",
                        borderRadius: "6px",
                        padding: "0.75rem",
                        display: "flex",
                        flexDirection: "column",
                        gap: "0.45rem",
                      }}
                    >
                      <span style={{ fontSize: "0.74rem", color: "var(--text-muted)", fontWeight: 600, textTransform: "uppercase" }}>
                        Detected LLM Markers
                      </span>
                      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem" }}>
                        {aiReport.matched_phrases?.map((p, idx) => (
                          <span
                            key={`p-${idx}`}
                            style={{
                              fontSize: "0.74rem",
                              padding: "2px 8px",
                              borderRadius: "4px",
                              backgroundColor: "rgba(239, 68, 68, 0.16)",
                              border: "1px solid rgba(239, 68, 68, 0.4)",
                              color: "#fca5a5",
                            }}
                          >
                            &ldquo;{p}&rdquo;
                          </span>
                        ))}
                        {aiReport.matched_starters?.map((st, idx) => (
                          <span
                            key={`s-${idx}`}
                            style={{
                              fontSize: "0.74rem",
                              padding: "2px 8px",
                              borderRadius: "4px",
                              backgroundColor: "rgba(234, 179, 8, 0.14)",
                              border: "1px solid rgba(234, 179, 8, 0.35)",
                              color: "#fde047",
                            }}
                          >
                            Starter: {st}
                          </span>
                        ))}
                        {aiReport.matched_words?.map((w, idx) => (
                          <span
                            key={`w-${idx}`}
                            style={{
                              fontSize: "0.74rem",
                              padding: "2px 8px",
                              borderRadius: "4px",
                              backgroundColor: "var(--card-elevated)",
                              border: "1px solid var(--border-color)",
                              color: "var(--text-main)",
                            }}
                          >
                            {w}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  <div
                    style={{
                      backgroundColor: "rgba(79, 128, 255, 0.1)",
                      padding: "0.85rem 1rem",
                      borderRadius: "6px",
                      fontSize: "0.86rem",
                      color: "var(--text-main)",
                      borderLeft: "3px solid var(--accent-color)",
                    }}
                  >
                    {aiReport.summary}
                  </div>
                </div>
              )}

              {revisionResult && (
                <div
                  style={{
                    backgroundColor: "var(--card-bg)",
                    border: "1px solid var(--border-color)",
                    borderRadius: "8px",
                    padding: "1.35rem",
                    display: "flex",
                    flexDirection: "column",
                    gap: "1.15rem",
                  }}
                >
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      flexWrap: "wrap",
                      gap: "0.65rem",
                      borderBottom: "1px solid var(--border-color)",
                      paddingBottom: "0.75rem",
                    }}
                  >
                    <div style={{ display: "flex", alignItems: "center", gap: "0.55rem", flexWrap: "wrap" }}>
                      <h3 style={{ margin: 0, fontSize: "1.1rem" }}>Humanized Output</h3>
                      {revisionResult.provider_used && (
                        <span
                          style={{
                            fontSize: "0.72rem",
                            padding: "0.18rem 0.55rem",
                            borderRadius: "9999px",
                            backgroundColor: "rgba(79, 128, 255, 0.14)",
                            color: "#93c5fd",
                            border: "1px solid rgba(79, 128, 255, 0.35)",
                            fontWeight: 600,
                          }}
                        >
                          {revisionResult.provider_used}
                          {revisionResult.model_used ? ` (${revisionResult.model_used})` : ""}
                        </span>
                      )}
                    </div>

                    <div
                      style={{
                        display: "flex",
                        gap: "0.3rem",
                        backgroundColor: "var(--bg-color)",
                        padding: "0.2rem",
                        borderRadius: "6px",
                        border: "1px solid var(--border-color)",
                      }}
                    >
                      <button
                        onClick={() => setDiffViewMode("side-by-side")}
                        style={{
                          padding: "0.25rem 0.65rem",
                          fontSize: "0.78rem",
                          borderRadius: "4px",
                          border: "none",
                          backgroundColor: diffViewMode === "side-by-side" ? "var(--accent-color)" : "transparent",
                          color: diffViewMode === "side-by-side" ? "#fff" : "var(--text-muted)",
                          cursor: "pointer",
                          fontWeight: 600,
                        }}
                      >
                        Side-by-Side Diff
                      </button>
                      <button
                        onClick={() => setDiffViewMode("raw")}
                        style={{
                          padding: "0.25rem 0.65rem",
                          fontSize: "0.78rem",
                          borderRadius: "4px",
                          border: "none",
                          backgroundColor: diffViewMode === "raw" ? "var(--accent-color)" : "transparent",
                          color: diffViewMode === "raw" ? "#fff" : "var(--text-muted)",
                          cursor: "pointer",
                          fontWeight: 600,
                        }}
                      >
                        Clean View
                      </button>
                    </div>
                  </div>

                  {/* AI Probability Impact Banner */}
                  {(aiReport || revisedAiReport || revisionResult.ai_score_before !== undefined) && (
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        padding: "0.75rem 1rem",
                        borderRadius: "6px",
                        backgroundColor: "rgba(52, 211, 153, 0.08)",
                        border: "1px solid rgba(52, 211, 153, 0.25)",
                        fontSize: "0.85rem",
                        flexWrap: "wrap",
                        gap: "0.5rem",
                      }}
                    >
                      <div style={{ display: "flex", alignItems: "center", gap: "0.65rem" }}>
                        <span style={{ color: "var(--text-muted)" }}>AI Score:</span>
                        <span
                          style={{
                            fontWeight: 700,
                            color:
                              (revisionResult.ai_score_before ?? aiReport?.ai_score_percent ?? 0) > 60
                                ? "#f87171"
                                : "#fbbf24",
                          }}
                        >
                          {revisionResult.ai_score_before ?? aiReport?.ai_score_percent ?? "—"}%
                        </span>
                        <span>&rarr;</span>
                        <span style={{ fontWeight: 700, color: "var(--success-color)", fontSize: "0.96rem" }}>
                          {revisedAiReport
                            ? `${revisedAiReport.ai_score_percent}% (${revisedAiReport.verdict})`
                            : revisionResult.ai_score_after !== null && revisionResult.ai_score_after !== undefined
                            ? `${revisionResult.ai_score_after}%`
                            : "—"}
                        </span>
                      </div>
                      {(() => {
                        const beforeScore = revisionResult.ai_score_before ?? aiReport?.ai_score_percent;
                        const afterScore = revisedAiReport?.ai_score_percent ?? revisionResult.ai_score_after;
                        if (
                          beforeScore !== null &&
                          beforeScore !== undefined &&
                          afterScore !== null &&
                          afterScore !== undefined &&
                          beforeScore > afterScore
                        ) {
                          return (
                            <span style={{ fontSize: "0.76rem", color: "var(--success-color)", fontWeight: 600 }}>
                              &darr; {beforeScore - afterScore}% reduction
                            </span>
                          );
                        }
                        return null;
                      })()}
                    </div>
                  )}

                  {/* Cadence & Metric Shift Strip */}
                  {Object.keys(revisionResult.metrics_before).length > 0 && (
                    <div
                      style={{
                        display: "grid",
                        gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))",
                        gap: "0.6rem",
                        backgroundColor: "var(--bg-color)",
                        border: "1px solid var(--border-color)",
                        borderRadius: "6px",
                        padding: "0.65rem 0.85rem",
                        fontSize: "0.76rem",
                      }}
                    >
                      {["sentence_length_std_dev", "burstiness", "type_token_ratio", "word_count"].map((k) => {
                        if (revisionResult.metrics_before[k] === undefined) return null;
                        return (
                          <div key={k}>
                            <div style={{ color: "var(--text-muted)", textTransform: "capitalize" }}>
                              {k.replace(/_/g, " ")}
                            </div>
                            <div style={{ fontWeight: 600, color: "var(--text-main)" }}>
                              {revisionResult.metrics_before[k].toFixed(2)} &rarr;{" "}
                              <span style={{ color: "#60a5fa" }}>
                                {revisionResult.metrics_after[k]?.toFixed(2) ?? "—"}
                              </span>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {diffViewMode === "side-by-side" ? (
                    <DiffViewer
                      originalText={revisionResult.original_text}
                      revisedText={revisionResult.revised_text}
                    />
                  ) : (
                    <div
                      style={{
                        display: "grid",
                        gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
                        gap: "1rem",
                      }}
                    >
                      <div
                        style={{
                          backgroundColor: "var(--bg-color)",
                          padding: "1rem",
                          borderRadius: "6px",
                          border: "1px solid var(--border-color)",
                          fontSize: "0.93rem",
                          lineHeight: "1.6",
                          color: "var(--text-muted)",
                          maxHeight: "340px",
                          overflowY: "auto",
                          whiteSpace: "pre-wrap",
                        }}
                      >
                        <div style={{ marginBottom: "0.5rem", fontWeight: 700, fontSize: "0.73rem", textTransform: "uppercase" }}>
                          Original Text
                        </div>
                        {revisionResult.original_text}
                      </div>

                      <div
                        style={{
                          backgroundColor: "rgba(52, 211, 153, 0.05)",
                          padding: "1rem",
                          borderRadius: "6px",
                          border: "1px solid var(--success-color)",
                          fontSize: "0.93rem",
                          lineHeight: "1.6",
                          color: "var(--text-main)",
                          maxHeight: "340px",
                          overflowY: "auto",
                          whiteSpace: "pre-wrap",
                        }}
                      >
                        <div style={{ marginBottom: "0.5rem", fontWeight: 700, fontSize: "0.73rem", textTransform: "uppercase", color: "var(--success-color)" }}>
                          Humanized Text
                        </div>
                        {revisionResult.revised_text}
                      </div>
                    </div>
                  )}

                  <div style={{ display: "flex", gap: "0.85rem" }}>
                    <button
                      onClick={handleCopy}
                      style={{
                        flex: 1,
                        padding: "0.62rem",
                        backgroundColor: copied ? "rgba(52, 211, 153, 0.2)" : "transparent",
                        color: copied ? "var(--success-color)" : "var(--text-main)",
                        border: copied ? "1px solid var(--success-color)" : "1px solid var(--border-color)",
                        borderRadius: "6px",
                        cursor: "pointer",
                        fontSize: "0.88rem",
                        fontWeight: 600,
                      }}
                    >
                      {copied ? "Copied to Clipboard" : "Copy Humanized Text"}
                    </button>
                    <button
                      onClick={handleUseRevised}
                      style={{
                        flex: 1,
                        padding: "0.62rem",
                        backgroundColor: "var(--accent-color)",
                        color: "#fff",
                        border: "none",
                        borderRadius: "6px",
                        cursor: "pointer",
                        fontSize: "0.88rem",
                        fontWeight: 600,
                      }}
                    >
                      Use as Main Input
                    </button>
                  </div>
                </div>
              )}
            </section>
          </div>
        )}

        {/* TAB 2: DEEP STYLOMETRY & CADENCE */}
        {activeTab === "stylometry" && (
          <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
            <div
              style={{
                backgroundColor: "var(--card-bg)",
                border: "1px solid var(--border-color)",
                borderRadius: "8px",
                padding: "1.25rem",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                flexWrap: "wrap",
                gap: "1rem",
              }}
            >
              <div>
                <h2 style={{ fontSize: "1.15rem", fontWeight: 600 }}>Deep Stylometry & Cadence Lab</h2>
                <p style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
                  Inspect Yule&apos;s K, Simpson&apos;s diversity, function word distribution, semantic continuity, and sentence perplexity trajectories.
                </p>
              </div>
              <button
                onClick={handleRunDeepAnalysis}
                disabled={analyzingDeep || !text.trim()}
                style={{
                  backgroundColor: "var(--accent-color)",
                  color: "#fff",
                  border: "none",
                  borderRadius: "6px",
                  padding: "0.65rem 1.25rem",
                  fontWeight: 600,
                  cursor: analyzingDeep || !text.trim() ? "not-allowed" : "pointer",
                  opacity: analyzingDeep || !text.trim() ? 0.65 : 1,
                }}
              >
                {analyzingDeep ? "Computing Metrics..." : "Run Full Stylometric Suite"}
              </button>
            </div>

            {!text.trim() && (
              <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>
                Enter text in the Detector &amp; Humanizer tab first to inspect full stylometric metrics.
              </p>
            )}

            {basicResult && linguisticResult && stylometryResult && (
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))",
                  gap: "1rem",
                }}
              >
                <MetricCard
                  label="Words / Sentences"
                  value={`${getMetricVal(basicResult, "word_count")} / ${getMetricVal(basicResult, "sentence_count")}`}
                  description="Total tokens and sentence count"
                />
                <MetricCard
                  label="Sentence Length Std Dev"
                  value={getMetricVal(linguisticResult, "sentence_length_std_dev")}
                  unit="words"
                  description="Higher variation indicates natural human cadence"
                  badge={{
                    text: getMetricVal(linguisticResult, "sentence_length_std_dev") >= 5 ? "Varied" : "Uniform",
                    variant: getMetricVal(linguisticResult, "sentence_length_std_dev") >= 5 ? "success" : "warning",
                  }}
                />
                <MetricCard
                  label="Type-Token Ratio"
                  value={getMetricVal(linguisticResult, "type_token_ratio")}
                  description="Unique words divided by total words"
                />
                <MetricCard
                  label="Function Word Ratio"
                  value={getMetricVal(stylometryResult, "function_word_ratio")}
                  description="Proportion of closed-class pronouns, prepositions, conjunctions"
                />
                <MetricCard
                  label="Yule's K"
                  value={getMetricVal(stylometryResult, "yules_k")}
                  description="Vocabulary repetition characteristic"
                />
                <MetricCard
                  label="Flesch-Kincaid Grade"
                  value={getMetricVal(stylometryResult, "flesch_kincaid_grade")}
                  description="Estimated reading grade level"
                />
              </div>
            )}

            <PerplexityGraph report={perplexityReport} />

            {coherenceReport && (
              <div
                style={{
                  backgroundColor: "var(--card-bg)",
                  border: "1px solid var(--border-color)",
                  borderRadius: "8px",
                  padding: "1.25rem",
                  display: "flex",
                  flexDirection: "column",
                  gap: "0.5rem",
                }}
              >
                <h3 style={{ fontSize: "1.02rem", fontWeight: 600 }}>Semantic Coherence Summary</h3>
                <p style={{ fontSize: "0.86rem", color: "var(--text-muted)" }}>{coherenceReport.summary}</p>
                <div style={{ display: "flex", gap: "1.5rem", flexWrap: "wrap", fontSize: "0.84rem", marginTop: "0.25rem" }}>
                  <span>Paragraph Coherence: <strong>{coherenceReport.mean_paragraph_coherence.toFixed(3)}</strong></span>
                  <span>Sentence Coherence: <strong>{coherenceReport.mean_sentence_coherence.toFixed(3)}</strong></span>
                  <span>Lexical Repetition: <strong>{coherenceReport.lexical_repetition_rate.toFixed(3)}</strong></span>
                  <span>Abrupt Shifts: <strong>{coherenceReport.abrupt_transitions_count}</strong></span>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 3: AUTHOR PROFILES */}
        {activeTab === "profiles" && (
          <ProfilePanel
            currentText={text}
            activeProfile={activeProfile}
            onProfileSelect={setActiveProfile}
          />
        )}

        {/* TAB 4: REVISION HISTORY */}
        {activeTab === "history" && (
          <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <h2 style={{ fontSize: "1.15rem", fontWeight: 600 }}>Persisted Revision History</h2>
              <button
                onClick={loadHistory}
                disabled={loadingLogs}
                style={{
                  backgroundColor: "var(--card-bg)",
                  border: "1px solid var(--border-color)",
                  color: "var(--text-main)",
                  borderRadius: "6px",
                  padding: "0.45rem 0.9rem",
                  fontSize: "0.84rem",
                  cursor: "pointer",
                }}
              >
                {loadingLogs ? "Refreshing..." : "Refresh"}
              </button>
            </div>

            {revisionLogs.length === 0 ? (
              <div
                style={{
                  backgroundColor: "var(--card-bg)",
                  border: "1px dashed var(--border-color)",
                  borderRadius: "8px",
                  padding: "2rem",
                  textAlign: "center",
                  color: "var(--text-muted)",
                  fontSize: "0.9rem",
                }}
              >
                {loadingLogs ? "Loading revision logs..." : "No persisted revisions logged yet. Humanize a draft to record history."}
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
                {revisionLogs.map((log) => (
                  <div
                    key={log.id}
                    style={{
                      backgroundColor: "var(--card-bg)",
                      border: "1px solid var(--border-color)",
                      borderRadius: "8px",
                      padding: "1rem 1.25rem",
                      display: "flex",
                      flexDirection: "column",
                      gap: "0.6rem",
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem", fontSize: "0.8rem", color: "var(--text-muted)" }}>
                      <span>
                        {new Date(log.created_at).toLocaleString()}
                        {log.author_name ? ` • Target Voice: ${log.author_name}` : ""}
                      </span>
                      <button
                        onClick={() => {
                          setText(log.revised_text);
                          setActiveTab("detector");
                        }}
                        style={{
                          background: "none",
                          border: "1px solid var(--border-color)",
                          color: "var(--accent-color)",
                          borderRadius: "4px",
                          padding: "0.2rem 0.6rem",
                          cursor: "pointer",
                          fontSize: "0.78rem",
                          fontWeight: 600,
                        }}
                      >
                        Load Revised into Editor
                      </button>
                    </div>
                    <div
                      style={{
                        display: "grid",
                        gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
                        gap: "0.85rem",
                        fontSize: "0.85rem",
                      }}
                    >
                      <div style={{ backgroundColor: "var(--bg-color)", padding: "0.7rem", borderRadius: "6px", color: "var(--text-muted)" }}>
                        <div style={{ fontSize: "0.7rem", fontWeight: 700, marginBottom: "0.25rem", textTransform: "uppercase" }}>
                          Original
                        </div>
                        {log.original_text}
                      </div>
                      <div style={{ backgroundColor: "var(--bg-color)", padding: "0.7rem", borderRadius: "6px", color: "var(--text-main)" }}>
                        <div style={{ fontSize: "0.7rem", fontWeight: 700, marginBottom: "0.25rem", textTransform: "uppercase", color: "var(--success-color)" }}>
                          Revised
                        </div>
                        {log.revised_text}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
