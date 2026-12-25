"""Compare Arabic names written with different spellings.

How it works:
1. Split a name into parts and separate prefixes such as "Abdel", "Ben" and "El".
2. Turn each part into a short list of sounds, so "Rachid" and "Rashid" agree.
3. Count the differences. Some differences cost less than others:
   a changed vowel is cheap, a changed consonant is expensive.
4. Combine the parts into one score from 0 to 1, with reasons.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import permutations

THRESHOLD = 0.85  # at or above this score, the pair is flagged for a person to check

VOWELS = set("aeiu")
ARABIC = re.compile(r"[\u0621-\u064A]")

# Sound symbols: S = ch/sh, X = kh, G = gh. Other symbols are ordinary letters.
ARABIC_SOUNDS = {
    "ا": "a", "أ": "a", "آ": "a", "إ": "i", "ى": "a", "ة": "a",
    "ب": "b", "ت": "t", "ث": "t", "ج": "j", "ح": "h", "خ": "X",
    "د": "d", "ذ": "d", "ر": "r", "ز": "z", "س": "s", "ش": "S",
    "ص": "s", "ض": "d", "ط": "t", "ظ": "d", "ع": "", "غ": "G",
    "ف": "f", "ق": "k", "ك": "k", "ل": "l", "م": "m", "ن": "n",
    "ه": "h", "ؤ": "u", "ئ": "i", "ء": "",
}

# Pairs of sounds that are often written for each other, with a lower cost.
CLOSE_SOUNDS = {
    frozenset("ae"): 0.1, frozenset("ei"): 0.15, frozenset("uw"): 0.1,
    frozenset("iy"): 0.1, frozenset("ey"): 0.2, frozenset("eu"): 0.4,
    frozenset("kg"): 0.3, frozenset("jg"): 0.3, frozenset("Gg"): 0.2,
    frozenset("Xk"): 0.4, frozenset("dz"): 0.5,
}


@dataclass(frozen=True)
class Part:
    text: str            # the part as written
    prefix: str          # "abd", "ben", "abu" or ""
    article: bool        # written with El/Al
    sounds: tuple        # sounds without prefix or article
    arabic: bool         # written in Arabic script
    whole: tuple = ()    # sounds if a joined "El"/"Al" is really part of the name


@dataclass
class Result:
    score: float
    match: bool
    reasons: list = field(default_factory=list)


# ---------- 1 and 2: names to sounds ----------

def _strip_accents(text):
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c))


def latin_sounds(word):
    w = word
    for old, new in (("7", "h"), ("9", "k"), ("3", "")):  # chat spelling
        w = w.replace(old, new)
    w = w.replace("x", "ks")
    for pattern, new in (
        (r"ch|sh", "S"), (r"kh", "X"), (r"gh|rh", "G"), (r"dh", "d"),
        (r"th", "t"), (r"ph", "f"), (r"dj", "j"), (r"gu(?=[ei])", "g"),
        (r"[qc]", "k"),
        (r"ah$|ae$", "a"),
        (r"ou(?=[aei])", "w"), (r"ou|oo|o", "u"),
        (r"ai|ay|ei|ey|ee|ae", "i"), (r"y(?![aeu])", "i"),
    ):
        w = re.sub(pattern, new, w)
    w = re.sub(r"(.)\1+", r"\1", w)               # double letters
    w = re.sub(r"(?<=[^aeiu])e$", "", w)          # silent French e: Amine
    return tuple(w)


def arabic_sounds(word):
    out = []
    for i, c in enumerate(word):
        before = out[-1] if out else ""
        after = word[i + 1] if i + 1 < len(word) else ""
        if c == "و":
            out.append("w" if not out or before in VOWELS or after in ("ا", "ي") else "u")
        elif c == "ي":
            out.append("y" if not out or after == "ا" else "i")
        elif ARABIC_SOUNDS.get(c):
            out.append(ARABIC_SOUNDS[c])
    return tuple(s for i, s in enumerate(out) if i == 0 or s != out[i - 1])


def _latin_part(prefix, article, root, text):
    whole = ()
    if not prefix and not article:
        m = re.match(r"^(?:el|al)(?=.{4,}$)", root)
        if m:
            whole = latin_sounds(root)
            root, article = root[2:], True
    return Part(text, prefix, article, latin_sounds(root), False, whole)


def parse(name):
    """Split a full name into parts."""
    name = unicodedata.normalize("NFC", name).lower()
    if ARABIC.search(name):
        return _parse_arabic(name)
    name = re.sub(r"['’`ʿʾ]", "", _strip_accents(name))
    words = re.findall(r"[a-z0-9]+", name)
    parts, i = [], 0
    while i < len(words):
        start, w = i, words[i]
        prefix, article = "", False
        more = i + 1 < len(words)
        if w in ("abd", "abdel", "abdul", "abdal") and more:
            prefix, i = "abd", i + 1
            if w == "abd" and words[i] in ("el", "al", "ul") and i + 1 < len(words):
                i += 1
        elif w in ("ben", "bin", "ibn") and more:
            prefix, i = "ben", i + 1
        elif w in ("abou", "abu") and more:
            prefix, i = "abu", i + 1
        if words[i] in ("el", "al") and i + 1 < len(words):
            article, i = True, i + 1
        root = words[i]
        if not prefix:
            prefix, root = _split_joined(root)
        text = " ".join(words[start:i + 1])
        parts.append(_latin_part(prefix, article, root, text))
        i += 1
    return parts


def _split_joined(word):
    if re.match(r"^abd[aeu]l+ah$", word):
        return "abd", "lah"
    # "Abderrahmane" is "Abd al-Rahman": the l becomes the next letter.
    m = re.match(r"^abd[aeu]([rsnztd])\1(.+)$", word)
    if m:
        return "abd", m.group(1) + m.group(2)
    m = re.match(r"^abd[aeu]l(.{3,})$", word) or re.match(r"^abde(s.{3,})$", word)
    if m:
        return "abd", m.group(1)
    m = re.match(r"^ben(.{3,})$", word)
    if m:
        return "ben", m.group(1)
    return "", word


def _parse_arabic(name):
    words = re.findall(r"[\u0621-\u064A]+", name)
    parts, i = [], 0
    while i < len(words):
        start, prefix, article, root = i, "", False, words[i]
        if root in ("عبد", "بن", "ابن", "أبو", "ابو") and i + 1 < len(words):
            prefix = {"عبد": "abd", "بن": "ben", "ابن": "ben"}.get(root, "abu")
            i += 1
            root = words[i]
        elif root.startswith("عبدال"):
            prefix, root = "abd", root[3:]
        elif root.startswith("بن") and len(root) >= 5:
            prefix, root = "ben", root[2:]
        if root.startswith("ال") and len(root) > 3:
            root, article = root[2:], prefix != "abd"
        parts.append(Part(" ".join(words[start:i + 1]), prefix, article, arabic_sounds(root), True))
        i += 1
    return parts


# ---------- 3: counting differences ----------

def _weight(sound):
    return 0.5 if sound in VOWELS or sound in "wy" else 1.0


def _drop_cost(sounds, i, other_is_arabic):
    """Cost of a sound that is written in one name but not in the other."""
    s = sounds[i]
    if s in VOWELS:
        if i == len(sounds) - 1:
            return 1.0                      # Samir / Samira
        if other_is_arabic:
            return 0.1 if s in "ae" else 0.35  # Arabic script leaves out short vowels
        return 0.25 if s in "ae" else 0.5
    if s in "wy":
        return 0.8 if i == 0 else 0.3       # Yamine / Amine
    return 0.5 if s == "h" else 1.0


def _swap_cost(a, b):
    if a == b:
        return 0.0
    close = CLOSE_SOUNDS.get(frozenset((a, b)))
    if close is not None:
        return close
    return 0.7 if a in VOWELS and b in VOWELS else 1.0


@lru_cache(maxsize=50_000)
def sound_similarity(a, b, a_arabic=False, b_arabic=False):
    rows, cols = len(a) + 1, len(b) + 1
    d = [[0.0] * cols for _ in range(rows)]
    for i in range(1, rows):
        d[i][0] = d[i - 1][0] + _drop_cost(a, i - 1, b_arabic)
    for j in range(1, cols):
        d[0][j] = d[0][j - 1] + _drop_cost(b, j - 1, a_arabic)
    for i in range(1, rows):
        for j in range(1, cols):
            d[i][j] = min(
                d[i - 1][j] + _drop_cost(a, i - 1, b_arabic),
                d[i][j - 1] + _drop_cost(b, j - 1, a_arabic),
                d[i - 1][j - 1] + _swap_cost(a[i - 1], b[j - 1]),
            )
    longest = max(sum(map(_weight, a)), sum(map(_weight, b)), 1.0)
    return max(0.0, 1.0 - d[-1][-1] / longest)


def part_similarity(a, b):
    options = [(sound_similarity(a.sounds, b.sounds, a.arabic, b.arabic), a.article, b.article)]
    if a.whole:
        options.append((sound_similarity(a.whole, b.sounds, a.arabic, b.arabic), False, b.article))
    if b.whole:
        options.append((sound_similarity(a.sounds, b.whole, a.arabic, b.arabic), a.article, False))
    if a.whole and b.whole:
        options.append((sound_similarity(a.whole, b.whole), False, False))
    score = max(s - (0.03 if x != y else 0.0) for s, x, y in options)
    if a.prefix != b.prefix:
        score -= 0.4 if "abd" in (a.prefix, b.prefix) else 0.2
    return max(0.0, score)


# ---------- 4: the full name ----------

def _best_pairing(short, long):
    best = (-1.0, None)
    for order in permutations(range(len(long)), len(short)):
        scores = [part_similarity(s, long[j]) for s, j in zip(short, order)]
        total = 0.5 * sum(scores) / len(scores) + 0.5 * min(scores)
        if list(order) != sorted(order):
            total -= 0.02
        if total > best[0]:
            best = (total, order)
    return best


def compare(name_a, name_b, threshold=THRESHOLD):
    """Compare two names. Returns a score from 0 to 1, a yes/no flag and reasons."""
    a, b = parse(name_a)[:6], parse(name_b)[:6]
    if not a or not b:
        return Result(0.0, False, ["One of the names is empty or uses an unsupported script"])
    short, long = (a, b) if len(a) <= len(b) else (b, a)
    score, order = _best_pairing(short, long)
    missing = len(long) - len(short)
    if missing:
        score -= 0.05 * missing
        if len(short) == 1:
            score -= 0.15                   # one name against a full name is weak evidence
        joined = sound_similarity(
            sum((p.sounds for p in a), ()), sum((p.sounds for p in b), ()),
            a[0].arabic, b[0].arabic) - 0.02
        if joined >= 0.92 and joined > score:
            return Result(round(joined, 3), joined >= threshold, ["Same sounds, but the words are split differently"])
    score = round(max(0.0, score), 3)
    return Result(score, score >= threshold, _reasons(short, long, order, missing))


def _reasons(short, long, order, missing):
    reasons = []
    for s, j in zip(short, order):
        reasons += _part_reasons(s, long[j])
    if list(order) != sorted(order):
        reasons.append("The words are in a different order")
    if missing:
        reasons.append(f"{missing} extra word(s) in one name")
    return reasons or ["The spelling is the same"]


SPELLINGS = (
    ("ch", "sh", 'French "ch" and English "sh" are the same sound'),
    ("ou", "u", '"ou" and "u" are the same sound'),
    ("ou", "w", '"ou" and "w" are the same sound'),
    ("k", "q", '"k" and "q" can be the same Arabic letter'),
    ("c", "q", '"c" and "q" can be the same Arabic letter'),
    ("gh", "rh", '"gh" and "rh" are the same Arabic letter'),
    ("ph", "f", '"ph" and "f" are the same sound'),
)


def _part_reasons(a, b):
    label = f"{a.text} / {b.text}"
    if a.text == b.text:
        return []
    if part_similarity(a, b) < 0.75:
        return [f"{label}: these sound different"]
    found = []
    if a.arabic != b.arabic:
        found.append("Arabic script compared by sound")
    for x, y, why in SPELLINGS:
        for p, q in ((a.text, b.text), (b.text, a.text)):
            if x in p and x not in q and y in q:
                found.append(why)
                break
    if a.prefix != b.prefix:
        found.append("one has a prefix that the other does not")
    elif a.prefix and (" " in a.text) != (" " in b.text):
        found.append("the prefix can be joined or separate")
    if a.article != b.article and not (a.whole or b.whole):
        found.append('"El/Al" is often left out')
    if a.sounds != b.sounds and a.arabic == b.arabic:
        found.append("small difference in the sounds")
    return [f"{label}: {'; '.join(found) or 'same sounds, different letters'}"]
