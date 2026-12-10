Translate 100% text from french to english in english content because now the version in english is shorter french and dutch. after finish this task update the result in result below.

result:

- which part were done:
  - All 13 lessons now carry a full English translation of the official French text, replacing the old short English summaries. Each page keeps the same article headings, regional sections, paragraphs, clause numbers, list markers and amendment brackets as the French. Translated from French and checked against Dutch where the French was unclear.
    - `title-1/preliminary-provisions` (Art. 1–6)
    - `title-2/general-conduct-and-drivers` (Art. 7–8)
    - `title-2/position-and-speed` (Art. 9–11)
    - `title-2/priority-and-manoeuvres` (Art. 12–14)
    - `title-2/meeting-overtaking-and-turning` (Art. 15–19)
    - `title-2/special-roads-and-zones` (Art. 20–22undecies)
    - `title-2/stopping-and-parking` (Art. 23–27quinquies)
    - `title-2/passengers-equipment-and-special-rules` (Art. 28–36)
    - `title-2/road-users-and-priority-vehicles` (Art. 37–43ter)
    - `title-2/passengers-loads-and-special-rules` (Art. 44–59/1)
    - `title-3/traffic-signals` (Art. 60–64)
    - `title-3/road-signs-and-markings` (Art. 65–80)
    - `titles-4-5/technical-and-transitional-provisions` (Art. 81–87)
  - Every page opens with a note saying it is an unofficial translation and that only the French and Dutch texts are official.
  - Glossary of FR / NL / EN terms: `sources/translation-glossary.md` (about 75 terms).
  - Checks: on every page the English has the same paragraph count as the French (about 3,800 in total) and 92–97 % of its word count. `make validate-content` passes and the backend tests pass (307).
  - Imported into the database with `make import-content` (13 lesson translations updated).
  - Odd spots in the French, checked against the Dutch:
    - Kept, because they are in both official texts: the omission markers `...` / `....` (e.g. Art. 59.19 "at least eighteen years old....") and the closing `".` of Art. 85.32.
    - Corrected in the English, because they are errors in our French copy and the Dutch has the right text: `cm|F3` → `cm3` (Art. 2.15.3 and 2.17), the stray footnote `8` after "personal mobility devices" (Art. 65.2), the missing verb in the Walloon B22/B23 text (Art. 67, "to pass", as in the Dutch), and the typo `SÜR` → "safe" (Art. 45bis § 3, Flemish Region).
- which part were left:
  - The French source files `content/title-1/preliminary-provisions.fr.md` and `content/title-3/road-signs-and-markings.fr.md` still contain the extraction errors `cm|F3` and `déplacement8` (left unchanged: they hold the official text; fix only if the owner decides to).
  - The owner should review the translation; it has not been checked by a legal translator.
