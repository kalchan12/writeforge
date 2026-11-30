"use client";

import React, { useMemo, useState } from "react";
import { SentenceAIScore } from "../types/api";

interface AIHighlightedTextProps {
  sentences: SentenceAIScore[];
  matchedWords: string[];
  matchedPhrases: string[];
}

function escapeRegExp(str: string): string {
  return str.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

export default function AIHighlightedText({
  sentences,
  matchedWords,
  matchedPhrases,
}: AIHighlightedTextProps) {
  const [selectedIdx, setSelectedIdx] = useState<number | null>(null);

  const highlightPattern = useMemo(() => {
    const terms = [...matchedPhrases, ...matchedWords]
      .map((t) => t.trim())
      .filter(Boolean)
      .sort((a, b) => b.length - a.length);
    if (terms.length === 0) return null;
    return new RegExp(`(${terms.map(escapeRegExp).join("|")})`, "gi");
  }, [matchedWords, matchedPhrases]);

  if (!sentences || sentences.length === 0) {
    return null;
  }

  const renderTokens = (text: string) => {
    if (!highlightPattern) return text;
    const parts = text.split(highlightPattern);
    return parts.map((part, idx) => {
      const isMatch = idx % 2 === 1;
      if (!isMatch) return <React.Fragment key={idx}>{part}</React.Fragment>;
      return (
        <mark
          key={idx}
          style={{
            backgroundColor: "rgba(239, 68, 68, 0.28)",
            color: "#fecaca",
            borderBottom: "1px solid #ef4444",
            borderRadius: "3px",
            padding: "0 3px",
            fontWeight: 600,
          }}
        >
          {part}
        </mark>
      );
    });
  };

  const selectedSentence =
    selectedIdx !== null
      ? sentences.find((s) => s.sentence_index === selectedIdx) || null
      : null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "0.5rem",
          fontSize: "0.75rem",
          color: "var(--text-muted)",
        }}
      >
        <span>Click any sentence to inspect triggered AI signals</span>
        <div style={{ display: "flex", gap: "0.75rem" }}>
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem" }}>
            <span style={{ width: 9, height: 9, borderRadius: 2, backgroundColor: "rgba(239,68,68,0.45)" }} />
            High Risk
          </span>
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem" }}>
            <span style={{ width: 9, height: 9, borderRadius: 2, backgroundColor: "rgba(234,179,8,0.35)" }} />
            Mixed
          </span>
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem" }}>
            <span style={{ width: 9, height: 9, borderRadius: 2, backgroundColor: "rgba(52,211,153,0.2)" }} />
            Natural
          </span>
        </div>
      </div>

      <div
        style={{
          backgroundColor: "var(--bg-color)",
          border: "1px solid var(--border-color)",
          borderRadius: "6px",
          padding: "0.9rem 1rem",
          lineHeight: "1.8",
          fontSize: "0.92rem",
        }}
      >
        {sentences.map((s) => {
          const isHigh = s.ai_score >= 0.55;
          const isMed = s.ai_score >= 0.35 && s.ai_score < 0.55;
          const isSelected = selectedIdx === s.sentence_index;

          const bg = isHigh
            ? "rgba(239, 68, 68, 0.14)"
            : isMed
            ? "rgba(234, 179, 8, 0.12)"
            : "rgba(52, 211, 153, 0.06)";

          return (
            <span
              key={s.sentence_index}
              onClick={() => setSelectedIdx(isSelected ? null : s.sentence_index)}
              title={`Sentence ${s.sentence_index + 1}: ${Math.round(s.ai_score * 100)}% risk`}
              style={{
                backgroundColor: bg,
                borderRadius: "4px",
                padding: "2px 4px",
                marginRight: "5px",
                cursor: "pointer",
                outline: isSelected ? "1px solid var(--accent-color)" : "none",
              }}
            >
              {renderTokens(s.text)}
            </span>
          );
        })}
      </div>

      {selectedSentence && (
        <div
          style={{
            backgroundColor: "var(--bg-color)",
            border: "1px solid var(--border-color)",
            borderRadius: "6px",
            padding: "0.75rem 0.9rem",
            fontSize: "0.82rem",
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "0.35rem" }}>
            <strong>
              Sentence {selectedSentence.sentence_index + 1} ({selectedSentence.word_count} words)
            </strong>
            <span
              style={{
                fontWeight: 700,
                color:
                  selectedSentence.ai_score >= 0.55
                    ? "#f87171"
                    : selectedSentence.ai_score >= 0.35
                    ? "#fbbf24"
                    : "var(--success-color)",
              }}
            >
              {Math.round(selectedSentence.ai_score * 100)}% AI risk
            </span>
          </div>
          {selectedSentence.reasons.length > 0 ? (
            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
              {selectedSentence.reasons.map((r, i) => (
                <span
                  key={i}
                  style={{
                    fontSize: "0.74rem",
                    padding: "2px 8px",
                    borderRadius: "9999px",
                    backgroundColor: "var(--card-elevated)",
                    border: "1px solid var(--border-color)",
                    color: "var(--text-main)",
                  }}
                >
                  {r}
                </span>
              ))}
            </div>
          ) : (
            <span style={{ color: "var(--text-muted)" }}>No synthetic markers detected in this sentence.</span>
          )}
        </div>
      )}
    </div>
  );
}
