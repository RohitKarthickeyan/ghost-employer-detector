"""Canonical normalization. CLAUDE.md section 5.

This is one of two implementations of the same logic. The other is shared.py in the
Foundry transforms repo, expressed in PySpark column expressions. They must produce
byte-identical keys: a drifting key returns nulls for everyone, and nulls look exactly
like "no petitions", which is the fraud signal. A drifting regex manufactures fraud.

Both are tested against the same fixture table. Do not edit one without the other.
"""
import re

# Deliberately excludes USA / US / INTERNATIONAL / GROUP: stripping them collapses
# "US Tech LLC" and "Tech LLC" into one key.
ENTITY_SUFFIX_RE = re.compile(
    r"\b(LLC|INC|INCORPORATED|CORP|CORPORATION|LTD|LIMITED|"
    r"CO|COMPANY|LP|LLP|PLLC|PC|PA)\b"
)

# Word boundaries are load bearing. Unanchored, STE matches WESTERN, UNIT matches
# UNITED, FL matches FLOWER MOUND.
SUITE_TOKEN_RE = re.compile(
    r"\b(STE|SUITE|FLOOR|FL|APT|UNIT|BLDG|BUILDING|RM|ROOM)\b|#"
)

# Bi-Weekly is 26, not 52. Missing it reads a $3,800 bi-weekly wage as $3,800/year,
# a guaranteed false positive.
WAGE_MULTIPLIER = {
    "Year": 1,
    "Hour": 2080,
    "Week": 52,
    "Bi-Weekly": 26,
    "Month": 12,
}


def employer_name_key(name):
    """Normalized join key. Returns "" for null/blank input, never None."""
    if name is None:
        return ""
    c = str(name).upper()
    c = c.replace("&", " AND ")
    c = re.sub(r"[.'`]", "", c)          # intra-word punctuation drops
    c = re.sub(r"[^A-Z0-9 ]", " ", c)    # other punctuation becomes a space
    c = re.sub(r"\s+", " ", c).strip()

    stripped = ENTITY_SUFFIX_RE.sub(" ", c)
    # Whitespace collapses AFTER suffix stripping. Otherwise "ACME INC SOLUTIONS"
    # leaves a double space and never matches "ACME SOLUTIONS".
    stripped = re.sub(r"\s+", " ", stripped).strip()

    return c if len(stripped) == 0 else stripped


def has_suite_token(address):
    """True when the address carries a suite/unit marker. Null-safe: returns False."""
    if address is None:
        return False
    return bool(SUITE_TOKEN_RE.search(str(address).upper()))


def annualize_wage(amount, unit):
    """Annualize a wage given its own unit column. Returns None when not resolvable.

    Unknown units return None rather than guessing, so they can be counted in QA.
    """
    if amount is None or unit is None:
        return None
    mult = WAGE_MULTIPLIER.get(str(unit).strip())
    if mult is None:
        return None
    try:
        return float(str(amount).replace(",", "").strip()) * mult
    except (ValueError, AttributeError):
        return None


def soc_base(soc):
    """Strip the O*NET detail suffix so LCA SOC codes join to BLS OEWS.

    LCA publishes O*NET-SOC ("15-1252.00"); BLS publishes base SOC ("15-1252").
    Joining them raw yields a 0.4 percent match rate. Several O*NET codes roll up to
    one SOC (15-1299.08 and 15-1299.09 both give 15-1299), which is correct: BLS only
    publishes at the 6-digit level.
    """
    if soc is None:
        return ""
    return str(soc).strip().split(".")[0]


def naics_sector(code):
    """Leading 2 characters of NAICS. Arrives 2 to 6 chars wide, inconsistently,
    and sometimes typed as int with leading zeros already eaten."""
    if code is None:
        return ""
    digits = re.sub(r"\D", "", str(code))
    return digits[:2] if len(digits) >= 2 else ""


def fein_last4(fein):
    """Last 4 digits of an FEIN. USCIS publishes only these 4, so this is the
    common denominator across LCA, USCIS and the Comptroller registry."""
    if fein is None:
        return ""
    digits = re.sub(r"\D", "", str(fein))
    return digits[-4:] if len(digits) >= 4 else ""
