#!/usr/bin/env zx

import fs from 'fs'

const chars = [
  'U+A0', // NBSP
  'U+AD', // Soft Hyphen
  'U+61C', // Arabic letter mark (ALM)

  // Whitespaces, joiners, marks, and separators
  'U+2000-200F',
  'U+2028-202F',
  'U+2060-206D',

  'U+FEFF', // BOM
]
const chars_text = `
!"#$%&'()*+,-./0123456789:;<=>[\\]_{}«»·
،

ؘؘؙؚ؛
؟
ءآأؤإئابةتثجحخد
ذرزسشصضطظعغ
ـفقكلمنهوىيًٌٍَُ
ِّْٕٜٖٓٔ
٠١٢٣٤٥٦٧٨٩٪٫٬
ٰٱ
ی
۔
ۖۗۘۙۚۛۜ۝۟
ۣ۠ۡۢۤۥۦ۪ۭۧۨ۫۬
ࣰࣱࣲ
ࣳ
‐‑‒–—―‘’“”
•…‧
‹›
−
∙
﴾﴿
ﷲ
`.replaceAll('\n', '').trim()
const phrases = [
  'U+E100-E115', // Private use: honorifics without a Unicode character
  'U+FBC3-FBC4', 'U+FBC6-FBC7', 'U+FBC9', 'U+FBCC', 'U+FBD2', // Unicode 17
  'U+FD40-FD4F',
  'U+FD90-FD91', 'U+FDCE', // Unicode 17
  'U+FDFA-FDFB',
  'U+FDFD-FDFF', // Avoid FDFC (﷼) ﷺﷻ﷽
  'U+10ED1-10ED7', // Unicode 17
]
const hasSemiBold = fs.existsSync('Kitab-SemiBold.ttf')

await $`mkdir -p build`
for (const fmt of ['woff', 'woff2']) {
    await $`pyftsubset Kitab-Regular.ttf --text=${chars_text} --unicodes=${chars.join(',')}   --flavor=${fmt} --output-file=build/kitab-base.${fmt}`
    await $`pyftsubset Kitab-Bold.ttf    --text=${chars_text} --unicodes=${chars.join(',')}   --flavor=${fmt} --output-file=build/kitab-base-bold.${fmt}`
    await $`pyftsubset Kitab-Regular.ttf --text="۞۩"          --unicodes=${phrases.join(',')} --flavor=${fmt} --output-file=build/kitab-phrases.${fmt}`
    if (hasSemiBold) {
        await $`pyftsubset Kitab-SemiBold.ttf --text=${chars_text} --unicodes=${chars.join(',')}   --flavor=${fmt} --output-file=build/kitab-base-semibold.${fmt}`
    }
}
