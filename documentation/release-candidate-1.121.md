# Null Byte 1.121 five-shape release candidate

Frozen locally on 2026-12-27. These are the exact reviewed files; no rebuild or publication occurred.

| Shape | TTF SHA-256 |
|---|---|
| Circle | 5228e71ad76f02accd715d13ea87e89d5354502f597b527994df08f92e17b4b1 |
| Square | 7dd38883d223d38b605b098d51ec3f787f5c822f879cb5d68ad41cd59015c60d |
| Triangle | f81a2373ef6a7966d032f232d4cb829ea863c640e0a28af58d9657ac0859202c |
| Pentagon | 14b5d0e46ac263bf69245089cd5cda6efb0c9e21000e48e60c860909d580f71e |
| Hexagon | de4f1b86e734bd0b42b07df60a42702718be695e4efef37080298805f212531d |

## Native validation

Triangle, Pentagon and Hexagon: 27 functional passes; 19 strict passes, 8 strict-background antialiasing warnings, 0 failures. All at 96 DPI, 12/24/48 pt. Every case: 319 Latin Core codepoints, 609 grids, 2,436 distinct pips at half contrast, 145 canonical pairs, zero missing/fallback/clipping. At 48 pt all strict cases pass. See [NATIVE.md](../NATIVE.md) for methods. Circle and Square evidence is historical and separate; no new tests were run for those two forms.

Native evidence ZIP SHA-256: def796a3c0f91e9a71b5aad67272857bc587a02fb5cc3e910f71cbcbcb010d24 (223 files).
Original polygon handoff ZIP SHA-256: 36006a82f649013ae19fe0a3e44a376f0b3c2bcd656292101763e4863617bce3.

This is a local release candidate, not a Google Fonts acceptance or public release.
