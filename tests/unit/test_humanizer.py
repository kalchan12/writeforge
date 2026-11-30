"""Unit tests for the rule-governed TextHumanizer pipeline."""

from rightforge.analysis.ai_detector import AIDetector
from rightforge.revision.humanizer import TextHumanizer
from rightforge.text.ai_markers import detect_ai_lexical_markers


def test_humanizer_empty_and_whitespace() -> None:
    humanizer = TextHumanizer()
    assert humanizer.humanize("") == ""
    assert humanizer.humanize("   \n  ") == "   \n  "


def test_humanizer_eliminates_ai_markers_and_reduces_score() -> None:
    detector = AIDetector()
    humanizer = TextHumanizer(tone="balanced")

    ai_text = (
        "In the ever-evolving landscape of technology, it is paramount that we delve deep into the rich tapestry "
        "of innovation. Furthermore, artificial intelligence serves as a testament to modern human ingenuity. "
        "Moreover, these models play a pivotal role in shaping how organizations foster collaborative synergy. "
        "Additionally, leaders must leverage dynamic frameworks to seamlessly transform contemporary workflows. "
        "In conclusion, the multifaceted potential of this domain underscores our commitment to sustainable progress."
    )
    before = detector.detect(ai_text)
    revised = humanizer.humanize(ai_text)
    after = detector.detect(revised)
    leftover = detect_ai_lexical_markers(revised)

    assert leftover["total_matches"] == 0
    assert after.ai_score_percent < before.ai_score_percent
    assert after.ai_score_percent <= 40


def test_humanizer_preserves_mid_sentence_case_and_lists() -> None:
    humanizer = TextHumanizer()
    text = (
        "The system is not only fast, but also reliable, and it is crucial to remember "
        "that we bought apples, oranges, and bananas for the entire engineering department today."
    )
    revised = humanizer.humanize(text)

    assert "apples, oranges, and bananas" in revised
    assert "both fast and reliable" in revised
    # Mid-sentence replacement must stay lowercase
    assert "We need to" not in revised
    assert "we need to remember" in revised


def test_humanizer_tones_and_contractions() -> None:
    text = "It is clear that we cannot ignore these results because they are important."
    casual = TextHumanizer(tone="casual").humanize(text)
    assert "It's" in casual
    assert "can't" in casual
    assert "they're" in casual


def test_humanizer_sanitize_ai_markers_preserves_structure() -> None:
    humanizer = TextHumanizer()
    text = "First paragraph is clean.\n\nSecond paragraph leverages multifaceted synergy seamlessly."
    sanitized = humanizer.sanitize_ai_markers(text)
    assert "\n\n" in sanitized
    assert detect_ai_lexical_markers(sanitized)["total_matches"] == 0
