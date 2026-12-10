1. review all images in sources/sign_images

create svg for all image

## Result (2026-12-10)

Every PNG in sources/sign_images now has an SVG, except the 15 known mismatches and the 3 without a source.
The SVGs come from sources/vectorize_signs.py (batch mode), and the results are in sources/matching_and_correct_result.json (383/383).

### Done
- 64 new SVGs. 58 are in the catalogue in content/signs/code-2024/; 6 are kept outside it.
- Extra pictures (variants "2", "3", … on existing signs):
  D4, F41 ("5", "6"), F51, F80, F81, F83, F96, M27, M69, P.8, P.37, R5, R9, R11, R14, R21, R25, R27.
- Picture added to an existing sign: A8.
- New signs, with no name yet (TODO: verify):
  - D14 (art-67)
  - P.38 (annex-1)
  - new group S (S.yaml, annex-2): S.1–S.7, S.10–S.19, S.21, S.30–S.36; S.5 has a variant "2".
- Kept out of the catalogue, in sources/mismatch_svgs/: Beispiel_, F41_2, F41_3, F41_4, R17_2, Z5.
  These are German text (Umleitung, Fahrradzone, Erinnerung) or the "Beispiel" example, not Belgian signs. Z5 has no code in Justel.
- All flagged SVGs were checked by eye and are fine: anti-aliased borders, blurry source text on P.37_2–4.
- make validate-content: ok (325 signs, 14 categories). make import-content: ok. Backend tests: 307 passed.

### Left
- Names (en/fr/nl) for D14, P.38 and S.1–S.36, and the article for D14: take them from the Moniteur belge (owner).
- Licence: the YAML says own / CC0-1.0, but the pictures are traced from trafficrules.be PNGs (open item).
- The 15 source mismatches and 3 signs without a source image are still open.
- The 6 SVGs in sources/mismatch_svgs: keep or delete (owner decides).
- Nothing is committed.
