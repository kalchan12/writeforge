"""Catalog of distinct lexical, transition, and phrase markers characteristic of ChatGPT and other LLMs."""

import re
from rightforge.text.segmentation import split_sentences, tokenize_words

# High-frequency words disproportionately over-represented in LLM outputs relative to human writing
AI_SIGNATURE_WORDS: frozenset[str] = frozenset({
    "delve", "delves", "delving",
    "tapestry", "testament",
    "unwavering", "beacon",
    "multifaceted", "intertwined", "intertwine",
    "pivotal", "paramount",
    "foster", "fosters", "fostering",
    "leverage", "leverages", "leveraging",
    "utilize", "utilizes", "utilizing",
    "underscore", "underscores", "underscoring",
    "showcase", "showcases", "showcasing",
    "exemplify", "exemplifies", "exemplifying",
    "meticulous", "meticulously",
    "intricate", "intricacies",
    "transformative", "burgeoning",
    "seamless", "seamlessly",
    "holistic", "vibrant",
    "plethora", "myriad",
    "embark", "embarks", "embarking",
    "realm", "realms",
    "landscape", "landscapes",
    "synergy", "synergies",
    "nuanced", "nuance", "nuances",
    "poised", "crucible", "conduit",
    "bedrock", "cornerstone", "linchpin", "epitome",
    "imperative", "profound", "profoundly",
    "indispensable", "inextricably",
    "resonate", "resonates", "resonating",
    "harness", "harnesses", "harnessing",
    "catalyst", "catalysts",
    "streamline", "streamlines", "streamlining",
    "orchestrate", "orchestrates", "orchestrating",
    "spearhead", "spearheads", "spearheading",
    "commendable", "groundbreaking", "unparalleled",
    "revolutionize", "revolutionizes", "revolutionizing",
    "ever-evolving",
})

# Multi-word transition and cliché phrases strongly favored by ChatGPT / Claude / Gemini
AI_SIGNATURE_PHRASES: list[tuple[re.Pattern, str, float]] = [
    (re.compile(r"\bdelve(?:s|ing)?\s+(?:deep\s+)?into\b", re.IGNORECASE), "delve into", 1.0),
    (re.compile(r"\brich tapestry\b", re.IGNORECASE), "rich tapestry", 1.0),
    (re.compile(r"\btapestry of\b", re.IGNORECASE), "tapestry of", 0.9),
    (re.compile(r"\b(?:serves|stands)\s+as\s+a\s+testament\b", re.IGNORECASE), "serves as a testament", 1.0),
    (re.compile(r"\ba testament to\b", re.IGNORECASE), "a testament to", 0.9),
    (re.compile(r"\bplays?\s+a\s+pivotal\s+role\b", re.IGNORECASE), "plays a pivotal role", 0.9),
    (re.compile(r"\bplays?\s+a\s+crucial\s+role\b", re.IGNORECASE), "plays a crucial role", 0.8),
    (re.compile(r"\bit is important to note that\b", re.IGNORECASE), "it is important to note that", 0.85),
    (re.compile(r"\bit is worth noting that\b", re.IGNORECASE), "it is worth noting that", 0.85),
    (re.compile(r"\bit is crucial to\b", re.IGNORECASE), "it is crucial to", 0.7),
    (re.compile(r"\bit is essential to\b", re.IGNORECASE), "it is essential to", 0.7),
    (re.compile(r"\bcannot be overstated\b", re.IGNORECASE), "cannot be overstated", 0.85),
    (re.compile(r"\bin the ever-evolving landscape\b", re.IGNORECASE), "in the ever-evolving landscape", 1.0),
    (re.compile(r"\bin today'?s fast-paced world\b", re.IGNORECASE), "in today's fast-paced world", 0.95),
    (re.compile(r"\bin an era of\b", re.IGNORECASE), "in an era of", 0.7),
    (re.compile(r"\bat the intersection of\b", re.IGNORECASE), "at the intersection of", 0.75),
    (re.compile(r"\bat the forefront of\b", re.IGNORECASE), "at the forefront of", 0.7),
    (re.compile(r"\bnavigating the complexities\b", re.IGNORECASE), "navigating the complexities", 0.9),
    (re.compile(r"\ba beacon of\b", re.IGNORECASE), "a beacon of", 0.85),
    (re.compile(r"\bparadigm shift\b", re.IGNORECASE), "paradigm shift", 0.65),
    (re.compile(r"\bpave the way for\b", re.IGNORECASE), "pave the way for", 0.65),
    (re.compile(r"\bshed light on\b", re.IGNORECASE), "shed light on", 0.55),
    (re.compile(r"\bbridge the gap\b", re.IGNORECASE), "bridge the gap", 0.65),
    (re.compile(r"\bunlock the potential\b", re.IGNORECASE), "unlock the potential", 0.8),
    (re.compile(r"\bnot only\b[^.!?]*?\bbut also\b", re.IGNORECASE), "not only... but also", 0.45),
]

# Rigid sentence-starter transitions typical of LLM discourse markers
AI_TRANSITION_STARTERS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"^\s*Furthermore,?\s+", re.IGNORECASE), "Furthermore"),
    (re.compile(r"^\s*Moreover,?\s+", re.IGNORECASE), "Moreover"),
    (re.compile(r"^\s*Additionally,?\s+", re.IGNORECASE), "Additionally"),
    (re.compile(r"^\s*Consequently,?\s+", re.IGNORECASE), "Consequently"),
    (re.compile(r"^\s*Subsequently,?\s+", re.IGNORECASE), "Subsequently"),
    (re.compile(r"^\s*Nevertheless,?\s+", re.IGNORECASE), "Nevertheless"),
    (re.compile(r"^\s*In conclusion,?\s+", re.IGNORECASE), "In conclusion"),
    (re.compile(r"^\s*To summarize,?\s+", re.IGNORECASE), "To summarize"),
    (re.compile(r"^\s*In summary,?\s+", re.IGNORECASE), "In summary"),
    (re.compile(r"^\s*Ultimately,?\s+", re.IGNORECASE), "Ultimately"),
    (re.compile(r"^\s*Importantly,?\s+", re.IGNORECASE), "Importantly"),
    (re.compile(r"^\s*Significantly,?\s+", re.IGNORECASE), "Significantly"),
    (re.compile(r"^\s*Notably,?\s+", re.IGNORECASE), "Notably"),
    (re.compile(r"^\s*With that in mind,?\s+", re.IGNORECASE), "With that in mind"),
    (re.compile(r"^\s*That being said,?\s+", re.IGNORECASE), "That being said"),
]


def detect_ai_lexical_markers(text: str) -> dict:
    """Analyze text for presence and density of AI signature words, phrases, and transition starters."""
    if not text or not text.strip():
        return {
            "total_matches": 0,
            "weighted_phrase_score": 0.0,
            "density_per_100_words": 0.0,
            "matched_hallmarks": [],
            "unique_hallmarks": [],
            "matched_phrases": [],
            "matched_phrase_occurrences": 0,
            "matched_starters": [],
        }

    words = tokenize_words(text, lowercase=True)
    # Also check hyphenated tokens like "ever-evolving"
    hyphen_tokens = [t.lower() for t in re.findall(r"\b[A-Za-z]+(?:-[A-Za-z]+)+\b", text)]
    total_words = len(words)

    matched_words = [w for w in words if w in AI_SIGNATURE_WORDS]
    matched_words.extend(t for t in hyphen_tokens if t in AI_SIGNATURE_WORDS)

    matched_phrases: list[str] = []
    matched_phrase_occurrences = 0
    weighted_phrase_score = 0.0
    for pattern, phrase_name, weight in AI_SIGNATURE_PHRASES:
        found = pattern.findall(text)
        if found:
            matched_phrases.append(phrase_name)
            matched_phrase_occurrences += len(found)
            weighted_phrase_score += len(found) * weight

    sentences = split_sentences(text)
    matched_starters: list[str] = []
    for s in sentences:
        for starter_pattern, starter_label in AI_TRANSITION_STARTERS:
            if starter_pattern.match(s):
                matched_starters.append(starter_label)
                break

    total_matches = len(matched_words) + matched_phrase_occurrences + len(matched_starters)
    density = (total_matches / max(total_words, 1)) * 100.0

    # Deduplicate preserving discovery order
    unique_hallmarks = list(dict.fromkeys(matched_words))

    return {
        "total_matches": total_matches,
        "weighted_phrase_score": round(weighted_phrase_score, 3),
        "density_per_100_words": round(density, 2),
        "matched_hallmarks": matched_words,
        "unique_hallmarks": unique_hallmarks,
        "matched_phrases": matched_phrases,
        "matched_phrase_occurrences": matched_phrase_occurrences,
        "matched_starters": matched_starters,
    }
