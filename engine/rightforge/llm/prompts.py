"""Prompt generation and template formatting for style-conditioned revision."""

from typing import Any

from rightforge.models.revision import RevisionPlan

TONE_GUIDANCE: dict[str, str] = {
    "balanced": (
        "Adopt a natural, clear, idiomatic voice. Use everyday contractions (don't, it's, we're) "
        "where natural and keep a grounded human rhythm."
    ),
    "casual": (
        "Adopt a relaxed, direct, conversational voice. Use frequent natural contractions, "
        "shorter punchy remarks, and informal phrasing without losing any facts."
    ),
    "editorial": (
        "Adopt a crisp, thoughtful editorial voice—authentic and concrete like a seasoned human "
        "journalist or essayist, avoiding both stiff corporate jargon and slang."
    ),
}


class RevisionPromptBuilder:
    """Constructs disciplined prompts transforming RevisionPlan diagnostics into strict LLM instructions."""

    def build_system_prompt(
        self,
        target_author: str | None = None,
        tone: str = "balanced",
    ) -> str:
        """Create system prompt establishing deterministic behavioral constraints."""
        author_instruction = (
            f" Align the stylistic voice and syntactic cadence with author '{target_author}'."
            if target_author
            else ""
        )
        tone_note = TONE_GUIDANCE.get(tone, TONE_GUIDANCE["balanced"])
        return (
            "You are WriteForge's State-of-the-Art Humanizing and Stylistic Rewriting Engine."
            f"{author_instruction}\n"
            "Your objective is to thoroughly humanize text so that it reads like authentic human writing "
            "and avoids structural, lexical, and statistical AI markers.\n"
            f"VOICE & TONE: {tone_note}\n\n"
            "MANDATORY OPERATING RULES:\n"
            "1. RADICAL CADENCE BURSTINESS: Strictly alternate between short (3-8 words), medium, and longer descriptive sentences. "
            "Never write three consecutive sentences of similar length.\n"
            "2. TOTAL BAN ON AI FINGERPRINTS: NEVER use these words or patterns: 'delve', 'tapestry', 'testament', 'multifaceted', "
            "'beacon', 'pivotal', 'paramount', 'leverage', 'utilize', 'foster', 'underscore', 'intricate', 'seamlessly', 'transformative', "
            "'ever-evolving', 'synergy', 'streamline', 'orchestrate', 'spearhead', 'furthermore', 'moreover', 'consequently', "
            "'additionally', 'in conclusion', 'in today\\'s fast-paced world', 'plays a pivotal role'.\n"
            "3. NATURAL CONVERSATIONAL FLOW: Use genuine human phrasing, natural contractions, conjunctions ('and', 'but', 'so', 'yet'), "
            "and concrete active verbs rather than stiff nominalizations.\n"
            "4. RETAIN 100% OF MEANING: Rewrite every single concept, claim, and sentence from the original draft. Do not summarize or drop details.\n"
            "5. OUTPUT PURITY: Output ONLY the revised text. Never output quotation marks around the text, explanations, or notes."
        )

    def build_user_prompt(
        self,
        text: str,
        plan: RevisionPlan,
        detected_markers: dict[str, Any] | None = None,
    ) -> str:
        """Construct user prompt combining source text, detected AI markers, global goals, and sentence targets."""
        sections: list[str] = []

        if detected_markers and detected_markers.get("total_matches", 0) > 0:
            marker_lines = ["### DETECTED AI MARKERS TO ELIMINATE:"]
            if detected_markers.get("unique_hallmarks"):
                marker_lines.append(
                    "- Overused AI words found: " + ", ".join(detected_markers["unique_hallmarks"])
                )
            if detected_markers.get("matched_phrases"):
                marker_lines.append(
                    "- Formulaic AI phrases found: " + ", ".join(detected_markers["matched_phrases"])
                )
            if detected_markers.get("matched_starters"):
                marker_lines.append(
                    "- Rigid transition starters found: " + ", ".join(detected_markers["matched_starters"])
                )
            sections.append("\n".join(marker_lines))

        # 1. Global Goals Section
        if plan.goals:
            goals_text = ["### GLOBAL STYLISTIC DIRECTIVES:"]
            for g in plan.goals:
                goals_text.append(
                    f"- Metric: {g.metric_name} | Goal: {g.direction.upper()} to ~{g.target_value} "
                    f"(Current: {g.current_value}) | Priority: {g.severity.upper()}\n"
                    f"  Guidance: {g.description}"
                )
            sections.append("\n".join(goals_text))

        # 2. Granular Sentence Targets Section
        if plan.sentence_targets:
            targets_text = ["### SENTENCE-LEVEL INTERVENTIONS:"]
            for t in plan.sentence_targets:
                targets_text.append(
                    f"- Sentence {t.sentence_index + 1} [{t.issue_type.replace('_', ' ').title()}]:\n"
                    f"  Original: \"{t.original_text}\"\n"
                    f"  Prescription: {t.suggestion}"
                )
            sections.append("\n".join(targets_text))

        # 3. Source Text
        sections.append(
            "### SOURCE TEXT TO REVISE:\n"
            "```text\n"
            f"{text.strip()}\n"
            "```\n\n"
            "Return ONLY the complete revised text below:"
        )

        return "\n\n".join(sections)
