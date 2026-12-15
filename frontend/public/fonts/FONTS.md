# Fonts

Self-hosted so visitors' browsers never contact a font CDN (CONTEXT.md, "Visual design").
Both are variable fonts, from Fontsource, in two subsets each: Latin (covers French and Dutch
accents) and Vietnamese (the letters Latin lacks, such as ă đ ơ ư ạ ế ộ ữ). `app/app.css`
gives the Vietnamese files a `unicode-range`, so browsers fetch them only on pages that need
them. Both fonts are under the SIL Open Font License 1.1. Each licence file travels with its
font, as the OFL requires.

| File                             | Font                       | Licence file       | Copyright (from the licence file)                                              |
| -------------------------------- | -------------------------- | ------------------ | ------------------------------------------------------------------------------ |
| `overpass-latin-wght.woff2`      | Overpass (variable weight) | `OFL-Overpass.txt` | 2021 The Overpass Project Authors (https://github.com/RedHatOfficial/Overpass) |
| `overpass-vietnamese-wght.woff2` | Overpass (variable weight) | `OFL-Overpass.txt` | 2021 The Overpass Project Authors (https://github.com/RedHatOfficial/Overpass) |
| `inter-latin-wght.woff2`         | Inter (variable weight)    | `OFL-Inter.txt`    | 2016 The Inter Project Authors (https://github.com/rsms/inter)                 |
| `inter-vietnamese-wght.woff2`    | Inter (variable weight)    | `OFL-Inter.txt`    | 2016 The Inter Project Authors (https://github.com/rsms/inter)                 |

**Source:**

- Latin files, downloaded 2026-11-25 from
  `https://cdn.jsdelivr.net/fontsource/fonts/<font>:vf@latest/latin-wght-normal.woff2`.
- Vietnamese files, added 2026-12-16 from the npm packages `@fontsource-variable/overpass@5.3.0`
  and `@fontsource-variable/inter@5.3.0` (`files/<font>-vietnamese-wght-normal.woff2`). The
  `unicode-range` in `app/app.css` is the one those packages' `wght.css` gives the subset.
- The licence files are the `LICENSE` of those same npm packages.
- The packages' `files/<font>-latin-wght-normal.woff2` and `LICENSE` are byte-identical to the
  Latin fonts and licence files here (checked 2026-12-16).

To update a font, take every `.woff2` and the `LICENSE` from the same Fontsource package version.
