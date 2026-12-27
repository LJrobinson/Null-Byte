"""Null Byte language rules. See the pinned reference identifiers below."""
import unicodedata as ud
from collections import defaultdict

# Git blobs from googlefonts/glyphsets. Names use the production alias for
# idotaccent. A second glyph ID keeps the original two-pip i in running text.
REFERENCE = {
    "stub": "f04ffb0efa4311a3a3ed9e73a0e32c14d4c044ee",
    "names": "f910c8e3e0bebd228e3ce8ddb147d94317f86768",
    "production_names": "f2523a4f9c249652462db866e669209e90dd633c",
}
ROLES = {".notdef": ".notdef", "caroncomb.alt": "caroncomb.alt",
         "idotaccent": "i.loclTRK", "periodcentered.loclCAT": "periodcentered.loclCAT",
         "periodcentered.loclCAT.case": "periodcentered.loclCAT.case"}
TURKIC = ("AZE", "CRT", "KAZ", "TAT", "TRK")
LANGUAGES = (*TURKIC, "ROM", "MOL", "CAT")
ALT_CARON = "caroncomb.alt"
LOCAL = {"i.loclTRK": "16", "periodcentered.loclCAT": "13456",
         "periodcentered.loclCAT.case": "123456"}

def localized_features(name):
    rules = ["feature locl {", "  script latn;"]
    for lang in TURKIC:
        rules.extend([f"  language {lang};", "  sub i by i.loclTRK;"])
    for lang in ("ROM", "MOL"):
        rules.append(f"  language {lang};")
        for source, target in zip("Şş", "Șș"):
            rules.append(f"  sub {name(ord(source))} by {name(ord(target))};")
    rules.extend(["  language CAT;",
        "  sub l periodcentered' l by periodcentered.loclCAT;",
        "  sub L periodcentered' L by periodcentered.loclCAT.case;",
        "} locl;", "feature case {",
        "  sub periodcentered.loclCAT by periodcentered.loclCAT.case;",
        "} case;"])
    return rules

def canonical_pairs(records):
    """Equivalent base+mark representations when a lower-class mark follows
    an accented letter. Recompose only when the intermediate exists in cmap.
    Never change an isolated character or reorder equal combining classes.
    """
    combining = [chr(cp) for cp, r in records.items() if r["kind"] == "mark"]
    for cp, entry in records.items():
        if "decomposition" not in entry:
            continue
        base, above = ud.normalize("NFD", chr(cp))
        for below in combining:
            if ud.combining(below) >= ud.combining(above):
                continue
            replacement = ud.normalize("NFC", base + below)
            if len(replacement) != 1 or ord(replacement) not in records:
                continue
            assert ud.normalize("NFD", chr(cp)+below) == ud.normalize("NFD", replacement+above)
            yield chr(cp), below, replacement, above

def canonical_features(records, name):
    # Core Text sometimes keeps the precomposed top mark, whereas HarfBuzz
    # composes the lower mark first. Replace both glyph IDs in one context.
    groups = defaultdict(list)
    for a, b, c, d in canonical_pairs(records):
        groups[b,d].append((name(ord(a)), name(ord(c))))
    defs, rules = [], []
    for i, ((source, target), pairs) in enumerate(sorted(groups.items())):
        before, after = ("["+" ".join(group)+"]" for group in zip(*pairs))
        mark = name(ord(source))
        defs += [f"lookup Base{i} {{ sub {before} by {after}; }} Base{i};",
                 f"lookup Accent{i} {{ sub {mark} by {name(ord(target))}; }} Accent{i};"]
        rules.append(f"  sub {before}' lookup Base{i} {mark}' lookup Accent{i};")
    return defs, ["lookup CanonicalPairs {", *rules, "} CanonicalPairs;"]
