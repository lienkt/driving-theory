# Road sign catalog completeness audit

Checked 27 November 2026 against the official Justel consolidated text for the Royal
Decree of 3 June 2024, whose page states a consolidation date of 31 August 2026. The
decree takes effect on 1 June 2027. The 30 June 2026 amending decree changed a number
of sign drawings and added signs, so drawings need to follow the amended illustrations.

Sources:

- [Official consolidated decree on Justel](https://www.ejustice.just.fgov.be/eli/arrete/2024/06/03/2024005817/justel)
- [Official amending decree on Justel](https://www.ejustice.just.fgov.be/eli/arrete/2026/06/30/2026004490/justel)

## Findings

The app has 298 sign and sign-component records across its sign YAML files. That count
includes composed zonal signs and supplementary-panel symbols, so it is not a count of
298 distinct roadside signs. After this pass, 297 records have at least one illustration
and 1 record has none. The SVG catalogue includes multiple variants for some records.

I rendered the full SVG catalogue to spot visibly incorrect drafts, then compared the
affected signs below with their Official Gazette figures and the 2026 amendment. I
replaced or redrew draft symbols for A1a–A1d, A24, A27, A32, A45, A47, A52 and B15;
added illustrations for A7a–A7c, A9, A14, A18, A34, A53, B22, C6, C8, C25a–C25c,
C30, C31, C32a–C32b, C47, C49, D1a–D1g, D3, D4, D8–D13, D15–D18, F6–F8, F13–F15,
F17, F19, F21, F23a–F23d, F25, F27, F29, F31, F33a–F33c, all F34 variants, F35, F37,
F39, F41, F43–F77 and F79–F100; and all begin/end pairs R1–R39 in Art. 70;
and corrected amended variants C21, C22, C24, C27 and C29. F13 and F17 include both
Gazette variants. C47 omits “Douane-Zoll,” repealed in 2026. This pass added artwork
for all 42 M supplementary panels, all 38 P symbols from Annex 1 (P.1–P.37, including
P.12a and P.12b), all 5 vehicle panels and all 6 zonal examples, using the Gazette illustrations as references. After checking the 2026
amendment, I also added F36 (both pedestrian and cyclist arrows), F42 (Dutch and French
end-of-diversion signs), and F78 (toilet pictogram).
The frontend now shows a clearly marked missing-art placeholder instead of presenting a
code such as “F13” as if it were the sign.

| Data file | Records | Without illustrations after this update |
| --- | ---: | ---: |
| A — Danger | 39 | 1 |
| B — Priority | 9 | 0 |
| C — Prohibition | 36 | 0 |
| D — Mandatory | 21 | 0 |
| E — Stopping and parking | 3 | 0 |
| F — Information | 77 | 0 |
| M — Supplementary panels | 42 | 0 |
| P — Panel symbols (Annex 1) | 38 | 0 |
| R — Special rules | 22 | 0 |
| V — Vehicle signs | 5 | 0 |
| Z — Zonal signs | 6 | 0 |
| **Total** | **298** | **1** |

Traffic-light signals and road markings are covered in the Article 57–77 law lessons; they
are not extra roadside sign-code records. The catalogue contains all 38 Annex 1 P symbols.
Some entries still need fuller explanations and legal-text reconciliation before the
registry can be described as complete.

## Remaining missing drawings

- **A:** A8

## Drawings added

The 32 added P drawings are original CC0 SVGs based on the symbol descriptions and figures
on Official Gazette pages 108931–108942. Content validation confirms that each image loads
and is attached to a catalogue entry. Their visual fidelity still needs a side-by-side
review; the rest of the existing drawings have not all been checked individually either.
The sign registry and legal article references remain unverified according to the importer (D9).

## Unresolved legal-data item

The A8 record is intentionally still a code-only placeholder. The explanatory notes
call the soft-verge warning A8, but the operative list and Gazette illustration identify
that sign as A9. A8 is not shown in the operative list between A7 and A9. Do not give A8
the A9 drawing until this numbering discrepancy is resolved. F36, F42 and F78 are now
drawn from the 2026 amendment figures. The Moniteur belge figure also resolved the
previously unread D13 and D16 captions, now recorded in the D-category YAML.
