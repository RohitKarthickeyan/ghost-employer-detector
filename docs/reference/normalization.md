# Normalization

**Trap 5: this must be byte-identical in three places** - LCA clean, USCIS clean, and the
registry scraper. One shared function, imported, never copied. A drifting key returns nulls
for everyone, and nulls look exactly like "no petitions," which is the fraud signal.

Written once in `prep/normalize.py` (plain Python) and mirrored in `shared.py` in the
transforms repo (PySpark). Both test against the same fixture table.

---

## Employer name key

```python
ENTITY_SUFFIX_RE = (
    r"\b(LLC|INC|INCORPORATED|CORP|CORPORATION|LTD|LIMITED|"
    r"CO|COMPANY|LP|LLP|PLLC|PC|PA)\b"
)
# Deliberately excludes USA / US / INTERNATIONAL / GROUP:
# stripping them collapses "US Tech LLC" and "Tech LLC" into one key.

def employer_name_key(col):
    c = F.upper(col)
    c = F.regexp_replace(c, r"&", " AND ")
    c = F.regexp_replace(c, r"[.'`]", "")          # intra-word punctuation drops
    c = F.regexp_replace(c, r"[^A-Z0-9 ]", " ")    # other punctuation -> space
    c = F.trim(F.regexp_replace(c, r"\s+", " "))
    stripped = F.trim(F.regexp_replace(
        F.regexp_replace(c, ENTITY_SUFFIX_RE, " "), r"\s+", " "))
    return F.when(F.length(stripped) == 0, c).otherwise(stripped)
```

**Whitespace must collapse after suffix stripping.** Otherwise "ACME INC SOLUTIONS" leaves a
double space and never matches "ACME SOLUTIONS".

The empty-result fallback matters: an entity named only by a suffix, such as "CO LLC", would
otherwise normalize to nothing.

---

## Address

```python
SUITE_TOKEN_RE = r"\b(STE|SUITE|FLOOR|FL|APT|UNIT|BLDG|BUILDING|RM|ROOM)\b|#"
```

Word boundaries are not optional. See trap 7.

---

## SOC

`soc_base()` strips from the first `.` onward. LCA publishes O\*NET-SOC (`15-1252.00`), BLS
publishes base SOC (`15-1252`). Raw join is 0.38 percent; with `soc_base()` it is 99.08
percent. See trap 12.

---

## Wage annualization

```
Year 1 | Hour 2080 | Week 52 | Bi-Weekly 26 | Month 12
```

`Bi-Weekly` is the one people forget. See trap 4. Count unknown units and surface in QA.

---

## Validated fixtures

Both sets live in a unit test. Cheapest regression guard in the build.

### Name key - all pairs must produce identical keys

```
'ACME, INC.'                    | 'ACME Inc'                    -> ACME
'ACME INC SOLUTIONS'            | 'Acme Solutions'              -> ACME SOLUTIONS
'U.S. TECH LLC'                 | 'US Tech, L.L.C.'             -> US TECH
'Smith & Jones Corp'            | 'Smith and Jones Corporation' -> SMITH AND JONES
'COCA COLA CO'                  | 'Coca-Cola Company'           -> COCA COLA
'CO LLC'                        | 'CO, LLC'                     -> CO LLC
'Infosys Limited'               | 'INFOSYS LTD'                 -> INFOSYS
'A.B.C. Consulting'             | 'ABC Consulting Inc'          -> ABC CONSULTING
'Tech Mahindra (Americas) Inc.' | 'TECH MAHINDRA AMERICAS INC'  -> TECH MAHINDRA AMERICAS
```

### Suite detection

```
no token:  1234 WESTERN AVE / 500 FLOWER MOUND PKWY / 9 UNITED PLAZA DR
           123 MINISTER LN / 55 ELM ST
token:     100 MAIN ST STE 400 / 100 MAIN ST, SUITE 12B / 100 MAIN ST #205
           2 PARK PLZ FL 14 / 1 TECH WAY BLDG C
```

---

## Verified in practice

The polars implementation in `prep/normalize.py` and the PySpark implementation in
`shared.py` were independently run over the same 158,309 filings and both produced
**10,509 distinct employer keys. Delta zero.** That is the strongest available evidence that
trap 5 is not active.

Re-run that comparison after any change to either implementation.

---

## Job title normalization

Lives in `employer_duplication.py`, not in `shared.py`, because it currently has one consumer.
Move it to `shared.py` if a second appears.

It collapses formatting, not meaning: `Sr. Software Engineer` = `Senior Software Engineer`,
`Software Engineer II` = `Software Engineer 2`. It deliberately does **not** collapse
`Software Engineer` into `Senior Software Engineer`, because the Level-I-on-senior-titles
scenario depends on that distinction.

Do not reuse `employer_name_key` for titles: its suffix stripping would eat `CO` and `PA` out
of job titles.
