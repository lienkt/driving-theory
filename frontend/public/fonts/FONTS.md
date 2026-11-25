# Fonts

Self-hosted so visitors' browsers never contact a font CDN (CONTEXT.md, "Visual design").
Both are variable fonts, Latin subset (covers French and Dutch accents), from Fontsource.
Both are under the SIL Open Font License 1.1. Each licence file travels with its font, as
the OFL requires.

| File                        | Font                       | Licence file       | Copyright (from the licence file)                                              |
| --------------------------- | -------------------------- | ------------------ | ------------------------------------------------------------------------------ |
| `overpass-latin-wght.woff2` | Overpass (variable weight) | `OFL-Overpass.txt` | 2021 The Overpass Project Authors (https://github.com/RedHatOfficial/Overpass) |
| `inter-latin-wght.woff2`    | Inter (variable weight)    | `OFL-Inter.txt`    | 2016 The Inter Project Authors (https://github.com/rsms/inter)                 |

**Source, downloaded 2026-11-25:**

- The fonts came from `https://cdn.jsdelivr.net/fontsource/fonts/<font>:vf@latest/latin-wght-normal.woff2`.
- The licence files are the `LICENSE` of the npm packages `@fontsource-variable/overpass@5.3.0` and `@fontsource-variable/inter@5.3.0`.
- Those packages ship `files/<font>-latin-wght-normal.woff2`. Both are byte-identical to the fonts here.

To update a font, take the `.woff2` and the `LICENSE` from the same Fontsource package version.
