"""Composite AI detection analyzer using multi-signal heuristic scoring and lexical signatures."""

import math
import re

from rightforge.analysis.base import BaseAnalyzer
from rightforge.analysis.linguistic import LinguisticAnalyzer
from rightforge.analysis.perplexity import PerplexityAnalyzer
from rightforge.analysis.semantics import SemanticCoherenceAnalyzer
from rightforge.analysis.stylometry import StylometryAnalyzer
from rightforge.models.ai_detection import AIDetectionReport, AISignal, SentenceAIScore
from rightforge.models.document import Document, MetricResult
from rightforge.text.ai_markers import (
    AI_SIGNATURE_PHRASES,
    AI_SIGNATURE_WORDS,
    AI_TRANSITION_STARTERS,
    detect_ai_lexical_markers,
)
from rightforge.text.segmentation import split_sentences, tokenize_words

_CONTRACTION_PATTERN = re.compile(
    r"\b[a-zA-Z]+(?:'|’)(?:t|re|ve|ll|d|m|s)\b",
    re.IGNORECASE,
)


def _sigmoid_score(value: float, midpoint: float, steepness: float) -> float:
    """Map a value to 0-1 via sigmoid. Higher value -> higher output."""
    x = steepness * (value - midpoint)
    x = max(-20.0, min(20.0, x))
    return 1.0 / (1.0 + math.exp(-x))


def _inverse_sigmoid_score(value: float, midpoint: float, steepness: float) -> float:
    """Map a value to 0-1 via inverted sigmoid. Higher value -> lower output (more human)."""
    return 1.0 - _sigmoid_score(value, midpoint, steepness)


def _damp_for_reliability(score: float, reliability: float, baseline: float = 0.35) -> float:
    """Blend a sub-score toward a conservative baseline when sample size is too small."""
    rel = max(0.0, min(1.0, reliability))
    return baseline * (1.0 - rel) + score * rel


class AIDetector(BaseAnalyzer):
    """Computes a composite AI probability score from lexical fingerprints, cadence,

    perplexity burstiness, conversational naturalness, length-normalized vocabulary
    uniformity, and structural coherence signals.
    """

    def __init__(self) -> None:
        self._perplexity_analyzer = PerplexityAnalyzer()
        self._linguistic_analyzer = LinguisticAnalyzer()
        self._stylometry_analyzer = StylometryAnalyzer()
        self._coherence_analyzer = SemanticCoherenceAnalyzer()

    def analyze(self, target: Document | str) -> list[MetricResult]:
        """Satisfy BaseAnalyzer interface by emitting composite and signal MetricResults."""
        report = self.detect(target)
        metrics = [
            MetricResult(
                name="ai_score",
                value=report.ai_score,
                description="Composite AI probability score (0.0 = human, 1.0 = AI)",
            ),
            MetricResult(
                name="ai_score_percent",
                value=report.ai_score_percent,
                description="Composite AI probability as integer percentage (0-100)",
            ),
        ]
        for sig in report.signals:
            slug = re.sub(r"[^a-z0-9]+", "_", sig.name.lower()).strip("_")
            metrics.append(
                MetricResult(
                    name=f"ai_signal_{slug}",
                    value=sig.sub_score,
                    description=sig.description,
                )
            )
        return metrics

    def detect(self, target: Document | str) -> AIDetectionReport:
        """Run all analyzers and compute composite AI detection score."""
        text = self._extract_text(target)

        if not text.strip():
            return AIDetectionReport(
                ai_score=0.0,
                ai_score_percent=0,
                verdict="No Content",
                confidence="low",
                signals=[],
                summary="No text provided for analysis.",
            )

        sentences = split_sentences(text)
        words = tokenize_words(text, lowercase=True)
        total_words = len(words)
        sentence_count = len(sentences)

        # Collect raw signals from component analyzers
        ppl_report = self._perplexity_analyzer.analyze_perplexity(target)
        ling_result = self._linguistic_analyzer.analyze(target)
        stylo_result = self._stylometry_analyzer.analyze(target)
        coherence_report = self._coherence_analyzer.analyze_coherence(target)

        ling_metrics = {m.name: m.value for m in ling_result}
        stylo_metrics = {m.name: m.value for m in stylo_result}

        burstiness = ppl_report.burstiness
        sent_len_std = float(ling_metrics.get("sentence_length_std_dev", 0.0))
        ttr = float(ling_metrics.get("type_token_ratio", 0.5))
        func_word_ratio = float(stylo_metrics.get("function_word_ratio", 0.4))
        flesch_grade = float(stylo_metrics.get("flesch_kincaid_grade", 10.0))
        mean_sent_coherence = coherence_report.mean_sentence_coherence

        # Sample-size reliability factors prevent short or single-sentence human inputs
        # from being falsely penalized for having zero variance across sentences.
        cadence_reliability = min(1.0, max(0.0, (sentence_count - 1) / 3.0))
        length_reliability = min(1.0, total_words / 45.0)

        # ── Signal 1: AI Vocabulary Fingerprint (25%) ──
        marker_info = detect_ai_lexical_markers(text)
        matched_ai_words = marker_info["matched_hallmarks"]
        unique_hallmarks = marker_info["unique_hallmarks"]
        matched_phrases = marker_info["matched_phrases"]
        matched_starters = marker_info["matched_starters"]
        weighted_phrases = marker_info["weighted_phrase_score"]

        ai_word_density = (len(matched_ai_words) / total_words) if total_words > 0 else 0.0
        phrase_density = weighted_phrases / max(sentence_count, 1)
        starter_ratio = len(matched_starters) / max(sentence_count, 1)

        vocab_signature_val = ai_word_density * 100.0 + phrase_density * 3.0 + starter_ratio * 2.0
        vocab_signature_score = _sigmoid_score(vocab_signature_val, 1.15, 2.4)

        # ── Signal 2: Sentence Length Cadence & Delta Variation (18%) ──
        sent_word_counts = [len(tokenize_words(s)) for s in sentences]
        if len(sent_word_counts) > 1:
            deltas = [
                abs(sent_word_counts[i] - sent_word_counts[i - 1])
                for i in range(1, len(sent_word_counts))
            ]
            mean_delta = sum(deltas) / len(deltas)
        else:
            mean_delta = 0.0
        effective_cadence = 0.65 * sent_len_std + 0.35 * mean_delta
        raw_sent_std_score = _inverse_sigmoid_score(effective_cadence, 4.8, 0.75)
        sent_std_score = _damp_for_reliability(raw_sent_std_score, cadence_reliability, baseline=0.30)

        # ── Signal 3: Perplexity Variation / Burstiness (15%) ──
        raw_burstiness_score = _inverse_sigmoid_score(burstiness, 0.16, 12.0)
        burstiness_score = _damp_for_reliability(raw_burstiness_score, cadence_reliability, baseline=0.30)

        # ── Signal 4: Predictability Range Ratio (12%) ──
        if ppl_report.min_sentence_perplexity > 0 and sentence_count > 1:
            ppl_ratio = ppl_report.max_sentence_perplexity / ppl_report.min_sentence_perplexity
        else:
            ppl_ratio = 1.0
        raw_ppl_ratio_score = _inverse_sigmoid_score(ppl_ratio, 1.45, 4.0)
        ppl_ratio_score = _damp_for_reliability(raw_ppl_ratio_score, cadence_reliability, baseline=0.30)

        # ── Signal 5: Function Word & Conversational Naturalness (12%) ──
        contraction_count = len(_CONTRACTION_PATTERN.findall(text))
        contraction_rate = (contraction_count / max(sentence_count, 1))
        expressive_punct = len(re.findall(r"[?!;—–()]", text))
        expressive_rate = expressive_punct / max(sentence_count, 1)

        func_ai_sub = _inverse_sigmoid_score(func_word_ratio, 0.36, 10.0)
        # Contractions & expressive punctuation lower AI likelihood
        conversational_human_bonus = min(0.35, contraction_rate * 0.25 + expressive_rate * 0.12)
        func_score = max(0.0, min(1.0, func_ai_sub - conversational_human_bonus))

        # ── Signal 6: Length-Normalized Lexical Repetition Avoidance (10%) ──
        # Raw TTR is naturally ~0.90-1.0 for short human snippets (<50 words).
        # Compare observed TTR against expected natural curve (~0.92 * N^-0.08).
        expected_human_ttr = min(0.95, 0.96 * (max(total_words, 10) ** -0.07))
        ttr_excess = ttr - expected_human_ttr
        raw_ttr_score = _sigmoid_score(ttr_excess, 0.05, 16.0)
        ttr_score = _damp_for_reliability(raw_ttr_score, length_reliability, baseline=0.30)

        # ── Signal 7: Structural & Coherence Clustering (8%) ──
        grade_distance = abs(flesch_grade - 11.5)
        readability_ai = _inverse_sigmoid_score(grade_distance, 3.5, 0.7)
        # Very uniform sentence-to-sentence overlap (~0.10-0.25) with grade 10-13 readability
        coherence_ai = _sigmoid_score(mean_sent_coherence, 0.14, 12.0) if sentence_count > 2 else 0.35
        structural_score = _damp_for_reliability(
            0.65 * readability_ai + 0.35 * coherence_ai,
            min(1.0, (length_reliability + cadence_reliability) / 2.0),
            baseline=0.30,
        )

        signals = [
            AISignal(
                name="AI Vocabulary Fingerprint",
                raw_value=round(vocab_signature_val, 2),
                sub_score=round(vocab_signature_score, 3),
                weight=0.25,
                description=(
                    f"Frequency of known LLM hallmarks & transitions "
                    f"({len(matched_ai_words)} words, {marker_info['matched_phrase_occurrences']} phrases, "
                    f"{len(matched_starters)} starters detected)."
                ),
            ),
            AISignal(
                name="Sentence Length Cadence",
                raw_value=round(effective_cadence, 2),
                sub_score=round(sent_std_score, 3),
                weight=0.18,
                description="Combined sentence length std-dev and neighbor delta. Low variation indicates synthetic uniformity.",
            ),
            AISignal(
                name="Perplexity Variation (Burstiness)",
                raw_value=round(burstiness, 4),
                sub_score=round(burstiness_score, 3),
                weight=0.15,
                description="Fluctuation in sentence predictability. Uniform cadence indicates automated generation.",
            ),
            AISignal(
                name="Predictability Range",
                raw_value=round(ppl_ratio, 2),
                sub_score=round(ppl_ratio_score, 3),
                weight=0.12,
                description="Ratio of maximum to minimum sentence perplexity across clauses.",
            ),
            AISignal(
                name="Conversational & Function Word Naturalness",
                raw_value=round(func_word_ratio, 4),
                sub_score=round(func_score, 3),
                weight=0.12,
                description="Balance of natural function words, contractions, and expressive punctuation.",
            ),
            AISignal(
                name="Lexical Repetition Avoidance",
                raw_value=round(ttr, 4),
                sub_score=round(ttr_score, 3),
                weight=0.10,
                description="Length-adjusted type-token ratio reflecting artificial word-repetition avoidance.",
            ),
            AISignal(
                name="Academic & Coherence Clustering",
                raw_value=round(flesch_grade, 2),
                sub_score=round(structural_score, 3),
                weight=0.08,
                description="Proximity to the formulaic grade 10-12 expository cluster and uniform sentence overlap.",
            ),
        ]

        composite = sum(s.sub_score * s.weight for s in signals)

        # Non-linear calibration when multiple strong independent AI signals converge
        if vocab_signature_score > 0.78 and sent_std_score > 0.58:
            composite = min(1.0, composite * 1.25)
        elif sent_std_score > 0.85 and func_score > 0.72 and ttr_score > 0.85 and sentence_count >= 3:
            composite = min(1.0, composite * 1.32)
        elif sent_std_score > 0.82 and (func_score > 0.65 or ttr_score > 0.72) and sentence_count >= 3:
            composite = min(1.0, composite * 1.2)

        composite = max(0.0, min(1.0, composite))
        ai_percent = round(composite * 100)

        if composite <= 0.35:
            verdict = "Likely Human"
        elif composite <= 0.60:
            verdict = "Mixed / Uncertain"
        else:
            verdict = "Likely AI"

        if sentence_count < 3 or total_words < 30:
            confidence = "low"
        elif sentence_count < 6 or total_words < 70:
            confidence = "medium"
        else:
            high_signals = sum(1 for s in signals if s.sub_score > 0.65)
            low_signals = sum(1 for s in signals if s.sub_score < 0.35)
            confidence = "high" if (high_signals >= 4 or low_signals >= 4) else "medium"

        top_signals = sorted(signals, key=lambda s: s.sub_score * s.weight, reverse=True)[:3]
        top_names = ", ".join(s.name.lower() for s in top_signals)

        if composite > 0.60:
            summary = (
                f"This text shows strong AI-generated characteristics ({ai_percent}% AI probability). "
                f"Key indicators: {top_names}. The writing exhibits patterns typical of "
                f"machine-generated content, including formulaic sentence cadences and known statistical signatures."
            )
        elif composite > 0.35:
            summary = (
                f"This text shows mixed signals ({ai_percent}% AI probability). "
                f"Some characteristics suggest AI involvement while others appear natural. "
                f"Top contributing signals: {top_names}."
            )
        else:
            summary = (
                f"This text appears to be human-written ({ai_percent}% AI probability). "
                f"The writing shows authentic structural variation, natural rhythm, and vocabulary "
                f"consistent with human authorship."
            )

        sentence_scores = self._score_sentences(
            sentences=sentences,
            sent_word_counts=sent_word_counts,
            ppl_items=ppl_report.sentence_perplexities,
        )

        return AIDetectionReport(
            ai_score=round(composite, 4),
            ai_score_percent=ai_percent,
            verdict=verdict,
            confidence=confidence,
            signals=signals,
            summary=summary,
            matched_words=unique_hallmarks,
            matched_phrases=matched_phrases,
            matched_starters=list(dict.fromkeys(matched_starters)),
            sentence_scores=sentence_scores,
        )

    @staticmethod
    def _score_sentences(
        sentences: list[str],
        sent_word_counts: list[int],
        ppl_items: list,
    ) -> list[SentenceAIScore]:
        """Compute per-sentence diagnostic AI likelihood and reasons for UI highlighting."""
        if not sentences:
            return []

        mean_len = sum(sent_word_counts) / max(len(sent_word_counts), 1)
        ppl_by_idx = {item.sentence_index: item.perplexity for item in ppl_items}
        results: list[SentenceAIScore] = []

        for idx, sentence in enumerate(sentences):
            s_words = tokenize_words(sentence, lowercase=True)
            wc = len(s_words)
            reasons: list[str] = []
            risk = 0.15

            hallmarks = [w for w in s_words if w in AI_SIGNATURE_WORDS]
            if hallmarks:
                risk += min(0.45, 0.22 * len(hallmarks))
                reasons.append(f"AI hallmarks: {', '.join(dict.fromkeys(hallmarks))}")

            for pattern, phrase_name, weight in AI_SIGNATURE_PHRASES:
                if pattern.search(sentence):
                    risk += min(0.35, 0.25 * weight)
                    reasons.append(f"Formulaic phrase: '{phrase_name}'")

            for starter_pattern, starter_label in AI_TRANSITION_STARTERS:
                if starter_pattern.match(sentence):
                    risk += 0.20
                    reasons.append(f"Transition starter: '{starter_label}'")
                    break

            if len(sentences) >= 3 and 10 <= wc <= 26 and abs(wc - mean_len) <= 2.5:
                risk += 0.12
                reasons.append("Uniform sentence length")

            if wc >= 10 and not _CONTRACTION_PATTERN.search(sentence):
                risk += 0.05

            ppl = ppl_by_idx.get(idx)
            if ppl is not None and ppl < 35.0 and wc >= 8:
                risk += 0.08
                reasons.append("High predictability phrasing")

            if _CONTRACTION_PATTERN.search(sentence) or "?" in sentence or "!" in sentence:
                risk -= 0.10

            clamped = round(max(0.0, min(1.0, risk)), 3)
            results.append(
                SentenceAIScore(
                    sentence_index=idx,
                    text=sentence,
                    word_count=wc,
                    ai_score=clamped,
                    reasons=reasons,
                )
            )

        return results
