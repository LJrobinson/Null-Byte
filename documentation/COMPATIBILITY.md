# Null Byte 1.121 · Coverage and compatibility

27 December 2026 · [Build instructions](../README.md) · [Character map](NullByte-Regular.json)

## Windows Notepad retest

The 1.120 Windows BMP cmap already covers both Y-grave forms. The 1.121 candidate changes OS/2 ulCodePageRange1 from 0x93 to 0x193 to test [Windows font selection](https://devblogs.microsoft.com/math-in-office/richedit-font-binding/). This is a diagnostic override for the retest. The [Windows-1258 flag](https://learn.microsoft.com/en-us/typography/opentype/spec/os2#ulcodepagerange1) can affect other applications, and the font lacks 23 of the 214 mapped non-control characters in that encoding. Native Notepad behavior remains unconfirmed. Neither the glyphs nor the Latin subset declarations changed.

## What was tested

The [GF Latin Core checklist](https://github.com/googlefonts/glyphsets/blob/main/data/results/txt/nice-names/GF_Latin_Core.txt) lists 324 entries. Its [Unicode list](https://github.com/googlefonts/glyphsets/blob/main/data/results/nam/GF_Latin_Core.nam) describes 319 of them. All 319 are encoded. The other five are present as unencoded glyphs. The 373 encoded mappings have the same names, contours, advances and sidebearings as 1.111. Of these, 369 have unique nonempty patterns. Space and NBSP occupy blank cells. The two blank separators and 14 combining marks have zero advance. The other 357 entries advance by 2,176 units on a 2,048-unit em.

| Core role | Implementation and test |
| --- | --- |
| `.notdef` | Glyph 0 supplies the missing-character outline. |
| `caroncomb.alt` | Nonspacing GDEF mark. A translated component supplies the existing pips in ď Ľ ľ ť without changing their contours. The helper uses site 7 relative to its mark origin. It has no Unicode mapping. |
| `periodcentered.loclCAT` | In Catalan, `l·l` selects 13456 for U+00B7. Default text uses 1345. |
| `periodcentered.loclCAT.case` | Catalan `L·L` selects 123456. The optional `case` feature can promote the lowercase localized dot. Mixed-case and unrelated contexts retain the default. |
| `idotaccent` | Production alias `i.loclTRK` gives localized lowercase i a distinct glyph ID. The same 16 pattern intentionally preserves the two-pip lowercase design. Encoded capital İ and dotless ı remain distinct. |

[Google’s reference](https://github.com/googlefonts/glyphsets/blob/main/data/definitions/per_glyphset/GF_Latin_Core.stub.glyphs) includes **ROM and MOL**. Both map legacy Şş to Șș. These substitutions were missing in 1.111. The reference leaves Ţţ unchanged here. CAT localizes the two Catalan contexts. AZE, CRT, KAZ, TAT and TRK substitute lowercase i. Tests compare the default system, English, each language and explicit `locl` off. On Core Text, use `crh-Latn`, `kk-Latn` and `tt-Latn` to select the Latin forms reliably. Bare tags can select ordinary i with the same two visible dots. Casing is the text application's responsibility.

## Accents

The [Core description](https://github.com/googlefonts/glyphsets/blob/main/GLYPHSETS.md#gf-latin-core) explicitly includes Dutch ÍJ́ and íj́. Both produce two cells. All 181 decomposable encoded letters, including 145 from Core, matched their decompositions. Each of 4,970 visible-base and mark combinations retained one advance.

Of 115 historical Core Text versus HarfBuzz differences, none matched either required Dutch sequence or a base exemplar. Sixteen were canonically equivalent to [Lithuanian auxiliary exemplars](https://github.com/google/fonts/blob/main/lang/Lib/gflanguages/data/languages/lt_Latn.textproto) and 99 were additional tests outside the 26 Core languages’ base and auxiliary sets. The 16 are the upper and lower forms of Ą, Ę, Į and Ų with acute or tilde. A comparison of the input code points alone would have missed those equivalences.

The `ccmp` rules compose the available lower accent before attaching the other accent. When the lower combination has no encoding here, a top accent can compose across the intervening lower mark. For example U+00ED U+0328 and U+012F U+0301 now agree. Both the original test set and a second fully decomposed pass now show zero platform grid differences between HarfBuzz 15 and macOS Core Text, including 32 former differences in the second pass. All 5,524 reference HarfBuzz runs matched their 1.111 glyph names, offsets and advances.

This does not make arbitrary multi-mark strings uniquely decodable. For instance x + acute and x + macron still occupy 01256. There are only 511 nonempty grids. Keep the original Unicode text for accessibility and exact transcription.

## Line layout

The design has a fixed baseline and no kerning. Its lowest and highest outline coordinates are 0 and 1,408. The [Windows clipping fields](https://googlefonts.github.io/gf-guide/metrics.html) now match those bounds. Both hhea and OS/2 Typo retain ascender 1,933, descender −525 and line gap 0. USE_TYPO_METRICS is set. The line height is 2,458, leaving 525 units above and below the ink. The two Windows fields in 1.111 repeated this padding. A legacy application that sizes lines from those fields can still change its behavior. Compare on Windows before assuming identical line layout everywhere.

## Web subsets and Fontspector

The 1.121 offline upstream run and the earlier 1.120 catalog-layout run with public lookups had zero failed or errored checks and four warnings under Fontspector 1.9.3. The fixed grid explains unusual contour counts. The 27 zero-advance glyphs account for 29 long horizontal metrics. Vendor ID `NONE` remains unregistered. Use a registered code if the project obtains one.

The fourth warning concerns [web delivery](https://github.com/fonttools/fontspector/blob/fontspector-v1.9.3/profile-googlefonts/src/checks/googlefonts/metadata/unreachable_subsetting.rs). Absent a catalog METADATA.pb, Fontspector infers Latin and Latin Extended. A separate test declaring exactly those two subsets reproduced all 14 warnings. Each character is present in the TTF but excluded from both current [latin](https://github.com/googlefonts/nam-files/blob/main/Lib/gfsubsets/data/latin_unique-glyphs.nam) and [latin-ext](https://github.com/googlefonts/nam-files/blob/main/Lib/gfsubsets/data/latin-ext_unique-glyphs.nam) sets. The right column gives one verified example of membership elsewhere in [Google's subset definitions](https://github.com/googlefonts/nam-files/tree/main/Lib/gfsubsets/data). It is not a claim that the font supports that script.

| Code point | Character | Core | Example other subset |
| --- | --- | --- | --- |
| U+02D8 | Breve | Yes | yi |
| U+02D9 | Dot above | Yes | yi |
| U+02DB | Ogonek | Yes | yi |
| U+0302 | Combining circumflex | Yes | math |
| U+0306 | Combining breve | Yes | tifinagh |
| U+0307 | Combining dot above | Yes | math |
| U+030A | Combining ring above | Yes | duployan |
| U+030B | Combining double acute | Yes | cherokee |
| U+030C | Combining caron | Yes | cherokee |
| U+0326 | Combining comma below | Yes | math |
| U+0327 | Combining cedilla | Yes | math |
| U+1EBC | Capital E with tilde | No | vietnamese |
| U+1EBD | Lowercase e with tilde | No | vietnamese |
| U+25CC | Dotted circle | No | symbols |

All 14 have the same cause. The inferred set selection exposes an upstream coverage gap. There is no missing cmap entry to repair. No extra scripts or catalog metadata were added. Actual Google Fonts CSS delivery needs verification with the catalog team. Use the full TTF locally to retain this repertoire.

## Repeat the checks

Run `bash sources/build.sh` after installing the pinned requirements. The validator checks the compiled outlines, both inventories, the locale matrix, Shift inheritance, accent positioning and vertical metrics. To check the local package with [Fontspector](https://googlefonts.github.io/gf-guide/qa), run the following from the root.

```sh
fontspector -p googlefonts --skip-network --full-lists fonts/ttf/nullbyte/NullByte-Regular.ttf OFL.txt
```

The specimen command uses locally available label fonts. Desktop and browser testing on Windows and Ubuntu is still pending. Browser shaping can use a different engine than a desktop app on the same machine.
