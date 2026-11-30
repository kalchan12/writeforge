import React from "react";

interface AIScoreGaugeProps {
  score: number; // 0-100
  verdict: string;
  confidence: string;
}

export default function AIScoreGauge({ score, verdict, confidence }: AIScoreGaugeProps) {
  const clampedScore = Math.max(0, Math.min(100, score));
  const radius = 80;
  const strokeWidth = 16;
  const normalizedRadius = radius - strokeWidth / 2;
  const circumference = normalizedRadius * 2 * Math.PI;
  const halfCircumference = circumference / 2;
  const strokeDashoffset = halfCircumference - (clampedScore / 100) * halfCircumference;

  let color = "var(--success-color)";
  if (clampedScore > 35 && clampedScore <= 60) {
    color = "#eab308";
  } else if (clampedScore > 60) {
    color = "#ef4444";
  }

  const confLabel = confidence
    ? `${confidence.charAt(0).toUpperCase()}${confidence.slice(1)} Confidence`
    : "Unknown Confidence";

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", margin: "1rem 0" }}>
      <div style={{ position: "relative", width: "200px", height: "110px" }}>
        <svg height="110" width="200" style={{ transform: "rotate(-180deg)" }}>
          <circle
            stroke="var(--border-color)"
            fill="transparent"
            strokeWidth={strokeWidth}
            strokeDasharray={`${halfCircumference} ${circumference}`}
            style={{ strokeLinecap: "round" }}
            r={normalizedRadius}
            cx="100"
            cy="100"
          />
          <circle
            stroke={color}
            fill="transparent"
            strokeWidth={strokeWidth}
            strokeDasharray={`${halfCircumference} ${circumference}`}
            style={{
              strokeDashoffset,
              strokeLinecap: "round",
              transition: "stroke-dashoffset 0.6s ease-out, stroke 0.4s ease-out",
            }}
            r={normalizedRadius}
            cx="100"
            cy="100"
          />
        </svg>
        <div
          style={{
            position: "absolute",
            bottom: "10px",
            left: "0",
            right: "0",
            textAlign: "center",
            display: "flex",
            flexDirection: "column",
          }}
        >
          <span style={{ fontSize: "2.4rem", fontWeight: 700, color: "var(--text-main)", lineHeight: "1" }}>
            {clampedScore}%
          </span>
        </div>
      </div>

      <div style={{ textAlign: "center", marginTop: "0.45rem" }}>
        <h3 style={{ fontSize: "1.2rem", fontWeight: 600, color: "var(--text-main)", margin: "0 0 0.35rem 0" }}>
          {verdict}
        </h3>
        <span
          style={{
            fontSize: "0.78rem",
            color: "var(--text-muted)",
            backgroundColor: "var(--bg-color)",
            padding: "3px 10px",
            borderRadius: "9999px",
            border: "1px solid var(--border-color)",
          }}
        >
          {confLabel}
        </span>
      </div>
    </div>
  );
}
