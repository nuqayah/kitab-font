# Kitab

Kitab, based on [Scheherazade](https://software.sil.org/scheherazade/), is an Arabic font
with a design based on traditional typefaces such as Monotype Naskh,
extended to cover the full Unicode Arabic repertoire.

It is also designed to support rendering [Quranic text](https://github.com/quranacademy/quran-text) in a Unicode-compliant manner.

## Changes

- Increased the base font size.
- Decreased the base line height.
- Added the Basmalah (U+FDFD), ﷺ, and ﷻ characters from Amiri.
- Replaced the angle quotes and ayah quotes with Amiri's (i.e., «» and ﴿﴾).
- Replaced U+06E0 (small high upright rectangular zero) with Amiri's.
- Added laam hamzah alif ligature (i.e., لا but with a hamzah in the middle).
  This is needed for Quranic orthography (e.g. الـٔاخرة).
  Currently there is no pure Unicode solution for this
- The width of ۩ (U+06E9) was increased.
- A slight curve was added to U+0670 (Small alif).
- Numerous collision fixes.

The follow glyphs were enlarged:
- U+06E4 (Small high maddah)
- U+06DB (Small high 3 dots)
- U+06D8 (Small high meem initial form)
- U+06E5 (Small waaw)

The following glyphs were made to be lower on "the line" when in a word.
- U+0654 (Hamzah above) (أَنۢبِـُٔونِی)
- U+06E7 (Small high yaa) (ٱلنَّبِیِّـۧنَ)
- U+06E4 (madd) when on top of U+06E6 (small yaa) (یَسۡتَحۡیِۦۤ)

The following honorifics were added (note: these honorifics are set to be included in Unicode 14)
- U+FDFE (سبحانه وتعالى)
- U+FDFF (عز وجل)
- U+FD40 (رحمه الله)
- U+FD41 (رضي الله عنه)
- U+FD42 (رضي الله عنها)
- U+FD43 (رضي الله عنهم)
- U+FD44 (رضي الله عنهما)
- U+FD45 (رضي الله عنهن)
- U+FD47 (عليه السلام)
- U+FD4D (عليها السلام)
- U+FD48 (عليهم السلام)
- U+FD49 (عليهما السلام)
- U+E100, also U+FBC3 (جل وعلا)

## Honorifics from arabic-honorific-ligatures

These honorifics use the simplified style from [arabic-honorific-ligatures](https://www.npmjs.com/package/arabic-honorific-ligatures) 1.4.1, CC BY 4.0, Waqf 2026 by Ba Alawi Masters Heritage Trust (see `sources/honorifics/LICENSE`). The SVGs are in `sources/honorifics/`; `map.tsv` lists each one's characters, file and phrase, plus an optional scale.

Rebuild after changing them: `fontforge -quiet -lang=py -script tools/honorifics.py Kitab-Regular.sfd` (and `Kitab-Bold.sfd`), then `make`.

Characters from Unicode 17 are used where one exists; the rest are in the private use area. U+E101 and U+FBC9 are the same glyph.

| Character | Phrase |
|---|---|
| U+FD40 | رحمه الله |
| U+E102 | رحمها الله |
| U+FD4F | رحمهم الله |
| U+E101, U+FBC9 | رحمهما الله |
| U+E103 | رحمهن الله |
| U+FD4B | قدس سره |
| U+FD4C | صلى الله عليه وآله وسلم |
| U+FD46 | صلى الله عليه وآله |
| U+E104 | صلى الله عليه وسلم (مربع) |
| U+E105 | تعالى |
| U+10ED1 | عليها الصلاة والسلام |
| U+10ED2 | عليهم الصلاة والسلام |
| U+10ED3 | عليهما الصلاة والسلام |
| U+E106 | عليه وعلى آله الصلاة والسلام |
| U+E107 | صلوات الله عليه |
| U+E108 | صلوات الله عليها |
| U+E109 | صلوات الله عليهم |
| U+E10A | صلوات الله عليهما |
| U+E10B | عليهم رضوان الله |
| U+FD90 | رحمة الله عليه |
| U+FD91 | رحمة الله عليها |
| U+FBC6 | رحمة الله عليهم |
| U+FBC7 | رحمة الله عليهما |
| U+E10C | رحمة الله عليهن |
| U+FBD2 | عليه الرحمة |
| U+E10D | عليها الرحمة |
| U+10ED5 | قدس سرهم |
| U+10ED6 | قدس سرهما |
| U+10ED4 | قدس الله سره |
| U+E10E | قدس الله سرها |
| U+E10F | قدس الله سرهم |
| U+E110 | قدس الله سرهما |
| U+10ED7 | قدست أسرارهم |
| U+FBCC | حفظه الله |
| U+E111 | حفظها الله |
| U+E112 | حفظهم الله |
| U+E113 | حفظهما الله |
| U+E114 | غفر الله له |
| U+E115 | وفقه الله |
| U+FDCE | كرم الله وجهه |
| U+FBC4 | دامت بركاتهم |

## Subsetting and compressing

- `./subset.mjs` (requires [pyftsubset](https://github.com/fonttools/fonttools) and [zx](https://github.com/google/zx)) -- it will output `build/{kitab-base,kitab-base-bold,kitab-phrases}.{woff,woff2}` (and `kitab-base-semibold` if `Kitab-SemiBold.ttf` exists)

## SemiBold

`make semibold` builds `Kitab-SemiBold.ttf` by interpolating Kitab Regular and Bold at weight 540 on a 400–700 axis (CSS `font-weight: 600`). It covers the `kitab-base` character set only; phrases use Regular, as they do for Bold. Method, checks and findings: [docs/semibold.md](docs/semibold.md).

## CSS

```css
@font-face {
  font-family: Kitab;
  src: url(/assets/kitab-base.woff2);
  unicode-range: U+200?, U+60C, U+618-61B, U+61F, U+621-63A, U+640-655, U+65C, U+660-66C, U+670-671, U+6CC, U+6D4, U+6D6-6DD, U+6DF-6E8, U+6EA-6ED, U+8F0-8F3, U+FD3E-FD3F, U+FDF2;
}
@font-face {
  font-family: Kitab;
  src: url(/assets/kitab-base-semibold.woff2);
  font-weight: 600;
  unicode-range: U+200?, U+60C, U+618-61B, U+61F, U+621-63A, U+640-655, U+65C, U+660-66C, U+670-671, U+6CC, U+6D4, U+6D6-6DD, U+6DF-6E8, U+6EA-6ED, U+8F0-8F3, U+FD3E-FD3F, U+FDF2;
}
@font-face {
  font-family: Kitab;
  src: url(/assets/kitab-base-bold.woff2);
  font-weight: 700;
  unicode-range: U+200?, U+60C, U+618-61B, U+61F, U+621-63A, U+640-655, U+65C, U+660-66C, U+670-671, U+6CC, U+6D4, U+6D6-6DD, U+6DF-6E8, U+6EA-6ED, U+8F0-8F3, U+FD3E-FD3F, U+FDF2;
}
@font-face {
  font-family: Kitab;
  src: url(/assets/kitab-phrases.woff2);
  unicode-range: U+6DE, U+6E9, U+E100-E115, U+FBC3-FBC4, U+FBC6-FBC7, U+FBC9, U+FBCC, U+FBD2, U+FD3E-FD4F, U+FD90-FD91, U+FDCE, U+FDFA-FDFB, U+FDFD-FDFF, U+10ED1-10ED7;
}
@font-face {
  font-family: Kitab;
  src: url(/assets/kitab-phrases.woff2);
  font-weight: 700;
  unicode-range: U+6DE, U+6E9, U+E100-E115, U+FBC3-FBC4, U+FBC6-FBC7, U+FBC9, U+FBCC, U+FBD2, U+FD3E-FD4F, U+FD90-FD91, U+FDCE, U+FDFA-FDFB, U+FDFD-FDFF, U+10ED1-10ED7;
}
```

## unicode-range

The following code can create a valid CSS unicode-range from a set of characters.

```py
import itertools

def ranges(i):
    for a, b in itertools.groupby(enumerate(i), lambda pair: pair[1] - pair[0]):
        b = list(b)
        yield b[0][1], b[-1][1]

def unicode_range(chars):
    ints = sorted([ord(c) for c in set(chars)])
    groups = list(ranges(ints))
    groups1 = [(hex(a), hex(b)) for a, b in groups]
    groups2 = [(f'{a}-{b}' if a != b else a) for a, b in groups1]
    return ', '.join(groups2).replace('-0x', '-').replace('0x', 'U+').upper()
```

## License

This font software is free to use, modify, and redistribute
according to the terms of the [SIL Open Font License](http://scripts.sil.org/ofl).
