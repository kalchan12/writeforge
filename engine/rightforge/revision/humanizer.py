"""Rule-governed humanization transformation pipeline.

Performs deterministic, whole-document humanization by breaking synthetic
uniformity, varying sentence lengths, replacing stereotypical AI vocabulary,
introducing natural contractions, and adding syntactic cadence without dropping content.
"""

import re

from rightforge.text.segmentation import split_paragraphs, split_sentences, tokenize_words

# Multi-word cliché phrases -> list of varied natural replacements (cycled by index)
AI_PHRASE_REPLACEMENTS: list[tuple[re.Pattern, tuple[str, ...]]] = [
    (re.compile(r"\bin the ever-evolving landscape of\b", re.IGNORECASE), ("in the changing world of", "as things shift in")),
    (re.compile(r"\bin the ever-evolving landscape\b", re.IGNORECASE), ("in this changing field", "as things keep shifting")),
    (re.compile(r"\bin today'?s fast-paced world,?\s*", re.IGNORECASE), ("these days, ", "right now, ")),
    (re.compile(r"\bin an era of\b", re.IGNORECASE), ("at a time of", "during a wave of")),
    (re.compile(r"\bit is important to note that\b", re.IGNORECASE), ("keep in mind that", "worth pointing out:")),
    (re.compile(r"\bit is worth noting that\b", re.IGNORECASE), ("one detail matters here:", "keep in mind that")),
    (re.compile(r"\bit is paramount that\b", re.IGNORECASE), ("it really matters that", "we need to make sure")),
    (re.compile(r"\bit is crucial to\b", re.IGNORECASE), ("we need to", "it helps to")),
    (re.compile(r"\bit is essential to\b", re.IGNORECASE), ("you have to", "we need to")),
    (re.compile(r"\bcannot be overstated\b", re.IGNORECASE), ("matters a great deal", "is hard to miss")),
    (re.compile(r"\bserves as a testament to\b", re.IGNORECASE), ("stands as proof of", "shows the strength of")),
    (re.compile(r"\bstands as a testament to\b", re.IGNORECASE), ("proves", "backs up")),
    (re.compile(r"\ba testament to\b", re.IGNORECASE), ("proof of", "clear evidence of")),
    (re.compile(r"\bdelve(?:s|ing)?\s+(?:deep\s+)?into\b", re.IGNORECASE), ("dig into", "look closely at", "explore")),
    (re.compile(r"\brich tapestry of\b", re.IGNORECASE), ("deep mix of", "wide blend of")),
    (re.compile(r"\brich tapestry\b", re.IGNORECASE), ("rich mix", "layered blend")),
    (re.compile(r"\btapestry of\b", re.IGNORECASE), ("blend of", "mix of")),
    (re.compile(r"\bplays a pivotal role\b", re.IGNORECASE), ("is central", "takes the lead")),
    (re.compile(r"\bplay a pivotal role\b", re.IGNORECASE), ("are central", "carry real weight")),
    (re.compile(r"\bplays a crucial role\b", re.IGNORECASE), ("matters deeply", "drives much of the work")),
    (re.compile(r"\bplay a crucial role\b", re.IGNORECASE), ("matter deeply", "shape the outcome")),
    (re.compile(r"\bnavigating the complexities of\b", re.IGNORECASE), ("handling the messy parts of", "working through")),
    (re.compile(r"\bnavigating the complexities\b", re.IGNORECASE), ("handling the tough details", "sorting out the tricky parts")),
    (re.compile(r"\ba beacon of\b", re.IGNORECASE), ("a clear sign of", "a model for")),
    (re.compile(r"\bat the intersection of\b", re.IGNORECASE), ("where", "right between")),
    (re.compile(r"\bat the forefront of\b", re.IGNORECASE), ("leading", "out in front of")),
    (re.compile(r"\bpave the way for\b", re.IGNORECASE), ("open the door for", "set up")),
    (re.compile(r"\bshed light on\b", re.IGNORECASE), ("help explain", "clarify")),
    (re.compile(r"\bbridge the gap\b", re.IGNORECASE), ("connect the two sides", "close the distance")),
    (re.compile(r"\bunlock the potential\b", re.IGNORECASE), ("make the most of", "tap into")),
    (re.compile(r"\bparadigm shift\b", re.IGNORECASE), ("major turn", "big shift")),
    (re.compile(r"\bdue to the fact that\b", re.IGNORECASE), ("because", "since")),
    (re.compile(r"\bin order to\b", re.IGNORECASE), ("to",)),
    (re.compile(r"\bplethora of\b", re.IGNORECASE), ("plenty of", "a stack of")),
    (re.compile(r"\bmyriad of\b", re.IGNORECASE), ("many", "dozens of")),
]

# Sentence-initial AI discourse markers -> natural varied transitions (or removal)
AI_STARTER_REPLACEMENTS: list[tuple[re.Pattern, tuple[str, ...]]] = [
    (re.compile(r"^\s*Furthermore,?\s+", re.IGNORECASE), ("Also, ", "On top of that, ", "")),
    (re.compile(r"^\s*Moreover,?\s+", re.IGNORECASE), ("Beyond that, ", "Plus, ", "")),
    (re.compile(r"^\s*Additionally,?\s+", re.IGNORECASE), ("Also, ", "Another piece: ", "")),
    (re.compile(r"^\s*Consequently,?\s+", re.IGNORECASE), ("As a result, ", "So ", "")),
    (re.compile(r"^\s*Subsequently,?\s+", re.IGNORECASE), ("Later, ", "After that, ")),
    (re.compile(r"^\s*Nevertheless,?\s+", re.IGNORECASE), ("Still, ", "Even so, ")),
    (re.compile(r"^\s*In conclusion,?\s+", re.IGNORECASE), ("At the end of the day, ", "All told, ", "Put simply, ")),
    (re.compile(r"^\s*To summarize,?\s+", re.IGNORECASE), ("In short, ", "Put briefly, ")),
    (re.compile(r"^\s*In summary,?\s+", re.IGNORECASE), ("In short, ", "To wrap up, ")),
    (re.compile(r"^\s*Ultimately,?\s+", re.IGNORECASE), ("In the end, ", "At bottom, ")),
    (re.compile(r"^\s*Importantly,?\s+", re.IGNORECASE), ("Crucially—no, ", "What stands out is that ", "")),
    (re.compile(r"^\s*Significantly,?\s+", re.IGNORECASE), ("Noticeably, ", "")),
    (re.compile(r"^\s*Notably,?\s+", re.IGNORECASE), ("Worth mentioning, ", "")),
    (re.compile(r"^\s*With that in mind,?\s+", re.IGNORECASE), ("Keeping that clear, ", "With that settled, ")),
    (re.compile(r"^\s*That being said,?\s+", re.IGNORECASE), ("Still, ", "Even then, ")),
]

# Clean replacement for "Importantly," without awkward phrasing
AI_STARTER_REPLACEMENTS[10] = (
    re.compile(r"^\s*Importantly,?\s+", re.IGNORECASE),
    ("What matters most is that ", "Here is the catch: ", ""),
)

# Single-word LLM hallmarks -> natural human equivalents
AI_WORD_REPLACEMENTS: list[tuple[re.Pattern, tuple[str, ...]]] = [
    (re.compile(r"\bever-evolving\b", re.IGNORECASE), ("changing", "shifting")),
    (re.compile(r"\bdelve\b", re.IGNORECASE), ("dig", "look")),
    (re.compile(r"\bdelves\b", re.IGNORECASE), ("digs", "looks")),
    (re.compile(r"\bdelving\b", re.IGNORECASE), ("digging", "looking")),
    (re.compile(r"\btapestry\b", re.IGNORECASE), ("mix", "blend")),
    (re.compile(r"\btestament\b", re.IGNORECASE), ("proof", "sign")),
    (re.compile(r"\bunwavering\b", re.IGNORECASE), ("steady", "firm")),
    (re.compile(r"\bbeacon\b", re.IGNORECASE), ("guide", "signal")),
    (re.compile(r"\bmultifaceted\b", re.IGNORECASE), ("layered", "complex")),
    (re.compile(r"\bintertwined\b", re.IGNORECASE), ("linked", "tied together")),
    (re.compile(r"\bintertwine\b", re.IGNORECASE), ("blend", "tie together")),
    (re.compile(r"\bpivotal\b", re.IGNORECASE), ("key", "central")),
    (re.compile(r"\bparamount\b", re.IGNORECASE), ("essential", "central")),
    (re.compile(r"\bfoster\b", re.IGNORECASE), ("build", "encourage")),
    (re.compile(r"\bfosters\b", re.IGNORECASE), ("builds", "encourages")),
    (re.compile(r"\bfostering\b", re.IGNORECASE), ("building", "encouraging")),
    (re.compile(r"\bleverage\b", re.IGNORECASE), ("use", "apply")),
    (re.compile(r"\bleverages\b", re.IGNORECASE), ("uses", "applies")),
    (re.compile(r"\bleveraging\b", re.IGNORECASE), ("using", "applying")),
    (re.compile(r"\butilize\b", re.IGNORECASE), ("use",)),
    (re.compile(r"\butilizes\b", re.IGNORECASE), ("uses",)),
    (re.compile(r"\butilizing\b", re.IGNORECASE), ("using",)),
    (re.compile(r"\bunderscore\b", re.IGNORECASE), ("highlight", "show")),
    (re.compile(r"\bunderscores\b", re.IGNORECASE), ("highlights", "shows")),
    (re.compile(r"\bunderscoring\b", re.IGNORECASE), ("highlighting", "showing")),
    (re.compile(r"\bshowcase\b", re.IGNORECASE), ("show", "display")),
    (re.compile(r"\bshowcases\b", re.IGNORECASE), ("shows", "displays")),
    (re.compile(r"\bshowcasing\b", re.IGNORECASE), ("showing", "displaying")),
    (re.compile(r"\bexemplify\b", re.IGNORECASE), ("illustrate", "show")),
    (re.compile(r"\bexemplifies\b", re.IGNORECASE), ("illustrates", "shows")),
    (re.compile(r"\bexemplifying\b", re.IGNORECASE), ("illustrating", "showing")),
    (re.compile(r"\bmeticulous\b", re.IGNORECASE), ("careful", "close")),
    (re.compile(r"\bmeticulously\b", re.IGNORECASE), ("carefully", "closely")),
    (re.compile(r"\bintricate\b", re.IGNORECASE), ("detailed", "complex")),
    (re.compile(r"\bintricacies\b", re.IGNORECASE), ("details", "fine points")),
    (re.compile(r"\btransformative\b", re.IGNORECASE), ("major", "far-reaching")),
    (re.compile(r"\bburgeoning\b", re.IGNORECASE), ("growing", "rising")),
    (re.compile(r"\bseamless\b", re.IGNORECASE), ("smooth", "clean")),
    (re.compile(r"\bseamlessly\b", re.IGNORECASE), ("smoothly", "cleanly")),
    (re.compile(r"\bholistic\b", re.IGNORECASE), ("full", "broad")),
    (re.compile(r"\bvital\b", re.IGNORECASE), ("key", "needed")),
    (re.compile(r"\bcrucial\b", re.IGNORECASE), ("key", "important")),
    (re.compile(r"\bvibrant\b", re.IGNORECASE), ("lively", "active")),
    (re.compile(r"\bplethora\b", re.IGNORECASE), ("lot", "wealth")),
    (re.compile(r"\bmyriad\b", re.IGNORECASE), ("many", "countless")),
    (re.compile(r"\bembark\b", re.IGNORECASE), ("start", "set out")),
    (re.compile(r"\bembarks\b", re.IGNORECASE), ("starts", "sets out")),
    (re.compile(r"\bembarking\b", re.IGNORECASE), ("starting", "setting out")),
    (re.compile(r"\brealm\b", re.IGNORECASE), ("area", "field")),
    (re.compile(r"\brealms\b", re.IGNORECASE), ("areas", "fields")),
    (re.compile(r"\blandscape\b", re.IGNORECASE), ("field", "space")),
    (re.compile(r"\blandscapes\b", re.IGNORECASE), ("fields", "spaces")),
    (re.compile(r"\bsynergy\b", re.IGNORECASE), ("teamwork", "fit")),
    (re.compile(r"\bsynergies\b", re.IGNORECASE), ("connections", "overlaps")),
    (re.compile(r"\bnuanced\b", re.IGNORECASE), ("subtle", "layered")),
    (re.compile(r"\bnuance\b", re.IGNORECASE), ("detail", "shade")),
    (re.compile(r"\bnuances\b", re.IGNORECASE), ("details", "subtleties")),
    (re.compile(r"\bpoised\b", re.IGNORECASE), ("ready", "set")),
    (re.compile(r"\bcrucible\b", re.IGNORECASE), ("test", "pressure point")),
    (re.compile(r"\bconduit\b", re.IGNORECASE), ("channel", "link")),
    (re.compile(r"\bbedrock\b", re.IGNORECASE), ("base", "foundation")),
    (re.compile(r"\bcornerstone\b", re.IGNORECASE), ("anchor", "core")),
    (re.compile(r"\blinchpin\b", re.IGNORECASE), ("anchor", "key piece")),
    (re.compile(r"\bepitome\b", re.IGNORECASE), ("height", "best example")),
    (re.compile(r"\bimperative\b", re.IGNORECASE), ("urgent", "necessary")),
    (re.compile(r"\bprofound\b", re.IGNORECASE), ("deep", "lasting")),
    (re.compile(r"\bprofoundly\b", re.IGNORECASE), ("deeply",)),
    (re.compile(r"\bindispensable\b", re.IGNORECASE), ("essential", "needed")),
    (re.compile(r"\binextricably\b", re.IGNORECASE), ("tightly", "closely")),
    (re.compile(r"\bresonate\b", re.IGNORECASE), ("land well", "click")),
    (re.compile(r"\bresonates\b", re.IGNORECASE), ("lands well", "sticks")),
    (re.compile(r"\bresonating\b", re.IGNORECASE), ("landing", "clicking")),
    (re.compile(r"\bharness\b", re.IGNORECASE), ("tap", "put to work")),
    (re.compile(r"\bharnesses\b", re.IGNORECASE), ("taps", "uses")),
    (re.compile(r"\bharnessing\b", re.IGNORECASE), ("tapping", "using")),
    (re.compile(r"\bcatalyst\b", re.IGNORECASE), ("spark", "trigger")),
    (re.compile(r"\bcatalysts\b", re.IGNORECASE), ("sparks", "triggers")),
    (re.compile(r"\bstreamline\b", re.IGNORECASE), ("simplify", "speed up")),
    (re.compile(r"\bstreamlines\b", re.IGNORECASE), ("simplifies", "speeds up")),
    (re.compile(r"\bstreamlining\b", re.IGNORECASE), ("simplifying", "trimming")),
    (re.compile(r"\borchestrate\b", re.IGNORECASE), ("coordinate", "run")),
    (re.compile(r"\borchestrates\b", re.IGNORECASE), ("coordinates", "runs")),
    (re.compile(r"\borchestrating\b", re.IGNORECASE), ("coordinating", "running")),
    (re.compile(r"\bspearhead\b", re.IGNORECASE), ("lead", "drive")),
    (re.compile(r"\bspearheads\b", re.IGNORECASE), ("leads", "drives")),
    (re.compile(r"\bspearheading\b", re.IGNORECASE), ("leading", "driving")),
    (re.compile(r"\bcommendable\b", re.IGNORECASE), ("admirable", "solid")),
    (re.compile(r"\bgroundbreaking\b", re.IGNORECASE), ("original", "new")),
    (re.compile(r"\bunparalleled\b", re.IGNORECASE), ("rare", "unmatched")),
    (re.compile(r"\brevolutionize\b", re.IGNORECASE), ("reshape", "remake")),
    (re.compile(r"\brevolutionizes\b", re.IGNORECASE), ("reshapes", "remakes")),
    (re.compile(r"\brevolutionizing\b", re.IGNORECASE), ("reshaping", "remaking")),
]

# Contractions to inject natural conversational rhythm
CONTRACTION_RULES: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\bdo not\b", re.IGNORECASE), "don't"),
    (re.compile(r"\bdoes not\b", re.IGNORECASE), "doesn't"),
    (re.compile(r"\bdid not\b", re.IGNORECASE), "didn't"),
    (re.compile(r"\bcannot\b", re.IGNORECASE), "can't"),
    (re.compile(r"\bcan not\b", re.IGNORECASE), "can't"),
    (re.compile(r"\bwill not\b", re.IGNORECASE), "won't"),
    (re.compile(r"\bwould not\b", re.IGNORECASE), "wouldn't"),
    (re.compile(r"\bcould not\b", re.IGNORECASE), "couldn't"),
    (re.compile(r"\bshould not\b", re.IGNORECASE), "shouldn't"),
    (re.compile(r"\bis not\b", re.IGNORECASE), "isn't"),
    (re.compile(r"\bare not\b", re.IGNORECASE), "aren't"),
    (re.compile(r"\bwas not\b", re.IGNORECASE), "wasn't"),
    (re.compile(r"\bwere not\b", re.IGNORECASE), "weren't"),
    (re.compile(r"\bhave not\b", re.IGNORECASE), "haven't"),
    (re.compile(r"\bhas not\b", re.IGNORECASE), "hasn't"),
    (re.compile(r"\bhad not\b", re.IGNORECASE), "hadn't"),
    (re.compile(r"\bit is\b", re.IGNORECASE), "it's"),
    (re.compile(r"\bthat is\b", re.IGNORECASE), "that's"),
    (re.compile(r"\bthere is\b", re.IGNORECASE), "there's"),
    (re.compile(r"\bthey are\b", re.IGNORECASE), "they're"),
    (re.compile(r"\bwe are\b", re.IGNORECASE), "we're"),
    (re.compile(r"\byou are\b", re.IGNORECASE), "you're"),
]

# Corporate / synthetic stiff phrasings -> natural active speech
CORPORATE_SOFTENERS: list[tuple[re.Pattern, tuple[str, ...]]] = [
    (re.compile(r"\bis transforming\b", re.IGNORECASE), ("is reshaping", "reshapes")),
    (re.compile(r"\bare transforming\b", re.IGNORECASE), ("are reshaping", "reshape")),
    (re.compile(r"\bprocess large volumes of data\b", re.IGNORECASE), ("crunch huge amounts of data", "chew through massive datasets")),
    (re.compile(r"\bprovide significant efficiencies for\b", re.IGNORECASE), ("speed up", "take friction out of")),
    (re.compile(r"\bcontinue to improve through\b", re.IGNORECASE), ("keep getting sharper from", "improve as they learn from")),
    (re.compile(r"\benhance operational productivity\b", re.IGNORECASE), ("get more done each day", "lift daily output")),
    (re.compile(r"\bwith high precision\b", re.IGNORECASE), ("with tight accuracy", "cleanly and accurately")),
    (re.compile(r"\bthese automated systems\b", re.IGNORECASE), ("these tools", "systems like these")),
    (re.compile(r"\borganizations adopt\b", re.IGNORECASE), ("teams pick up", "companies bring in")),
    (re.compile(r"\bcontemporary workflows\b", re.IGNORECASE), ("day-to-day work", "everyday workflows")),
    (re.compile(r"\bsustainable progress\b", re.IGNORECASE), ("steady progress", "lasting gains")),
    (re.compile(r"\bcollaborative solutions\b", re.IGNORECASE), ("ways to work together", "shared tools")),
    (re.compile(r"\bdynamic frameworks\b", re.IGNORECASE), ("flexible systems", "working setups")),
    (re.compile(r"\bacross the world\b", re.IGNORECASE), ("almost everywhere", "around the globe")),
    (re.compile(r"\bmany industries\b", re.IGNORECASE), ("plenty of fields", "all kinds of industries")),
]


def _preserve_case(original: str, replacement: str) -> str:
    """Match replacement initial capitalization to the matched source span."""
    if not replacement:
        return replacement
    if original.isupper() and len(original) > 1:
        return replacement.upper()
    if original[0].isupper():
        return replacement[0].upper() + replacement[1:]
    return replacement[0].lower() + replacement[1:]


class TextHumanizer:
    """Transforms synthetic, formulaic text into human-cadenced prose across the entire document."""

    def __init__(self, tone: str = "balanced") -> None:
        self.tone = tone if tone in ("balanced", "casual", "editorial") else "balanced"

    def sanitize_ai_markers(self, text: str) -> str:
        """Replace banned AI cliché words, phrases, and starters while keeping overall structure intact.

        Useful both inside the deterministic humanizer and as a post-LLM guard.
        """
        if not text or not text.strip():
            return text

        paragraphs = split_paragraphs(text)
        if not paragraphs:
            paragraphs = [text.strip()]

        cleaned_paragraphs: list[str] = []
        sent_idx = 0
        for para in paragraphs:
            sentences = split_sentences(para)
            if not sentences:
                cleaned_paragraphs.append(para)
                continue
            out_sents: list[str] = []
            for s in sentences:
                out_sents.append(self._replace_lexical_markers(s, sent_idx))
                sent_idx += 1
            cleaned_paragraphs.append(" ".join(out_sents))

        return "\n\n".join(cleaned_paragraphs)

    def humanize(self, text: str, tone: str | None = None) -> str:
        """Apply full document humanization preserving all sentences and meaning."""
        if not text or not text.strip():
            return text

        active_tone = tone if tone in ("balanced", "casual", "editorial") else self.tone
        paragraphs = split_paragraphs(text)
        if not paragraphs:
            paragraphs = [text.strip()]

        revised_paragraphs: list[str] = []
        global_sent_idx = 0

        for para in paragraphs:
            sentences = split_sentences(para)
            if not sentences:
                revised_paragraphs.append(para)
                continue

            revised_sentences: list[str] = []
            for s in sentences:
                revised_s = self._humanize_sentence(s, global_sent_idx, active_tone)
                revised_sentences.append(revised_s)
                global_sent_idx += 1

            paced_sentences = self._adjust_cadence_flow(revised_sentences, active_tone)
            revised_paragraphs.append(" ".join(paced_sentences))

        return "\n\n".join(revised_paragraphs)

    def _replace_lexical_markers(self, text: str, index: int) -> str:
        """Replace AI transition starters, phrases, and hallmark words with case preservation."""
        cleaned = text.strip()
        if not cleaned:
            return text

        # 1. Replace rigid sentence-initial transition starters
        for pattern, options in AI_STARTER_REPLACEMENTS:
            if pattern.match(cleaned):
                chosen = options[index % len(options)]
                cleaned = pattern.sub(chosen, cleaned, count=1)
                if cleaned:
                    cleaned = cleaned[0].upper() + cleaned[1:]
                break

        # 2. Replace formulaic "not only ... but also ..." structures cleanly
        cleaned = re.sub(
            r"\bnot only\s+([^,;.!?]+?)(?:,\s*|\s+)but also\s+([^.!?]+)",
            lambda m: _preserve_case(m.group(0), f"both {m.group(1).strip()} and {m.group(2).strip()}"),
            cleaned,
            flags=re.IGNORECASE,
        )

        # 3. Replace multi-word AI phrases
        for pattern, options in AI_PHRASE_REPLACEMENTS:
            chosen = options[index % len(options)]
            cleaned = pattern.sub(lambda m, rep=chosen: _preserve_case(m.group(0), rep), cleaned)

        # 4. Replace single-word AI signatures
        for pattern, options in AI_WORD_REPLACEMENTS:
            chosen = options[index % len(options)]
            cleaned = pattern.sub(lambda m, rep=chosen: _preserve_case(m.group(0), rep), cleaned)

        # Collapse accidental double spaces around punctuation
        cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
        return cleaned

    def _humanize_sentence(self, sentence: str, index: int, tone: str) -> str:
        """Humanize a single sentence: remove AI markers, soften stiff prose, and add natural flow."""
        cleaned = self._replace_lexical_markers(sentence, index)
        if not cleaned:
            return sentence

        # Soften corporate/synthetic phrasing
        for pattern, options in CORPORATE_SOFTENERS:
            chosen = options[index % len(options)]
            cleaned = pattern.sub(lambda m, rep=chosen: _preserve_case(m.group(0), rep), cleaned)

        # Inject natural contractions (more frequent in casual/balanced, selective in editorial)
        if tone in ("balanced", "casual"):
            for pattern, contraction in CONTRACTION_RULES:
                cleaned = pattern.sub(
                    lambda m, rep=contraction: _preserve_case(m.group(0), rep),
                    cleaned,
                )
        elif index % 2 == 1:
            # Editorial tone applies subtle contractions on alternate sentences
            for pattern, contraction in CONTRACTION_RULES[:14]:
                cleaned = pattern.sub(
                    lambda m, rep=contraction: _preserve_case(m.group(0), rep),
                    cleaned,
                )

        # Vary monotonous starters across the document (not just fixed indices 1 & 3)
        cleaned = self._vary_sentence_opener(cleaned, index, tone)

        if not re.search(r"[.!?\"'”’]$", cleaned):
            cleaned += "."

        return cleaned

    @staticmethod
    def _vary_sentence_opener(s: str, index: int, tone: str) -> str:
        """Add natural conversational cadence openers on select sentences when appropriate."""
        words = s.split()
        if len(words) < 7:
            return s

        first_lower = words[0].lower().rstrip(",")
        # Avoid stacking onto sentences that already begin with a transitional adverbial
        if re.match(r"^(Also|Still|So|But|And|Yet|Here|In fact|In practice|Meanwhile|At the same time|Honestly|Even so)\b", s):
            return s

        if index % 5 == 1 and first_lower in ("modern", "these", "this", "many", "such", "automated"):
            opener = "Honestly, " if tone == "casual" else "In practice, "
            return opener + s[0].lower() + s[1:]
        if index % 5 == 3 and first_lower in ("machine", "models", "data", "learning", "teams", "companies", "research"):
            opener = "And on top of that, " if tone == "casual" else "At the same time, "
            return opener + s[0].lower() + s[1:]
        return s

    def _adjust_cadence_flow(self, sentences: list[str], tone: str) -> list[str]:
        """Reshape sentence pacing to eliminate length monotony without breaking lists."""
        if len(sentences) < 2:
            return sentences

        # Step 1: Break overly long compound sentences cleanly at clause boundaries (not inside lists)
        expanded: list[str] = []
        for s in sentences:
            words = tokenize_words(s)
            if len(words) > 26 and self._can_split_compound_and(s):
                left, right = s.split(", and ", 1)
                expanded.append(left.strip() + ".")
                right_clean = right.strip()
                expanded.append(right_clean[0].upper() + right_clean[1:] if right_clean else right_clean)
            elif len(words) > 26 and "; " in s:
                left, right = s.split("; ", 1)
                expanded.append(left.strip() + ".")
                right_clean = right.strip()
                expanded.append(right_clean[0].upper() + right_clean[1:] if right_clean else right_clean)
            else:
                expanded.append(s)

        if len(expanded) < 3:
            return expanded

        # Step 2: Detect runs of 3 near-identical sentence lengths and break the rhythm
        result: list[str] = []
        i = 0
        while i < len(expanded):
            curr = expanded[i]
            if (
                i >= 1
                and i + 1 < len(expanded)
                and self._is_monotone_triplet(expanded[i - 1], curr, expanded[i + 1])
            ):
                curr_wc = len(tokenize_words(curr))
                next_wc = len(tokenize_words(expanded[i + 1]))
                # Option A: Merge curr + next with an em-dash or conjunction if combined length stays readable
                if curr_wc + next_wc <= 26 and not curr.endswith(("?", "!")):
                    left_body = re.sub(r"[.]+$", "", curr.strip())
                    right_body = expanded[i + 1].strip()
                    connector = " — and " if tone != "editorial" else "; "
                    if tone != "editorial":
                        right_body = re.sub(r"^(?:Also|Plus|Beyond that|On top of that),?\s+", "", right_body, flags=re.IGNORECASE)
                    if right_body and not right_body.startswith(("I ", "I'", "I’")):
                        right_body = right_body[0].lower() + right_body[1:]
                    result.append(f"{left_body}{connector}{right_body}")
                    i += 2
                    continue
                # Option B: Split curr on a natural preposition/conjunction boundary if long enough
                split_pair = self._split_for_short_punch(curr)
                if split_pair is not None:
                    result.extend(split_pair)
                    i += 1
                    continue

            result.append(curr)
            i += 1

        return result

    @staticmethod
    def _is_monotone_triplet(s1: str, s2: str, s3: str) -> bool:
        l1 = len(tokenize_words(s1))
        l2 = len(tokenize_words(s2))
        l3 = len(tokenize_words(s3))
        return l1 > 0 and abs(l1 - l2) <= 3 and abs(l2 - l3) <= 3

    @staticmethod
    def _can_split_compound_and(sentence: str) -> bool:
        """Ensure ', and ' separates independent clauses rather than list items."""
        if ", and " not in sentence:
            return False
        left, right = sentence.split(", and ", 1)
        left_words = tokenize_words(left)
        right_words = tokenize_words(right)
        # Oxford comma list guard: if left ends with 'word, word' where last comma precedes few words
        if "," in left:
            tail_after_comma = left.rsplit(",", 1)[-1]
            if len(tokenize_words(tail_after_comma)) <= 3:
                return False
        return len(left_words) >= 8 and len(right_words) >= 5

    @staticmethod
    def _split_for_short_punch(sentence: str) -> list[str] | None:
        """Split a monotonous sentence into a longer clause + crisp follow-up when safe."""
        m = re.search(r",\s+(?:while|which|though|because)\s+", sentence)
        if m and m.start() > 25:
            left = sentence[: m.start()].strip()
            right = sentence[m.end() :].strip()
            if len(tokenize_words(left)) >= 6 and len(tokenize_words(right)) >= 4:
                connector = "Still, " if "though" in m.group(0) or "while" in m.group(0) else "That's because "
                if right and not right.startswith(("I ", "I'", "I’")):
                    right = right[0].lower() + right[1:]
                return [left + ".", connector + right]
        return None
