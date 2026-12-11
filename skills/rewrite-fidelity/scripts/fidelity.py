#!/usr/bin/env python3
"""Check that a rewrite kept the meaning-bearing parts of the original.

Style linters (ste-lint.py and similar) check the shape of ONE text. This
script compares TWO texts: an original and its rewrite. It extracts the parts
that carry meaning and that a simplifying rewrite tends to lose or change:

    literals     code spans, code blocks, URLs, paths, flags, identifiers,
                 error codes, versions          -> must survive verbatim
    numbers      Arabic, English and Russian number words, normalized
                 ("три" == "3" == "three")      -> same multiset
    modality     requirement / prohibition / recommendation / permission /
                 ability / possibility / approximation, per language
    conditions   if / unless / until / если / кроме / иначе / только если ...
    negation     not / never / не / нет / без ...
    scope        all / only / at least / все / только / не менее ...
    quoted       "..." “...” «...» (UI labels, error text)
    compare.op   each comparison operator counted separately (< > <= >= ≤ ≥); a flipped
                 operator keeps the total count but is still an error
    compare.dir  who beats whom: (winner, loser) pairs from "A is better than B", "A лучше B", "A превосходит B", "A уступает B", "A > B".
                 A pair that comes back reversed is an error; a lost or new comparison is a warning
    strength     claim-strengthening words (proved, always, definitely, доказано, всегда, полностью ...):
                 more of them in the rewrite is an error, fewer is a warning

It reports what disappeared or appeared. It cannot prove that meaning is
preserved: a count that matches can still hide a flipped condition. Use it as
the mechanical first pass, then do the claim-by-claim check in SKILL.md.

Usage:
    fidelity.py ORIGINAL REWRITE            # files; "-" reads stdin
    fidelity.py --json ORIGINAL REWRITE
    fidelity.py --strict ORIGINAL REWRITE   # warnings also fail the run
    fidelity.py --selftest

The last line of the text output is `RESULT: FAIL | PASS WITH WARNINGS | PASS`
(also `result` in --json). A pass means "nothing mechanical changed", not "same meaning".

Exit 0 when no error-level finding, 1 otherwise, 2 on usage error.
Stdlib only, Python 3.8+.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter

# ---------------------------------------------------------------------------
# Literal extraction. Each literal is removed from the text after extraction
# so that later passes (numbers, modals) do not count it a second time.
# ---------------------------------------------------------------------------

FENCE_BLOCK = re.compile(r"^[ \t]*(```|~~~)[^\n]*\n(.*?)^[ \t]*\1[ \t]*$", re.M | re.S)
INLINE_CODE = re.compile(r"`([^`\n]+)`")
URL = re.compile(r"\bhttps?://[^\s)\]>\"'»]+")
PATH = re.compile(
    r"(?<![\w/])(?:~|\.{1,2})?/(?:[\w.\-]+/)*[\w.\-]*[\w\-]"     # /etc/x, ./a/b, ~/x
    r"|(?<![\w/.])[\w\-]+(?:/[\w.\-]*[\w\-])+"                     # src/app/main.py
)
FILENAME = re.compile(
    r"(?<![\w.])[\w\-]+\.(?:py|js|mjs|ts|tsx|jsx|json|ya?ml|md|toml|sh|go|rs|java|"
    r"kt|rb|php|c|h|cpp|txt|log|csv|conf|ini|env|lock|sql|html|css|xml)\b"
)
FLAG = re.compile(r"(?<![\w\-])--?[A-Za-z][\w\-]*(?:=\S+)?")
ERROR_CODE = re.compile(r"\b(?:[A-Z]{1,6}-?\d{2,}|0x[0-9A-Fa-f]{2,})\b")
VERSION = re.compile(r"\bv?\d+(?:\.\d+){2,}(?:[-+][\w.]+)?\b")
CONST = re.compile(r"\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b")              # ENV_VAR, MAX_RETRY
SNAKE = re.compile(r"\b[a-z][a-z0-9]*_[a-z0-9_]+\b")
CAMEL = re.compile(r"\b[a-z]+[A-Z][A-Za-z0-9]*\b")
CALL = re.compile(r"\b[A-Za-z_][\w.]*\(\)")
QUOTED = re.compile(r"\"([^\"\n]{1,80})\"|“([^”\n]{1,80})”|«([^»\n]{1,80})»")

# Literals often touch non-Latin letters ("до2048байт", "флаг--force"). Python treats Cyrillic as \w,
# which would hide these literals, and a rewrite that adds a space would count as "added".
# So the \w and \b of these patterns match ASCII only.
for _name in ("URL", "PATH", "FILENAME", "FLAG", "ERROR_CODE", "VERSION", "CONST", "SNAKE", "CAMEL", "CALL"):
    globals()[_name] = re.compile(globals()[_name].pattern, re.ASCII)

# (kind, pattern, severity-if-missing). Order matters: wider patterns first.
LITERAL_KINDS = [
    ("code-block", FENCE_BLOCK, "error"),
    ("inline-code", INLINE_CODE, "error"),
    ("url", URL, "error"),
    ("version", VERSION, "error"),
    ("path", PATH, "error"),
    ("filename", FILENAME, "error"),
    ("flag", FLAG, "error"),
    ("call", CALL, "error"),
    ("error-code", ERROR_CODE, "error"),
    ("constant", CONST, "error"),
    ("identifier", SNAKE, "error"),
    ("identifier", CAMEL, "error"),
    ("quoted", QUOTED, "warn"),
]


def _norm_ws(s):
    return re.sub(r"\s+", " ", s).strip()


def extract_literals(text):
    """Return (Counter of (kind, literal), text with literals blanked out)."""
    found = Counter()
    for kind, pattern, _sev in LITERAL_KINDS:
        def take(m, kind=kind):
            if kind == "code-block":
                value = _norm_ws(m.group(2))
            elif kind == "inline-code":
                value = m.group(1).strip()
            elif kind == "quoted":
                value = next(g for g in m.groups() if g is not None).strip()
            else:
                value = m.group(0)
            if kind == "quoted":
                # Quoted prose stays in the text: its words still carry modals,
                # numbers and negation that later passes must count.
                found[(kind, value)] += 1
                return m.group(0)
            if value:
                found[(kind, value)] += 1
            return " ⟨…⟩ "  # visible placeholder; no later pass matches it
        text = pattern.sub(take, text)
    return found, text


# ---------------------------------------------------------------------------
# Numbers
# ---------------------------------------------------------------------------

# Russian number words in every case form. Each word counts on its own ("двадцать пять" is 20 and 5);
# both texts are split the same way, so the multisets still compare.
# "один" is also a pronoun and an article ("один из файлов"), so it only counts before a unit (see RU_ONE).
RU_WORDS = [
    (r"дв(?:а|е|ух|ум|умя|ое)", 2), (r"тр(?:и|ёх|ех|ём|ем|емя|ое)", 3),
    (r"четыр(?:е|ёх|ех|ём|ем|ьмя)", 4), (r"пят(?:ь|и|ью)", 5), (r"шест(?:ь|и|ью)", 6),
    (r"сем(?:ь|и|ью)", 7), (r"восем(?:ь|ью)|восьми", 8), (r"девят(?:ь|и|ью)", 9),
    (r"десят(?:ь|и|ью)", 10), (r"одиннадцат(?:ь|и|ью)", 11), (r"двенадцат(?:ь|и|ью)", 12),
    (r"тринадцат(?:ь|и|ью)", 13), (r"четырнадцат(?:ь|и|ью)", 14), (r"пятнадцат(?:ь|и|ью)", 15),
    (r"шестнадцат(?:ь|и|ью)", 16), (r"семнадцат(?:ь|и|ью)", 17), (r"восемнадцат(?:ь|и|ью)", 18),
    (r"девятнадцат(?:ь|и|ью)", 19), (r"двадцат(?:ь|и|ью)", 20), (r"тридцат(?:ь|и|ью)", 30),
    (r"сорок|сорока", 40), (r"пятьдесят|пятидесяти", 50), (r"шестьдесят|шестидесяти", 60),
    (r"семьдесят|семидесяти", 70), (r"восемьдесят|восьмидесяти", 80), (r"девяносто|девяноста", 90),
    (r"сто|ста", 100), (r"двести|двухсот", 200), (r"триста|трёхсот|трехсот", 300),
    (r"четыреста|четырёхсот|четырехсот", 400), (r"пятьсот|пятисот", 500),
    (r"шестьсот|шестисот", 600), (r"семьсот|семисот", 700), (r"восемьсот|восьмисот", 800),
    (r"девятьсот|девятисот", 900), (r"тысяч[аиу]?|тысячью", 1000), (r"дважды", 2), (r"трижды", 3),
]
RU_NUM = [(re.compile(r"\b(?:" + p + r")\b", re.I), v) for p, v in RU_WORDS]
RU_ONE = re.compile(
    r"\b(?:один|одна|одно|одну|одной|одного|одним)\b(?=\s+(?:секунд|минут|час|дн|недел|месяц|год|раз|"
    r"попыт|байт|запрос|повтор|символ)|\s*[.,;]|\s*$)|\bоднажды\b", re.I)

EN_WORDS = {
    "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
    "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90, "hundred": 100, "thousand": 1000,
    "twice": 2, "thrice": 3,
}
EN_NUM = re.compile(r"\b(" + "|".join(EN_WORDS) + r")\b", re.I)
EN_ONE = re.compile(
    r"\b(one|once)\b(?=\s+(?:second|minute|hour|day|week|month|year|time|retry|"
    r"attempt|byte|request|more|per)|(?:\s*[.,;]|\s*$))", re.I)
EN_ONE_LOOSE = re.compile(r"\bonce\b", re.I)

LIST_MARKER = re.compile(r"^[ \t]*(?:#{1,6}[ \t]+)?(?:\d+[.)]|[-*+])[ \t]+", re.M)   # list items and numbered headings ("## 2. Setup")
ORDINAL = re.compile(r"(?:\b[Ss]tep\s+\d+\b|\b\d+(?:st|nd|rd|th)\b|\b[Шш]аг\s+\d+|\b[Пп]ункт\s+\d+|\b[Ээ]тап\s+\d+|\b\d+-(?:й|я|е|го|му|м|ю|х|ми|ом|ым)(?![а-яё]))")
# Russian writes the decimal point as a comma ("0,5"); English uses a comma for thousands ("1,500").
ARABIC = re.compile(r"(?<![\w.])\d+(?:\.\d+)?[eE][+-]?\d+(?![\w])|(?<![\w.])\d{1,3}(?:,\d{3})+(?:\.\d+)?(?![\w])|(?<![\w.])\d+(?:[.,]\d+)?", re.ASCII)


def _fmt_num(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value)


def extract_numbers(text):
    """Return Counter of normalized numeric values plus a value->snippet map."""
    text = LIST_MARKER.sub(" ", text)
    text = ORDINAL.sub(" ", text)
    found, where = Counter(), {}

    def add(value, m, src):
        key = _fmt_num(value)
        found[key] += 1
        where.setdefault(key, _context(src, m.start(), m.end()))

    work = text
    for pattern, value in RU_NUM:
        def sub_ru(m, value=value):
            add(value, m, work)
            return " "
        work = pattern.sub(sub_ru, work)
    work = RU_ONE.sub(lambda m: (add(1, m, work), " ")[1], work)

    def sub_en(m):
        add(EN_WORDS[m.group(1).lower()], m, work)
        return " "
    work = EN_NUM.sub(sub_en, work)

    def sub_one(m):
        add(1, m, work)
        return " "
    work = EN_ONE.sub(sub_one, work)

    for m in ARABIC.finditer(work):
        raw = m.group(0)
        raw = raw.replace(",", "") if re.match(r"\d{1,3}(?:,\d{3})+(?!\d)", raw) else raw.replace(",", ".")
        add(float(raw), m, work)
    return found, where


# ---------------------------------------------------------------------------
# Lexical categories: modality, conditions, negation, scope.
# Patterns are matched longest-first and blanked as they match, so that
# "must not" is not also counted as "must", and "не следует" not also as "следует".
# ---------------------------------------------------------------------------

CATEGORIES = [
    # --- modality -----------------------------------------------------------
    # "had better not" / "лучше не" and "should not" / "не следует" stay in separate buckets:
    # in an agreement eval, readers took the first as "default: do not" and the second as "left to the reader".
    # Swapping one for the other gives a warning only.
    ("modal.not-recommend.soft", "warn", [
        r"\bhad\s+better\s+not\b", r"\bлучше\s+не\b", r"\bжелательно\s+не\b", r"\bстарайтесь\s+не\b",
        r"\bпо\s+возможности\s+не\b", r"\bизбегайте\b",
    ]),
    ("modal.not-recommend", "error", [
        r"\bshould\s+not\b", r"\bshouldn't\b", r"\bnot\s+recommended\b",
        r"\bне\s+следует\b", r"\bне\s+рекоменд\w+", r"\bне\s+стоит\b", r"\bнежелательно\b",
    ]),
    ("modal.prohibit", "error", [
        r"(?:^|(?<=[.!?:]\s)|(?<=\n))(?:Do\s+not|Don't|Never)\b",
        r"\b(?:must|shall)\s+not\b", r"\b(?:mustn't|shan't)\b", r"\bis\s+not\s+allowed\b",
        r"\bmay\s+not\b", r"\bis\s+(?:forbidden|prohibited)\b",
        r"\bнельзя\b", r"\bзапрещ\w+", r"\bне\s+долж(?:ен|на|но|ны)\b", r"\bне\s+допуска\w+", r"\bнедопустимо\b",
        r"\bне\s+допустимо\b", r"\bне\s+разрешается\b", r"\bне\s+разрешено\b", r"\bни\s+в\s+коем\s+случае\b",
        # Polite negative imperative: "не используйте". "ите" only at the start of a sentence: "вы не видите" is a statement.
        r"\bне\s+\w+(?:йте|ьте)\b", r"(?:^|(?<=[.!?:]\s)|(?<=\n))Не\s+\w+ите\b",
    ]),
    ("modal.not-required", "error", [
        r"\b(?:need|needs)\s+not\b", r"\bdo(?:es)?\s+not\s+(?:need|have)\s+to\b",
        r"\bnot\s+required\b", r"\bне\s+(?:нужно|надо|требуется|требуются|требует|требуют|обязательно)\b", r"\bнеобязательно\b",
        r"\bне\s+обязан\w*", r"\bнет\s+(?:необходимости|нужды|надобности)\b",
    ]),
    ("modal.possibility", "error", [
        r"\b(?:may|might|could|must)\s+have\b", r"\bmight\b", r"\bcould\b",
        r"\b(?:possibly|probably|likely|unlikely|perhaps|maybe)\b",
        r"\b(?:appears?|seems?)\s+to\b",
        r"\bвозможно\b", r"\bвозможн(?:ый|ая|ое|ые|ой|ую|ых|ым|ыми|ого|ому)\b", r"\bвероятно\b", r"\bвероятнее\s+всего\b", r"\bмаловероятно\b", r"\bнаверн(?:ое|о)\b",
        r"\bпо-видимому\b", r"\bвидимо\b", r"\bкажется\b", r"\bпохоже\b", r"\bпредположительно\b",
        r"\bскорее\s+всего\b", r"\bне\s+исключено\b",
        r"\bкак\s+правило\b", r"\bобычно\b", r"\bзачастую\b", r"\bчаще\s+всего\b", r"\bв\s+большинстве\s+случаев\b",
    ]),
    ("modal.approx", "error", [
        r"\b(?:about|approximately|around|roughly|nearly|almost)\b(?=\s*[~\d])",
        r"~\s*(?=\d)", r"\b(?:примерно|приблизительно|ориентировочно)\b",
        r"\b(?:около|порядка|почти|где-то)\b(?=\s*(?:[~\d]|(?:" + "|".join(p for p, _ in RU_WORDS) + r")\b))",
    ]),
    ("modal.require", "error", [
        r"\bmust\b", r"\bshall\b", r"\b(?:is|are)\s+required\s+to\b", r"\bhave\s+to\b",
        r"\bhas\s+to\b", r"\bneeds?\s+to\b",
        r"\bдолж(?:ен|на|но|ны)\b", r"\bобязан(?:а|о|ы)?\b", r"\bнеобходим(?:о|а|ы|ый|ое|ая|ые)?\b",
        r"\bнужно\b", r"\bнадо\b", r"\bтребу(?:ется|ются|ет|ют)\b",
        # "обязательно должен" and "должен обязательно" are one requirement, not two.
        r"(?<!должен\s)(?<!должна\s)(?<!должно\s)(?<!должны\s)\bобязательно\b(?!\s+долж(?:ен|на|но|ны)\b)",
    ]),
    ("modal.recommend", "warn", [
        r"\bshould\b", r"\b(?:is\s+)?recommended\b", r"\bought\s+to\b",
        r"\bследует\b", r"\bрекоменд\w+", r"\bсоветуем\b", r"\bжелательно\b", r"\bцелесообразно\b",
        r"\bпредпочтительно\b",
    ]),
    # "may" and "может" are permission, possibility or ability: ambiguous, so Pass 2 decides.
    ("modal.may", "warn", [r"\bmay\b", r"\b(?:может|могут|можете)\b"]),
    ("modal.permit", "warn", [
        r"\b(?:is|are)\s+allowed\s+to\b", r"\bcan\b", r"\boptional(?:ly)?\b",
        r"\bможно\b", r"\bразрешен\w*", r"\bразрешается\b", r"\bдопускается\b", r"\bдопустимо\b",
        r"\bопциональн\w+", r"\bнеобязательн(?:ый|ая|ое|ые|ого|ому|ым|ых|ой)\b", r"\bпо\s+желанию\b", r"\bвправе\b",
    ]),
    ("modal.ability", "warn", [
        r"\bспособ(?:ен|на|но|ны)\b", r"\bв\s+состоянии\b", r"\bудаётся\b", r"\bудается\b", r"\bудалось\b",
        r"\bсмо(?:жет|жете|гут)\b",
    ]),
    # --- conditions and exceptions ------------------------------------------
    ("condition", "error", [
        r"\bif\b", r"\bunless\b", r"\bwhen(?:ever)?\b", r"\buntil\b",
        r"\botherwise\b", r"\bexcept\b", r"\bprovided\s+that\b", r"\bin\s+case\b",
        r"\bbefore\b", r"\bafter\b",
        r"\bесли\b", r"\bкогда\b", r"\bпока\b", r"\bиначе\b",
        r"\bкроме\b", r"\bза\s+исключением\b", r"\bисключая\b", r"\bв\s+противном\s+случае\b",
        r"\bпри\s+условии\b", r"\bв\s+случае\b", r"\bкак\s+только\b", r"\bразве\s+что\b",
        r"\bпрежде\s+чем\b", r"\bдо\s+тех\s+пор\b", r"\bперед\b", r"\bпосле\b",
    ]),
    # --- scope and quantifiers ----------------------------------------------
    ("scope.limit", "error", [
        r"\bat\s+(?:least|most)\b", r"\bno\s+(?:more|less|fewer)\s+than\b", r"\bup\s+to\b(?=\s*\d)",
        r"\b(?:more|less|fewer)\s+than\b", r"\bonly\b",
        r"\bне\s+(?:более|менее|больше|меньше|выше|ниже|дольше|чаще|реже|позднее|раньше|превыша\w+)\b",
        r"\b(?:максимум|минимум|самое\s+большее|по\s+меньшей\s+мере|как\s+минимум|как\s+максимум)\b",
        r"\b(?:более|менее|свыше|выше|ниже|больше|меньше)\b(?=\s*\d)", r"\bпревыша\w+",
        r"(?<=[\d%])\s+и\s+(?:более|менее|выше|ниже|больше|меньше)\b",
        r"\b(?:только|лишь|исключительно)\b", r"[≥≤]",
        r">=|<=", r"(?<=[\w)%])[ \t]*(?<![-=<>])[<>](?![-=<>])(?=[ \t]*[\w(.\-])",   # < > only between operands
    ]),
    # --- negation (counted after the modal negations and "не менее/не более" are consumed) ---
    ("negation", "warn", [
        r"\bnot\b", r"\bn't\b", r"\bnever\b", r"\bno\b", r"\bnone\b", r"\bnothing\b",
        r"\bneither\b", r"\bnor\b", r"\bwithout\b", r"\bcannot\b",
        r"\bне\b", r"\bни\b", r"\bнет\b", r"\bбез\b", r"\bникогда\b", r"\bникто\b", r"\bничто\b", r"\bничего\b",
        r"\bнигде\b", r"\bникак\b", r"\bневозможно\b",
    ]),
    ("scope", "warn", [
        r"\b(?:all|every|each|any|always|some|both|either)\b",
        r"\b(?:все|всё|весь|вся|всех|всем|всеми)\b", r"\bкажд\w+", r"\bлюб(?:ой|ая|ое|ые|ого|ому|ым|ых|ую|ыми|ом)\b",
        r"\bвсегда\b", r"\bиногда\b", r"\bнекотор\w+", r"\b(?:оба|обе|обоих)\b", r"\bчасть\b",
    ]),
]

GROWTH_IS_ERROR = {"modal.require", "modal.prohibit"}

# Threshold directions. scope.limit counts bounds together, so "p < 0.05" -> "p > 0.05" (same total) passed silently.
# Symbols and words share four buckets (>= <= > <), so a rewrite that turns "90% и более" into "≥ 90%" changes nothing,
# while "не более 200" -> "более 200", "at least 3" -> "at most 3" and "p < 0.05" -> "p > 0.05" each move a count between buckets.
# Longer phrases come first and are blanked as they match ("не более" before "более").
_THRESHOLDS = [
    ("≥", re.compile(r"не\s+(?:менее|меньше|ниже)\b|как\s+минимум|\bминимум\b|по\s+меньшей\s+мере|(?<=[\d%])\s+и\s+(?:более|выше|больше)\b|\bat\s+least\b|\bno\s+(?:less|fewer)\s+than\b|\b(?:greater|more)\s+than\s+or\s+equal\s+to\b|>=|≥", re.I)),
    ("≤", re.compile(r"не\s+(?:более|больше|выше|превыша\w+)\b|как\s+максимум|\bмаксимум\b|самое\s+большее|(?<=[\d%])\s+и\s+(?:менее|ниже|меньше)\b|\bat\s+most\b|\bno\s+more\s+than\b|\bup\s+to\b(?=\s*\d)|<=|≤", re.I)),
    (">", re.compile(r"\b(?:более|свыше|выше|больше)\b(?=\s*\d)|\bпревыша\w+|\b(?:more|greater|higher|larger)\s+than\b|\bexceed(?:s|ed)?\b|(?<=[\w)%])[ \t]*(?<![-=<>])>(?![-=<>])(?=[ \t]*[\w(.\-])", re.I)),
    ("<", re.compile(r"\b(?:менее|ниже|меньше)\b(?=\s*\d)|\b(?:less|fewer|lower|smaller)\s+than\b|(?<=[\w)%])[ \t]*(?<![-=<>])<(?![-=<>])(?=[ \t]*[\w(.\-])", re.I)),
]
_PLACEHOLDER = re.compile(r"<[^<>\s]{1,30}>")      # <домен>, <prefix>: placeholders and tags, not comparisons


def threshold_counts(text):
    text = _PLACEHOLDER.sub(" ", text)
    c = Counter()
    for sym, pat in _THRESHOLDS:
        text, n = pat.subn(lambda m: " " * len(m.group(0)), text)
        if n:
            c[sym] += n
    return c

# Words that make a claim stronger than a hedge or a plain statement. A rewrite that adds them has changed the claim.
# Unambiguous claim-strengtheners: more of them in the rewrite is an error.
STRENGTH = re.compile(
    r"\b(?:proved?|proves|proven|proof|demonstrates?|definitely|certainly|undoubtedly|guarantees?|guaranteed)\b"
    r"|\b(?:доказ\w+|гарант\w+|несомненно|безусловно|определённо|определенно|демонстрир\w+|непременно)\b",
    re.I)
# Words that often strengthen a claim but have harmless readings ("очевидно" can also mean "apparently").
# More of them is a warning, never an error.
STRENGTH_SOFT = re.compile(
    r"\b(?:clearly|obviously|always|entirely|completely|fully)\b"
    r"|\b(?:очевидно|ясно|всегда|полностью|абсолютно|целиком|точно)\b",
    re.I)


_COMPILED = [
    (name, sev, re.compile("|".join(f"(?:{p})" for p in pats), re.I))
    for name, sev, pats in CATEGORIES
]


def extract_categories(text):
    """Return {category: (count, [snippets])}."""
    out = {}
    work = _PLACEHOLDER.sub(lambda m: " " * len(m.group(0)), text)   # <домен>, <prefix>: placeholders, not operators
    for name, _sev, pattern in _COMPILED:
        hits = []

        def take(m):
            hits.append(_context(text, m.start(), m.end()))  # offsets match: blanks keep length
            return "\u2063" * len(m.group(0))  # keep offsets stable for context
        work = pattern.sub(take, work)
        out[name] = (len(hits), hits)
    return out


def _context(text, start, end, width=14):
    left = text[max(0, start - width):start]
    right = text[end:end + width]
    snippet = (left + "[" + text[start:end] + "]" + right)
    snippet = snippet.replace("\u2063", "").replace("\n", " ")
    return re.sub(r"\s+", " ", snippet).strip()


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------

MESSAGES = {
    "modal.prohibit": "Prohibition count changed. A lost 'must not'/'нельзя' turns a ban into silence.",
    "modal.not-recommend": "'should not'/'не следует' count changed. If it replaced 'лучше не'/'желательно не', the reading changed (see the .soft finding).",
    "modal.not-recommend.soft": "'had better not'/'лучше не' count changed. Readers take these as 'default: do not', but 'should not'/'не следует' as 'left to the reader'. If one replaced the other, state the default action.",
    "modal.not-required": "'need not'/'не нужно' count changed.",
    "modal.possibility": "Hedge count changed. A dropped 'may have'/'возможно' promotes a guess to a fact.",
    "modal.approx": "Approximation marker changed. 'about 5 s' -> '5 s' or 'около 5 с' -> '5 с' claims precision the source did not have.",
    "modal.require": "Requirement count changed. Check for MUST<->SHOULD drift (must/должен vs should/следует).",
    "modal.recommend": "Recommendation count changed. Check it was not promoted to a requirement or dropped.",
    "modal.may": "'may'/'может' count changed. It means permission, possibility or ability. Check which one moved.",
    "modal.permit": "Permission count changed.",
    "modal.ability": "Ability (способен/в состоянии) count changed.",
    "condition": "Condition/exception/sequence markers changed. A dropped 'unless'/'кроме' widens the instruction.",
    "negation": "Negation count changed. Re-read every negated clause: polarity flips are the costliest error.",
    "scope.limit": "Bound or limit changed (at most/only/не менее/не более/только). A lost bound turns a limit into an exact value or removes it.",
    "scope": "Quantifier changed (all/every/some/все/каждый/некоторые).",
}

# ---------------------------------------------------------------------------
# Comparison direction: "A is better than B" -> "B is better than A" keeps every count, operator and number.
# Each comparison is reduced to a (winner, loser) pair of operand strings and the pairs are compared.
# Operand extraction is heuristic (a short span next to the marker), so matching is fuzzy; the check flags, a person decides.
# ---------------------------------------------------------------------------

_UP_EN = r"(?:better|greater|higher|larger|bigger|faster|stronger|longer|more\s+\w+|superior|safer|cheaper)"
_DOWN_EN = r"(?:worse|lower|smaller|slower|weaker|shorter|fewer|less\s+\w+|inferior)"
_EN_THAN = re.compile(r"(?P<a>[^.;:\n]{1,80}?)\s+(?:(?:is|are|was|were|be|being)\s+)?(?:much\s+|far\s+|slightly\s+|significantly\s+|clearly\s+)?(?P<rel>" + _UP_EN + "|" + _DOWN_EN + r")\s+than\s+(?P<b>[^.;:,\n]{1,60})", re.I)
_EN_VERB = re.compile(r"(?P<a>[^.;:\n]{1,60}?)\s+(?P<rel>outperforms?|beats?|surpasses|outperformed|beat|surpassed|underperforms?|trails?|lags?|underperformed|trailed|lagged)(?:\s+behind)?\s+(?P<b>[^.;:,\n]{1,60})", re.I)
_RU_UP = r"(?:лучше|больше|выше|быстрее|сильнее|длиннее|надёжнее|надежнее|безопаснее|дешевле|эффективнее|точнее|более\s+\w+)"
_RU_DOWN = r"(?:хуже|меньше|ниже|медленнее|слабее|короче|менее\s+\w+)"
_RU_ADV = r"(?:(?:намного|гораздо|значительно|заметно|немного|чуть)\s+)?"
# "A лучше, чем B": every comparative needs "чем" here.
_RU_THAN = re.compile(r"(?P<a>[^.;:\n]{1,80}?)\s+" + _RU_ADV + r"(?P<rel>" + _RU_UP + "|" + _RU_DOWN + r")\s*,?\s*чем\s+(?P<b>[^.;:,\n]{1,60})", re.I)
# "A лучше B" without "чем": only comparatives that cannot mean "more than 5" or "no longer".
_RU_DIRECT = re.compile(r"(?P<a>[^.;:\n]{1,60}?)\s+" + _RU_ADV + r"(?P<rel>лучше|хуже|быстрее|медленнее|сильнее|слабее|надёжнее|надежнее|безопаснее|дешевле|эффективнее|точнее)\s+(?!(?:чем|не)\b)(?P<b>[^.;:,\n]{1,60})", re.I)
_RU_VERB = re.compile(r"(?P<a>[^.;:\n]{1,60}?)\s+(?P<rel>превосходит|превосходят|опережает|опережают|обгоняет|обгоняют|уступает|уступают|проигрывает|проигрывают|отстаёт|отстает|отстают)(?:\s+от)?\s+(?P<b>[^.;:,\n]{1,60})", re.I)
_SYM = re.compile(r"(?P<a>[^\s<>=≤≥;,]{1,24})\s*(?P<rel>[<>≤≥]|<=|>=)\s*(?P<b>[^\s<>=≤≥;,]{1,24})")
_UP_WORDS = ("better","greater","higher","larger","bigger","faster","stronger","longer","more","superior","safer","cheaper","outperform","beat","surpass",
             "лучше","больше","выше","быстрее","сильнее","длиннее","надёжнее","надежнее","безопаснее","дешевле","эффективнее","точнее","более",
             "превосход","опереж","обгон",">","≥")
_STOP = re.compile(r"\b(?:the|a|an|of|in|on|with|that|this|our|its|their|это|этот|эта|эти|наш\w*|его|её|их)\b")   # lowercase only: "A" / "B" are usually labels, not articles


def _op_norm(s):
    raw = s.strip()
    m = re.search(r"(?:^|[\s(])([A-Za-z0-9А-Я])[\s)]*$", raw)      # a trailing label such as "method A" / "метод Б"
    label = m.group(1).lower() if m else ""
    s = _STOP.sub("", s)
    return re.sub(r"[^\w]", "", s.lower()) + (("#" + label) if label else "")


def _goes_up(rel):
    r = rel.lower().strip()
    return any(r.startswith(w) for w in _UP_WORDS)


def extract_comparisons(text):
    """Return a list of (winner, loser, snippet). Operands are short normalized strings."""
    out, seen = [], set()
    def add(a, b, up, snip):
        if re.match(r"\s*[-+]?\d", b):                  # numeric right side: a threshold, handled by compare.op
            return
        a, b = _op_norm(a)[-14:], _op_norm(b)[:14]
        if len(a) < 1 or len(b) < 1 or a == b:
            return
        w, l = (a, b) if up else (b, a)
        key = (w, l, snip[:20])
        if key not in seen:
            seen.add(key); out.append((w, l, snip))
    for pat in (_EN_THAN, _EN_VERB, _RU_THAN, _RU_DIRECT, _RU_VERB, _SYM):
        for m in pat.finditer(text):
            rel = m.group("rel")
            if pat is _RU_VERB:
                up = not rel.lower().startswith(("уступ", "проигр", "отста"))
            elif pat is _EN_VERB:
                up = rel.lower().rstrip("s") not in ("underperform", "trail", "lag", "underperformed", "trailed", "lagged")
            elif pat is _SYM:
                up = rel in (">", "≥", ">=")
            else:
                up = _goes_up(rel)
            add(m.group("a"), m.group("b"), up, m.group(0).strip())
    return out


def _same(x, y):
    from difflib import SequenceMatcher
    x, lx = (x.split("#") + [""])[:2]
    y, ly = (y.split("#") + [""])[:2]
    if lx and ly and lx != ly:
        return False                                   # "method A" vs "method B": different operands
    if x == y:
        return True
    short, long_ = (x, y) if len(x) <= len(y) else (y, x)
    if len(short) >= 4 and short in long_:
        return True
    if len(short) >= 4:
        m = SequenceMatcher(None, short, long_).find_longest_match(0, len(short), 0, len(long_))
        return m.size / len(short) >= 0.7              # long shared run, so light rewording still matches
    return False


def compare_direction(orig_text, new_text):
    co, cn = extract_comparisons(orig_text), extract_comparisons(new_text)
    findings = []
    matched_new = set()
    for w, l, snip in co:
        same = rev = False
        for j, (w2, l2, s2) in enumerate(cn):
            if _same(w, w2) and _same(l, l2):
                same = True; matched_new.add(j)
            elif _same(w, l2) and _same(l, w2):
                rev = True; matched_new.add(j)
        if rev and not same:
            findings.append({"severity": "error", "check": "compare.dir", "change": "reversed", "original": 1, "rewrite": 1,
                             "items": ["original: " + snip, "rewrite:  " + next(s2 for w2, l2, s2 in cn if _same(w, l2) and _same(l, w2))],
                             "message": "Who beats whom is reversed. Counts, operators and numbers can all match while the claim flips."})
        elif not same:
            findings.append({"severity": "warn", "check": "compare.dir", "change": "lost", "original": 1, "rewrite": 0,
                             "items": ["original: " + snip],
                             "message": "A comparison in the original has no counterpart in the rewrite (it may have been rephrased past the heuristic; read it)."})
    for j, (w2, l2, s2) in enumerate(cn):
        if j not in matched_new:
            findings.append({"severity": "warn", "check": "compare.dir", "change": "added", "original": 0, "rewrite": 1,
                             "items": ["rewrite:  " + s2], "message": "A comparison appears in the rewrite that the original does not state."})
    return findings



def compare(original, rewrite):
    findings = []

    lit_o, rest_o = extract_literals(original)
    lit_r, rest_r = extract_literals(rewrite)
    sev_of = {kind: sev for kind, _p, sev in LITERAL_KINDS}
    rewrite_flat = _norm_ws(rewrite)
    for (kind, value), n in sorted((lit_o - lit_r).items()):
        if kind != "code-block" and value in rewrite_flat:
            if kind == "inline-code":
                findings.append({
                    "severity": "warn", "check": "literal.inline-code", "change": "unformatted",
                    "original": n, "rewrite": lit_r.get((kind, value), 0), "items": [value],
                    "message": "Value survived but lost its code formatting. A reader may no longer copy it exactly.",
                })
            continue
        findings.append({
            "severity": sev_of[kind], "check": f"literal.{kind}", "change": "missing",
            "original": n, "rewrite": lit_r.get((kind, value), 0), "items": [value],
            "message": "Literal missing or altered. Code, paths, flags, identifiers and codes must survive verbatim.",
        })
    for (kind, value), n in sorted((lit_r - lit_o).items()):
        if value in _norm_ws(original):
            continue
        findings.append({
            "severity": "warn" if kind == "quoted" else "error", "check": f"literal.{kind}",
            "change": "added", "original": lit_o.get((kind, value), 0), "rewrite": n, "items": [value],
            "message": "Literal not present in the original. A rewrite must not add identifiers or values.",
        })

    num_o, where_o = extract_numbers(rest_o)
    num_r, where_r = extract_numbers(rest_r)
    missing = num_o - num_r
    added = num_r - num_o
    if missing:
        findings.append({
            "severity": "error", "check": "number", "change": "missing",
            "original": sum(num_o.values()), "rewrite": sum(num_r.values()),
            "items": [f"{k} ×{v}  ← {where_o[k]}" for k, v in sorted(missing.items())],
            "message": "Number missing from the rewrite (values are normalized: три == 3 == three).",
        })
    if added:
        findings.append({
            "severity": "error", "check": "number", "change": "added",
            "original": sum(num_o.values()), "rewrite": sum(num_r.values()),
            "items": [f"{k} ×{v}  ← {where_r[k]}" for k, v in sorted(added.items())],
            "message": "Number not in the original. A rewrite must not add values.",
        })

    cat_o = extract_categories(rest_o)
    cat_r = extract_categories(rest_r)
    sev_cat = {name: sev for name, sev, _ in CATEGORIES}
    for name, _sev, _pats in CATEGORIES:
        n_o, hits_o = cat_o[name]
        n_r, hits_r = cat_r[name]
        if n_o == n_r:
            continue
        # Losing a marker widens or hardens the claim, so a decrease carries
        # the category's severity. Splitting one sentence into several often
        # repeats a marker ("if ... or otherwise" -> two "If" sentences), so an
        # increase is a warning, except for obligations: a new MUST or MUST NOT
        # is a new instruction.
        decreased = n_r < n_o
        severity = sev_cat[name] if decreased or name in GROWTH_IS_ERROR else "warn"
        findings.append({
            "severity": severity, "check": name,
            "change": "decreased" if decreased else "increased",
            "original": n_o, "rewrite": n_r,
            "items": (["original: " + h for h in hits_o[:6]] + ["rewrite:  " + h for h in hits_r[:6]]),
            "message": MESSAGES[name],
        })

    findings.extend(compare_direction(rest_o, rest_r))

    th_o, th_r = threshold_counts(rest_o), threshold_counts(rest_r)
    n_o, n_r = sum(th_o.values()), sum(th_r.values())
    if th_o != th_r and n_r <= n_o:
        # Same total, different buckets = a flipped bound (error). Fewer thresholds = a lost bound (warning).
        # More thresholds in the rewrite is not reported here: scope.limit already warns about added bounds.
        flipped = n_o == n_r
        findings.append({
            "severity": "error" if flipped else "warn", "check": "compare.op", "change": "flipped" if flipped else "lost",
            "original": n_o, "rewrite": n_r,
            "items": [f"{k}: {th_o.get(k, 0)} → {th_r.get(k, 0)}" for k in ("≥", "≤", ">", "<") if th_o.get(k, 0) != th_r.get(k, 0)],
            "message": ("Threshold directions moved between buckets while the total stayed the same: a flipped bound "
                        "(не более ↔ более, at least ↔ at most, < ↔ >) reverses the claim. Words and symbols share a bucket, so 'и более' → ≥ is fine."
                        if flipped else
                        "A threshold in the original has no counterpart in the rewrite (words such as не менее/свыше/at most and symbols such as ≥ > count together). Check that no bound was dropped."),
        })
    st_o, st_r = len(STRENGTH.findall(rest_o)), len(STRENGTH.findall(rest_r))
    so_o, so_r = len(STRENGTH_SOFT.findall(rest_o)), len(STRENGTH_SOFT.findall(rest_r))
    if st_o != st_r or so_o != so_r:
        strong_up = st_r > st_o
        findings.append({
            "severity": "error" if strong_up else "warn", "check": "strength",
            "change": "increased" if (st_r + so_r) > (st_o + so_o) else "decreased",
            "original": st_o + so_o, "rewrite": st_r + so_r,
            "items": ["original: " + _context(rest_o, m.start(), m.end()) for m in list(STRENGTH.finditer(rest_o)) + list(STRENGTH_SOFT.finditer(rest_o))][:6]
                     + ["rewrite:  " + _context(rest_r, m.start(), m.end()) for m in list(STRENGTH.finditer(rest_r)) + list(STRENGTH_SOFT.finditer(rest_r))][:6],
            "message": ("A claim-strengthening word (proved, definitely, доказано, несомненно ...) was added. The rewrite claims more than the source."
                        if strong_up else
                        "Claim-strength words changed (always, всегда, полностью ...). These often strengthen a claim but have harmless readings: read the context."),
        })

    order = {"error": 0, "warn": 1}
    findings.sort(key=lambda f: (order[f["severity"]], f["check"]))
    return findings


def result_of(findings, strict=False):
    if any(f["severity"] == "error" for f in findings):
        return "FAIL"
    if findings:
        return "FAIL" if strict else "PASS WITH WARNINGS"
    return "PASS"


def render(findings):
    errors = sum(f["severity"] == "error" for f in findings)
    warns = len(findings) - errors
    lines = [f"fidelity: {errors} error(s), {warns} warning(s)"]
    for f in findings:
        lines.append(f"\n{f['severity'].upper():5} {f['check']}  {f['change']}  "
                     f"(original {f['original']} → rewrite {f['rewrite']})")
        lines.append(f"      {f['message']}")
        for item in f["items"]:
            lines.append(f"      · {item}")
    if not findings:
        lines.append("No mechanical differences found. This does not prove the meaning is unchanged.")
    lines.append(f"\nRESULT: {result_of(findings)}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------

SELFTEST = [
    # (name, original, rewrite, checks that must be errors, checks that must
    # not be errors). {"*"} as the last field means: no finding at all.
    ("identical text is clean",
     "If the job fails, retry 3 times. Do not use `--force`.",
     "If the job fails, retry 3 times. Do not use `--force`.", set(), {"*"}),
    ("identical Russian text is clean",
     "Если задание не выполнено, повторите 3 раза. Не используйте `--force`.",
     "Если задание не выполнено, повторите 3 раза. Не используйте `--force`.", set(), {"*"}),
    ("dropped hedge is an error (en)",
     "The request may have failed.", "The request failed.",
     {"modal.possibility"}, set()),
    ("dropped hedge is an error (ru)",
     "Запрос, возможно, не выполнился.", "Запрос не выполнился.", {"modal.possibility"}, set()),
    ("Russian number word equals digit",
     "Если время истекло, повторите три раза.", "Если время истекло, повторите 3 раза.", set(), {"number", "condition"}),
    ("dropped condition is an error (ru)",
     "Если время истекло, повторите 3 раза.", "Повторите 3 раза.", {"condition"}, {"number"}),
    ("dropped exception is an error (ru)",
     "Удалите кэш, кроме случаев, когда задание запущено.", "Удалите кэш.", {"condition"}, set()),
    ("splitting a sentence may repeat 'if' without an error",
     "If the job fails or otherwise stalls, page the owner.",
     "If the job fails, page the owner. If the job stalls, page the owner.", set(), {"condition"}),
    ("нельзя equals запрещено (both prohibit)",
     "Нельзя удалять журнал, пока идёт запись.", "Запрещено удалять журнал, пока идёт запись.", set(), {"modal.prohibit"}),
    ("dropped negative imperative is an error (ru)",
     "Не запускайте миграцию дважды.", "Запускайте миграцию дважды.", {"modal.prohibit"}, set()),
    ("'вы не видите' is not a prohibition",
     "Если вы не видите файл, обновите список.", "Если файла нет в списке, обновите список.", set(), {"modal.prohibit"}),
    ("лучше не -> не следует is a warning, not an error",
     "Лучше не перезаписывать файл.", "Не следует перезаписывать файл.", set(), {"modal.prohibit", "modal.not-recommend"}),
    ("dropped 'Do not' is an error",
     "Do not run the migration twice.", "Run the migration twice.", {"modal.prohibit"}, set()),
    ("'does not match' is not a prohibition",
     "The format does not match.", "The format is different.", set(), {"modal.prohibit"}),
    ("lost upper bound is an error",
     "Retry at most 3 times.", "Retry 3 times.", {"scope.limit"}, {"number"}),
    ("lost upper bound is an error (ru)",
     "Повторите не более 3 раз.", "Повторите 3 раза.", {"scope.limit"}, {"number"}),
    ("'while processing' is not a condition",
     "An error occurred while processing the request.", "The request failed.", set(), {"condition"}),
    ("flag glued to Cyrillic text",
     "Используйте флаг--force.", "Используйте флаг --force.", set(), {"literal.flag"}),
    ("dropped unless is an error",
     "Delete the cache unless the job is running.", "Delete the cache.", {"condition"}, set()),
    ("missing flag is an error",
     "Run `deploy --dry-run` first.", "Run deploy first.", {"literal.inline-code"}, set()),
    ("added number is an error",
     "Wait for the sync to finish.", "Wait 30 seconds for the sync to finish.", {"number"}, set()),
    ("MUST to SHOULD drift is an error (ru)",
     "Вызывающий код должен сначала получить токен.", "Вызывающему коду следует сначала получить токен.", {"modal.require"}, set()),
    ("dropped 'не нужно' is an error",
     "Запускать повторно не нужно.", "Запускайте повторно.", {"modal.not-required"}, set()),
    ("approximation removed is an error (ru)",
     "Тайм-аут составляет около 5 секунд.", "Тайм-аут составляет 5 секунд.", {"modal.approx"}, {"number"}),
    ("approximation before a number word is an error (ru)",
     "Копирование занимает около двух часов.", "Копирование занимает 2 часа.", {"modal.approx"}, {"number"}),
    ("added list numbering is not a number change",
     "Open the file, then read line 3.", "1. Open the file.\n2. Read line 3.", set(), {"number"}),
    ("English number word equals digit",
     "Retry twice, then wait ten seconds.", "Retry 2 times. Then wait 10 seconds.", set(), {"number"}),
    ("decimal comma equals decimal point",
     "Тайм-аут 0,5 секунды.", "Тайм-аут 0.5 секунды.", set(), {"number"}),
    ("an article 'один' is not a number",
     "Прочитайте один файл конфигурации.", "Прочитайте файл конфигурации.", set(), {"number"}),
    ("a step label is not a number change (ru)",
     "Шаг 3: откройте файл.", "Откройте файл.", set(), {"number"}),
    ("path survives as plain text",
     "Edit `config/app.yaml`.", "Edit config/app.yaml.", set(), {"literal.path"}),
    ("flipped comparison keeps the count but is an error",
     "The effect is significant when p < 0.05.", "The effect is significant when p > 0.05.", {"compare.op"}, set()),
    ("<= and ≤ are the same operator",
     "Use at most 3 retries when n <= 3.", "Use at most 3 retries when n ≤ 3.", set(), {"compare.op"}),
    ("arrows are not comparisons",
     "A -> B => C", "A to B to C", set(), {"compare.op"}),
    ("added strong word is an error (en)",
     "The result suggests the method helps.", "The result proves the method always helps.", {"strength"}, set()),
    ("added strong word is an error (ru)",
     "Результат показывает, что метод помогает.", "Результат доказывает, что метод помогает.", {"strength"}, set()),
    ("a lost strong word is only a warning",
     "The method always helps.", "The method helps.", set(), {"strength"}),
    ("an ambiguous strengthener only warns (ru)",
     "Этот параметр действует всегда.", "Этот параметр действует всегда и полностью.", set(), {"strength"}),
    ("scientific notation equals decimal",
     "The learning rate is 1e-3.", "The learning rate is 0.001.", set(), {"number"}),
    ("heading numbering is not a number change",
     "## Setup\n\nThe run took 30 seconds.", "## 2. Setup\n\nThe run took 30 seconds.", set(), {"number"}),
    ("reversed comparison is an error (en)",
     "Method A is better than method B.", "Method B is better than method A.", {"compare.dir"}, set()),
    ("same comparison, different words (en)",
     "Method A is better than method B.", "Method A outperforms method B.", set(), {"compare.dir"}),
    ("reversed comparison is an error (ru)",
     "Метод А лучше, чем метод Б.", "Метод Б лучше, чем метод А.", {"compare.dir"}, set()),
    ("лучше and превосходит agree",
     "Метод А лучше, чем метод Б.", "Метод А превосходит метод Б.", set(), {"compare.dir"}),
    ("превосходит reversed into уступает is an error",
     "Метод А превосходит метод Б.", "Метод А уступает методу Б.", {"compare.dir"}, set()),
    ("A хуже B equals B лучше A",
     "Метод А хуже, чем метод Б.", "Метод Б лучше, чем метод А.", set(), {"compare.dir"}),
    ("symbolic comparison flipped keeps the operator count",
     "Accuracy: A > B on all sets.", "Accuracy: B > A on all sets.", {"compare.dir"}, set()),
    ("'и более' and ≥ are one bucket",
     "Если загрузка 90% и более, очистите кэш.", "Если загрузка ≥ 90%, очистите кэш.", set(), {"compare.op"}),
    ("'свыше' and > are one bucket",
     "Если файлов свыше 1000, работа замедляется.", "Если файлов > 1000, работа замедляется.", set(), {"compare.op"}),
    ("'не более' and ≤ are one bucket",
     "Размер не более 200 МБ.", "Размер ≤ 200 МБ.", set(), {"compare.op"}),
    ("at most and no more than are one bucket",
     "Use at most 3 retries.", "Use no more than 3 retries.", set(), {"compare.op"}),
    ("не более -> более is a flipped bound",
     "Размер не более 200 МБ.", "Размер более 200 МБ.", {"compare.op"}, set()),
    ("не менее -> не более is a flipped bound",
     "Повторите не менее 3 раз.", "Повторите не более 3 раз.", {"compare.op"}, set()),
    ("at least -> at most is a flipped bound",
     "Retry at least 3 times.", "Retry at most 3 times.", {"compare.op"}, set()),
    ("placeholders like <домен> are not comparison operators",
     "Запустите скрипт и передайте <домен>.", "Запустите скрипт, передав <домен>.", set(), {"compare.op", "scope.limit"}),
    ("a Markdown blockquote > is not a comparison operator",
     "> Внимание: сначала сделайте копию.\nУдалите старый файл.", "Внимание: сначала сделайте копию.\nУдалите старый файл.", set(), {"compare.op", "scope.limit"}),
    ("a < between operands is still a bound",
     "The effect holds when p < 0.05.", "The effect holds.", {"scope.limit"}, set()),
    ("trailing period is not part of a path",
     "Edit config/app.yaml.", "Open and edit config/app.yaml.", set(), {"literal.path", "literal.filename"}),
    ("dropped 'как правило' is an error (ru)",
     "Как правило, индекс ускоряет запрос.", "Индекс ускоряет запрос.", {"modal.possibility"}, set()),
    ("'обязательно должен' is one requirement",
     "Параметр обязательно должен быть задан.", "Параметр должен быть задан.", set(), {"modal.require"}),
    ("'не менее трёх' keeps its bound (word number)",
     "Храните не менее трёх копий.", "Храните не менее 3 копий.", set(), {"scope.limit", "compare.op"}),
    ("dropped 'не менее трёх' is an error (word number)",
     "Храните не менее трёх копий.", "Храните копии.", {"scope.limit"}, set()),
    ("'только если' -> 'если' loses the limit (ru)",
     "Доступ открыт только если задание запущено.", "Доступ открыт, если задание запущено.", {"scope.limit"}, set()),
    ("'не требует' equals 'не нужно'",
     "Приложение не требует перезапуска.", "Перезапуск не нужно делать.", set(), {"modal.require"}),
]


def selftest():
    failed = 0
    for name, original, rewrite, must_have, must_not in SELFTEST:
        got = {f["check"] for f in compare(original, rewrite) if f["severity"] == "error"}
        got_all = {f["check"] for f in compare(original, rewrite)}
        ok = must_have <= got
        if "*" in must_not:
            ok = ok and not got_all
        else:
            ok = ok and not (must_not & got)
        if not ok:
            failed += 1
            print(f"FAIL  {name}\n      expected errors {sorted(must_have)}, "
                  f"forbidden {sorted(must_not)}\n      got {sorted(got_all)}")
            print("      " + render(compare(original, rewrite)).replace("\n", "\n      "))
        else:
            print(f"ok    {name}")
    # Real before/after pairs: the error set of each pair must stay as recorded.
    total = len(SELFTEST)
    pairs = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples", "asd-ste100-ru-pairs.tsv")
    if os.path.exists(pairs):
        for line in open(pairs, encoding="utf-8"):
            if line.startswith("#") or not line.strip():
                continue
            expected, original, rewrite = line.rstrip("\n").split("\t")
            got = sorted({f["check"] for f in compare(original.replace("\\n", "\n"), rewrite.replace("\\n", "\n")) if f["severity"] == "error"})
            total += 1
            if (",".join(got) or "-") != expected:
                failed += 1
                print(f"FAIL  real pair {original[:40]!r}: expected {expected}, got {got}")
    # A soft recommendation swapped for a plain one must give a warning: it must not pass silently.
    swap = {(f["severity"], f["check"]) for f in compare("Лучше не перезаписывать файл.", "Не следует перезаписывать файл.")}
    total += 1
    # RESULT line and severity mapping
    rr = result_of(compare("The result suggests it helps.", "The result proves it helps."))
    if rr != "FAIL":
        failed += 1
        print("FAIL  strengthened claim must give RESULT: FAIL, got", rr)
    total += 1
    if ("warn", "modal.not-recommend.soft") in swap:
        print("ok    лучше не -> не следует produces a warning")
    else:
        failed += 1
        print("FAIL  лучше не -> не следует produced no soft-recommend warning:", sorted(swap))
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


def _read(path):
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("original", nargs="?")
    ap.add_argument("rewrite", nargs="?")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--strict", action="store_true", help="warnings also fail the run")
    ap.add_argument("--ignore", default="", help="comma-separated check names to skip (prefix match)")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()
    if not args.original or not args.rewrite:
        ap.print_usage(sys.stderr)
        return 2
    if args.original == "-" and args.rewrite == "-":
        print("Only one of ORIGINAL/REWRITE can be stdin.", file=sys.stderr)
        return 2

    findings = compare(_read(args.original), _read(args.rewrite))
    ignore = [s.strip() for s in args.ignore.split(",") if s.strip()]
    findings = [f for f in findings if not any(f["check"].startswith(i) for i in ignore)]

    if args.json:
        print(json.dumps({"result": result_of(findings, args.strict), "findings": findings}, ensure_ascii=False, indent=2))
    else:
        print(render(findings))
    failing = [f for f in findings if f["severity"] == "error" or args.strict]
    return 1 if failing else 0


if __name__ == "__main__":
    sys.exit(main())
