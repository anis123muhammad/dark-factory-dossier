"""Pages, sentences and Appendix A support rules (spec §4 "Pages", Appendix A).

Implemented literally: the appendix is the whole definition of "supports" and its rules
deliberately reject some true statements (two numbers in different ranges, an extra
capitalised run next to a CEO name, ...). Do not make these rules "smarter".
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any

LEGAL_SUFFIXES: tuple[str, ...] = (
    "Inc.", "Corp.", "LLC", "LLP", "L.P.", "Ltd", "Limited", "Pty Ltd", "plc", "PLC", "GmbH", "AG", "KG",
    "SE", "AS", "A/S", "ASA", "AB", "Oy", "Oyj", "B.V.", "N.V.", "S.A.", "S.A.S.", "S.L.", "S.r.l.",
    "S.p.A.", "s.r.o.", "a.s.", "K.K.",
)
_DOT_SUFFIXES = tuple(s for s in LEGAL_SUFFIXES if s.endswith("."))

STATEMENT_PHRASES: dict[str, tuple[str, ...]] = {
    "legal_name": ("legal name", "registered name", "registered as", "registered company", "legal entity",
                   "name of record"),
    "hq_city": ("headquartered in", "headquarters in", "head office in", "based in", "registered office in",
                "registered seat in"),
    "ceo": ("chief executive officer", "chief executive", "CEO"),
    "founded_year": ("founded", "founding", "established", "incorporated"),
    "headcount_range": ("employs", "employees", "staff", "people", "headcount", "workforce"),
    "funding_total": ("raised", "funding", "invested", "investment"),
}
NEGATING_PHRASES: tuple[str, ...] = (
    "in talks to", "plans to", "planning to", "wants to", "expects to", "hopes to", "aims to", "seeking",
    "could", "would", "might", "reportedly", "rumoured", "former", "formerly", "will become", "not",
)
HEADCOUNT_RANGES: tuple[tuple[int, int | None, str], ...] = (
    (1, 10, "1-10"), (11, 50, "11-50"), (51, 200, "51-200"), (201, 500, "201-500"),
    (501, 1000, "501-1000"), (1001, 5000, "1001-5000"), (5001, 10000, "5001-10000"), (10001, None, "10001+"),
)

_LINE_BREAK = re.compile(r"\r\n|\r|\n")
_WS_RUN = re.compile(r"\s+")
_NUMBER_TOKEN = re.compile(r"[0-9][0-9.,]*[0-9]|[0-9]")
_NUMBER_GRAMMAR = re.compile(r"^(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?$")
_CLOSERS = '"”’)'
_SCALES = {"k": 1000, "thousand": 1000, "m": 10**6, "mn": 10**6, "million": 10**6, "bn": 10**9, "billion": 10**9}


def _alnum(ch: str) -> bool:
    return ch.isalpha() or ch.isdigit()


def _before(text: str, i: int) -> str:
    return text[i - 1] if i > 0 else ""


def _after(text: str, i: int) -> str:
    return text[i] if i < len(text) else ""


def _phrase_regex(phrase: str) -> re.Pattern[str]:
    """Whole-word, case-insensitive; the characters around the match are not letters or digits."""
    return re.compile(r"(?<![^\W_])" + re.escape(phrase).replace(r"\ ", " ") + r"(?![^\W_])", re.IGNORECASE)


_PHRASE_CACHE: dict[str, re.Pattern[str]] = {}


def find_phrase(text: str, phrase: str) -> list[tuple[int, int]]:
    pattern = _PHRASE_CACHE.get(phrase)
    if pattern is None:
        pattern = _PHRASE_CACHE[phrase] = _phrase_regex(phrase)
    return [(m.start(), m.end()) for m in pattern.finditer(text)]


def company_name(domain: str) -> str:
    """First label of the domain with each '-' read as a space (A.2)."""
    return domain.split(".")[0].replace("-", " ")


# ------------------------------------------------------------------ pages (§4)
def _capitalised(word: str) -> bool:
    return len(word) >= 2 and word[0].isupper() and all(c.islower() for c in word[1:])


def is_header_line(line: str) -> bool:
    name, sep, rest = line.partition(":")
    if not sep or not name or (rest and not rest.startswith(" ")):
        return False
    return all(part.isalpha() and _capitalised(part) for part in name.split("-"))


def prose_of(text: str) -> str:
    """The page's prose: everything after the header (§4 Pages)."""
    lines = _LINE_BREAK.split(text)
    if not lines or not is_header_line(lines[0]):
        return text
    for i, line in enumerate(lines):
        if line.strip() == "":
            return "\n".join(lines[i + 1 :])
    return ""


# ------------------------------------------------------------- sentences (A.1)
def _ends_suffix(line: str, dot: int) -> bool:
    """The '.' at `dot` ends a legal-form suffix written as a whole word."""
    for suffix in _DOT_SUFFIXES:
        start = dot - len(suffix) + 1
        if start >= 0 and line[start : dot + 1] == suffix and not _alnum(_before(line, start)):
            return True
    return False


def split_line(line: str) -> list[str]:
    """Sentences of one line, each without surrounding whitespace (A.1)."""
    sentences: list[str] = []
    start = 0
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch in ".!?":
            j = i + 1
            while j < n and line[j] in _CLOSERS:
                j += 1
            if j < n and line[j].isspace() and not (ch == "." and _ends_suffix(line, i)):
                sentences.append(line[start:j])
                start = j
                i = j
                continue
        i += 1
    sentences.append(line[start:])
    return [s.strip() for s in sentences if s.strip()]


def page_sentences(text: str) -> list[str]:
    """Every sentence of a page's prose, verbatim."""
    out: list[str] = []
    for line in _LINE_BREAK.split(prose_of(text)):
        out.extend(split_line(line))
    return out


def is_single_sentence(excerpt: str) -> bool:
    return len(split_line(_WS_RUN.sub(" ", excerpt))) == 1


# ---------------------------------------------------------------- words (A.4)
def _letter_runs(text: str) -> list[tuple[int, int]]:
    runs: list[tuple[int, int]] = []
    i, n = 0, len(text)
    while i < n:
        if text[i].isalpha():
            j = i
            while j < n and text[j].isalpha():
                j += 1
            runs.append((i, j))
            i = j
        else:
            i += 1
    return runs


def capitalised_words(text: str) -> list[tuple[int, int]]:
    return [
        (s, e) for s, e in _letter_runs(text)
        if _capitalised(text[s:e]) and not _before(text, s).isdigit() and not _after(text, e).isdigit()
    ]


# --------------------------------------------------------------- numbers (A.4)
class _Num:
    __slots__ = ("start", "end", "text", "valid", "in_amount")

    def __init__(self, start: int, end: int, text: str) -> None:
        self.start, self.end, self.text = start, end, text
        self.valid = bool(_NUMBER_GRAMMAR.match(text))
        self.in_amount = False

    @property
    def decimal(self) -> Decimal:
        return Decimal(self.text.replace(",", ""))


def _numbers(text: str) -> list[_Num]:
    return [_Num(m.start(), m.end(), m.group()) for m in _NUMBER_TOKEN.finditer(text)]


def _starts_ci(text: str, i: int, word: str) -> bool:
    return text[i : i + len(word)].lower() == word.lower()


def _amounts(text: str, numbers: list[_Num]) -> list[int | None]:
    """Amounts (A.4) in US dollars; None for an amount that is not a whole number of dollars."""
    values: list[int | None] = []
    for num in numbers:
        if not num.valid:
            continue
        scale: int | None = None
        end = num.end
        # form 1: $ / US$ / USD, an optional space, the number, an optional scale
        prefix_ok = False
        for gap in (" ", ""):
            p_end = num.start - len(gap)
            if gap and _before(text, num.start) != " ":
                continue
            for prefix in ("US$", "USD", "$"):
                p_start = p_end - len(prefix)
                if p_start >= 0 and text[p_start:p_end].lower() == prefix.lower() and not _alnum(_before(text, p_start)):
                    prefix_ok = True
                    break
            if prefix_ok:
                break
        if prefix_ok:
            for sc in ("mn", "bn", "k", "m"):
                if _starts_ci(text, end, sc) and not _alnum(_after(text, end + len(sc))):
                    scale, end = _SCALES[sc], end + len(sc)
                    break
            else:
                if _after(text, end) == " ":
                    for word in ("thousand", "million", "billion"):
                        if _starts_ci(text, end + 1, word) and not _alnum(_after(text, end + 1 + len(word))):
                            scale, end = _SCALES[word], end + 1 + len(word)
                            break
            if _alnum(_after(text, end)):
                prefix_ok = False
        is_amount = prefix_ok
        if not is_amount and not _alnum(_before(text, num.start)):
            # form 2: the number, an optional scale word, then "dollars" or "US dollars"
            cur = num.end
            scale2 = 1
            if _after(text, cur) == " ":
                for word in ("thousand", "million", "billion"):
                    if _starts_ci(text, cur + 1, word) and not _alnum(_after(text, cur + 1 + len(word))):
                        scale2, cur = _SCALES[word], cur + 1 + len(word)
                        break
            for tail in (" dollars", " US dollars"):
                if _starts_ci(text, cur, tail) and not _alnum(_after(text, cur + len(tail))):
                    is_amount, scale = True, scale2
                    break
        if not is_amount:
            continue
        num.in_amount = True
        try:
            total = num.decimal * (scale or 1)
        except InvalidOperation:  # pragma: no cover - grammar already checked
            values.append(None)
            continue
        values.append(int(total) if total == total.to_integral_value() else None)
    return values


def _plain_numbers(text: str, numbers: list[_Num]) -> list[_Num]:
    """Numbers not part of an amount and not directly next to a letter."""
    return [
        n for n in numbers
        if n.valid and not n.in_amount and not _before(text, n.start).isalpha() and not _after(text, n.end).isalpha()
    ]


def headcount_range(count: int) -> str | None:
    for low, high, label in HEADCOUNT_RANGES:
        if count >= low and (high is None or count <= high):
            return label
    return None


# ----------------------------------------------------------- values per field
def _company_spans(text: str, domain: str) -> list[tuple[int, int]]:
    return find_phrase(text, company_name(domain)) + find_phrase(text, domain)


def _legal_name_values(text: str, domain: str) -> list[str]:
    values: list[str] = []
    for start, end in sorted(_company_spans(text, domain)):
        cur = end
        while True:
            matched = _suffix_at(text, cur)
            if matched is not None:
                values.append(text[start:matched])
                break
            if _after(text, cur) != " ":
                break
            word_end = _word_end(text, cur + 1)
            if word_end is None:
                break
            cur = word_end
    return values


def _suffix_at(text: str, cur: int) -> int | None:
    """End of `[,] SUFFIX` starting at `cur`, the shortest that fits, or None."""
    best: int | None = None
    for gap in (", ", " "):
        if text[cur : cur + len(gap)] != gap:
            continue
        s = cur + len(gap)
        for suffix in LEGAL_SUFFIXES:
            if text[s : s + len(suffix)] == suffix and not _alnum(_after(text, s + len(suffix))):
                end = s + len(suffix)
                best = end if best is None else min(best, end)
    return best


def _word_end(text: str, i: int) -> int | None:
    """End of a capitalised or uppercase word starting exactly at `i`."""
    if i >= len(text) or not text[i].isalpha() or _before(text, i).isalpha() or _before(text, i).isdigit():
        return None
    j = i
    while j < len(text) and text[j].isalpha():
        j += 1
    word = text[i:j]
    if _after(text, j).isdigit():
        return None
    if _capitalised(word) or (len(word) >= 2 and all(c.isupper() for c in word)):
        return j
    return None


def _hq_city_values(text: str) -> list[str]:
    words = capitalised_words(text)
    starts = {s: e for s, e in words}
    ends = {e: s for s, e in words}
    values: list[str] = []
    for phrase in STATEMENT_PHRASES["hq_city"]:
        for _, p_end in find_phrase(text, phrase):
            if _after(text, p_end) != " " or (p_end + 1) not in starts:
                continue
            if p_end in ends:  # the phrase's last word is itself capitalised: part of a longer run
                continue
            cur_end = starts[p_end + 1]
            while _after(text, cur_end) in (" ", "-") and (cur_end + 1) in starts:
                cur_end = starts[cur_end + 1]
            values.append(text[p_end + 1 : cur_end])
    return values


def _ceo_values(text: str, domain: str) -> list[str]:
    masked = find_phrase(text, company_name(domain))
    for phrase in STATEMENT_PHRASES["ceo"]:
        masked += find_phrase(text, phrase)

    def is_masked(s: int, e: int) -> bool:
        return any(ms < e and s < me for ms, me in masked)

    words = [(s, e) for s, e in capitalised_words(text) if not is_masked(s, e)]
    runs: list[list[tuple[int, int]]] = []
    for s, e in words:
        if runs and runs[-1][-1][1] + 1 == s and text[runs[-1][-1][1]] == " " and not is_masked(runs[-1][-1][1], s):
            runs[-1].append((s, e))
        else:
            runs.append([(s, e)])
    return [text[run[0][0] : run[-1][1]] for run in runs if 2 <= len(run) <= 3]


def field_values(text: str, field: str, domain: str) -> list[Any]:
    """Every value in the field's format in `text`, normalised (A.4, A.5)."""
    if field == "legal_name":
        return _legal_name_values(text, domain)
    if field == "hq_city":
        return _hq_city_values(text)
    if field == "ceo":
        return _ceo_values(text, domain)
    numbers = _numbers(text)
    amounts = _amounts(text, numbers)
    if field == "funding_total":
        return [a for a in amounts if a is not None]
    plain = _plain_numbers(text, numbers)
    if field == "founded_year":
        return [int(n.text) for n in plain if re.fullmatch(r"[0-9]{4}", n.text) and 1800 <= int(n.text) <= 2099]
    if field == "headcount_range":
        out = []
        for n in plain:
            if "." in n.text:
                continue
            count = int(n.text.replace(",", ""))
            label = headcount_range(count) if count >= 1 else None
            if label:
                out.append(label)
        return out
    raise ValueError(field)


# ------------------------------------------------------------------- A.2 rule
def names_company(text: str, domain: str) -> bool:
    return bool(_company_spans(text, domain))


def supports(text: str, field: str, domain: str, *, check_single: bool = True) -> Any | None:
    """The value V that `text` supports for `field` of the company at `domain`, or None (A.2)."""
    if check_single and not is_single_sentence(text):
        return None
    if not names_company(text, domain):
        return None
    if not any(find_phrase(text, p) for p in STATEMENT_PHRASES[field]):
        return None
    if any(find_phrase(text, p) for p in NEGATING_PHRASES):
        return None
    values = field_values(text, field, domain)
    if not values or any(v != values[0] for v in values):
        return None
    return values[0]


def short_excerpt(sentence: str, field: str, domain: str, value: Any, limit: int = 500) -> str | None:
    """A sub-span of a long supporting sentence, at most `limit` characters, that still supports `value`."""
    spans = _company_spans(sentence, domain)
    phrases = [s for p in STATEMENT_PHRASES[field] for s in find_phrase(sentence, p)]
    if not spans or not phrases:
        return None
    for cs, ce in spans:
        for ps, pe in phrases:
            lo, hi = min(cs, ps), max(ce, pe)
            # widen to the right to take in the value, then try the smallest window that works
            for extra in range(0, limit):
                end = min(len(sentence), hi + extra)
                candidate = sentence[lo:end].strip()
                if len(candidate) > limit:
                    break
                if supports(candidate, field, domain) == value:
                    return candidate
                if end == len(sentence):
                    break
    return None
