# SemiBold: findings and method

Status (2026-11-28): shipped in the build. `make semibold` produces `Kitab-SemiBold.ttf` (wght 540, the served `kitab-base` glyph set) from the shipped Regular and Bold with no hand edits; `subset.mjs` turns it into `kitab-base-semibold`.

## Where Kitab's outlines come from

Measured with `uv run tools/provenance.py Regular|Bold` (needs `misc/Scheherazade-2.100/` and `misc/ScheherazadeNew-4.400/`, both OFL, kept out of git).

- Kitab = Scheherazade **2.100** scaled by **1.30** (both weights). Of 1158 Arabic-range glyphs in Regular, ~1105 are exactly 2.100 × 1.30.
- Scheherazade New is the same 2.100 outlines scaled by 1.45, with redraws. That's why Kitab Regular also looks like "New × 0.8965" for ~730 glyphs.
- SIL redrew a lot in New: ~375 Regular Arabic glyphs (lam, tatweel, damma, …), and most of Bold (only ~160 of Kitab Bold's glyphs still match New Bold).
- Kitab's own outlines: ~55 glyphs (honorifics, reworked Quranic marks, wide alef and tatweel, ﷽ ﷲ ﷻ).
- Most of Khaled's work is in the OpenType tables: GSUB 51→79 lookups, GPOS 79→85, mark/mkmk anchors, kerning (reh/kaf, waw/alef, دع), 35 changed spacings (ج ح خ ع …), the automatic Allah ligature.

## Approaches rejected

- **FontForge `changeWeight`** (`make_semibold.py`, root `Kitab-SemiBold.*`): uniform stroke expansion. It flattens the naskh thick/thin contrast. Looked bad.
- **Rebase on Scheherazade New SemiBold**: it would pull in SIL's ~375 redrawn Regular glyphs, wouldn't match Kitab Bold (whose lineage is the old Bold), and Kitab's GSUB/GPOS would have to be ported onto New's glyph set and names, where his anchors don't fit. Rejected.
- **`new/kitab-vf*` variable-font attempt (May 2026)**: 16 stages that got a build passing by copying Scheherazade New Regular+Bold drawings into ~430 glyphs *without* the 0.8965 scale, and by inflating 31 Regular outlines into a fake Bold. The resulting wght=400 is not Kitab: only 105/630 encoded glyphs match `Kitab-Regular.ttf`, and alef is 11% too tall. Its docs claim only visual review remains, which is wrong. Reusable from it: the glyph-set equalisation and the stage-4 contour-reorder fixes (which the new method supersedes anyway).

## Method: interpolate Kitab Regular → Kitab Bold

Scripts in `tools/semibold/`, run by `make semibold` (dependencies in `pyproject.toml`). Intermediate files go to `build/semibold/`.

```
make semibold                     # baseline → fix → build 540 → verify → slim → Kitab-SemiBold.ttf
uv run tools/semibold/dev.py      # rewrite deviation per glyph
uv run tools/semibold/gaps.py 'ريح,ربنا,دبر'   # ink gaps across weights
uv run tools/semibold/grid.py build/semibold/fix.json build/semibold/grid.svg  # 400/600/700 glyph grid
```

`fix.py`:
1. Expands each contour into "runs": the quadratic segments between original on-curve points.
2. Matches contours by position and size and fixes direction.
3. Aligns the two on-curve sequences with a cyclic monotone DP in which either side may have on-curves the other lacks, then splits each outline's runs where the other has an unmatched on-curve.
4. Equalises segment counts per run by splitting at matching arc-length fractions; runs with equal counts whose split points disagree are split at each other's fractions.

Splitting a quadratic (de Casteljau) is exact, so **neither master's shape changes**. Composites whose components are only in a different order get reordered.

`fix.py` only rewrites glyphs whose point structure differs. Glyphs with the same structure (and composites with repeated components) are interpolated as drawn, so the sources must agree on start point, contour order and component order there. `verify.py` lists any glyph whose masters still disagree.

**2026-12-09 fix.** The first SemiBold (`842d43e6…`) had broken outlines: `]` (drawn as an angle, so RTL citations showed `[البينة: ٥⟩`), `‹ ›` `« »`, `۔` (a dot, not a dash), `۠`, `ء`, `﴾ ﴿`, kasratan `ٍ`, `ࣱ` and shadda+fathatan (one mark instead of two), and ZWNJ's placeholder. Causes: Kitab-Bold.sfd started `bracketright`, `uni06D4`, the guillemets and `uni200C` at different points or contour orders, and listed the repeated components of `uni064D`, `uni08F1`, `uni0651064B` (and 13 unserved glyphs) in the opposite order; and the old alignment (forced bijection, start anchored on Regular's first on-curve, and a normalisation that ignored glyph size) mispaired `ء`, `۠`, `﴾ ﴿`; equal-count runs were paired by index even when their split points disagreed. Bold's start points and component order now match Regular, and `fix.py` uses the DP and run splitting above.

`build.py`: substitutions don't interpolate, so the SemiBold takes Regular's GSUB and Regular's GPOS feature/script lists. Contextual GPOS lookups (types 7/8) hold only references. Where Regular's context covers more glyphs than Bold's, the subtable is split into a shared part and a Regular-only part. The Regular-only part points to a cloned value lookup that is unchanged in Regular and zeroed in Bold, so "Regular kerns here, Bold doesn't" fades out across the axis. Every value lookup (kerning, anchors, cursive) is interpolated.

## Spike results (served `kitab-base` set: 417 glyphs)

- Bold vs Regular before the fix: 210 of 257 served outlines (plus 14 composites) didn't line up. After the fix: **all 417 compatible, 0 frozen**.
- Endpoints: wght=400 shapes 11/11 sample lines identically to `Kitab-Regular.ttf`; outlines within 1.6 units (rounding). wght=700 matches `Kitab-Bold.ttf` within 1.6 units and 11/11 samples shape identically.
- Visual: the 400/600/700 grid of every rewritten glyph (including ﴾﴿, ﷲ ligatures, digits, marks) shows clean interpolation, with no kinks or twisted contours. Text proofs look right.
- Size: the rewrite makes every point explicit. `slim.py` brings the point count back to Regular's (17.3k vs 17.0k) at ≤1.4 units deviation. The woff2 is still ~10–15% bigger than Regular, from less compressible coordinates.
- Hinting: none of the shipped fonts are hinted, so nothing is lost.
- Full font (not just served): 924 glyphs already compatible, 449 fixed automatically, 60 composites need reordering. **6 need a person**: `uniFDFE`, `uniFDFD.2`, `uniFDFD.3`, `uni067C.medi` (contour counts differ), and `uni076F`, `uni076F.fina` (composite in one weight, drawn outlines in the other). Bold also lacks 9 phrase glyphs (`uniFD4A-4C`, `uniFD4E-4F`, `uniE100-E103`); the phrases subset uses Regular for bold anyway. The 449 are not yet visually reviewed.

## Reh/waw before an initial beh/yeh: Regular and Bold differ

Interactive proof: https://claude.ai/artifact/KPDGt9icyw27TNzTxEcxhT (page source `build/spike/page/src.html`).

The two weights' GPOS isn't structurally identical, despite the shared `.fea`. In GPOS lookup 1, Regular's contexts also cover:
- ر ز و ؤ followed by an initial beh/yeh-type letter (ب ت ث ن ي ی …`.init`), which gets a −169 kern;
- a few rare reh variants (ڒ ژ ڙ ࢪ).

Bold has neither. Both have been like this since Kitab's first commit, and Scheherazade 2.100 has the kern in neither weight.

The likely reason is that Kitab Regular widened the initial beh/yeh forms (advance 467 vs 2.100's 299 × 1.3) and the kern compensates after reh/waw. Bold kept 2.100's already-wide initial forms (570) with no kern.

**Decided (2026-11-28): Bold gets the kern.** The owner preferred Bold with Regular's kern, and preferred a SemiBold that keeps the full kern.
- `Kitab-Bold.sfd`: copied Regular's 21 context `Coverage`/`FCoverage` lines into the matching blocks. Rebuilding the untouched SFD first reproduced the shipped TTF exactly (only timestamps differed).
- Regression check: of 51,438 distinct words (Quran plus Jalalayn), 2885 changed in Bold, and every change is exactly −169 on a reh/waw-family letter (with its harakat). Nothing else moved.
- With identical contexts, `build.py`'s fade logic is a no-op and the SemiBold keeps the full kern: ريح gap −203 → −255 at 600 → −281 (new Bold).
- Measure with `$U tools/semibold/gaps.py 'ريح,ربنا,وبين,دبر'`.

## Weight

Ink (median outline area of ا–ي) relative to each font's own Regular:

| | Medium | SemiBold | Bold |
|---|---|---|---|
| Scheherazade New | 1.17 | 1.35 | 1.54 |

| Kitab wght | 450 | 500 | 525 | 550 | 575 | 600 | 650 | 700 |
|---|---|---|---|---|---|---|---|---|
| ink | 1.12 | 1.24 | 1.30 | 1.37 | 1.44 | 1.50 | 1.63 | 1.76 |

Kitab Bold is heavier relative to its Regular than New Bold is to its own. There are two readings of "SemiBold":
- ~540 matches New SemiBold's darkness;
- 600 sits at the same share of the way to Bold (66% vs 65%) and is about as dark as New Bold.

**Decided (2026-11-28): wght 540** (option B on the proof page). It matches New SemiBold's darkness; the shipped font measures 1.34× Regular's ink. Exposed as CSS `font-weight: 600`.


## Full-Quran proof at 540

`uv run tools/semibold/quran_proof.py ~/dev/quran-text/quran-text/quran-uthmani.txt` shapes every distinct word (21,147; 79,257 occurrences) in Regular, SemiBold and Bold, and rasterizes each to find marks that touch other glyphs.

- No missing glyphs; every word picks the same glyphs as Regular and Bold; every mark position is exactly on the Regular→Bold line.
- The variable font (`build/semibold/Kitab-VF.ttf`) at 400 and 700 shapes all 21,147 words identically to Regular and Bold (0 units difference).
- 18 words have marks touching at 540 that touch less in Regular and Bold. All are near-misses already present at the endpoints: a pause mark (ج قلى صلى) on open fathatan, or fatha against the dots of initial ت/ث (وَأَوۡرَثۡنَا, رَتۡقࣰا). They're barely visible at text size, so they're left alone.

## Browsers (2026-11-28)

The three `kitab-base*.woff2` files with the README's `@font-face` rules render correctly in Safari (macOS), Playwright WebKit and Firefox 159: the 600 face is picked, and shaping (vocalized ﷲ ligature, reh/waw kern, mark positions) matches HarfBuzz.

## Next steps

1. Optional: full-font SemiBold or VF. Needs the 6 hand fixes, the 9 Bold phrase glyphs, and a visual pass over the 449.
