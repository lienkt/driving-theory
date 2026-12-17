/**
 * Lesson sign codes that open a sign of the catalogue.
 *
 * The lessons follow the 1975 Highway Code; the sign catalogue follows the 2024 one (in
 * force from 1 June 2027), and some codes changed meaning in between: 1975 panels M2–M5
 * exempt cyclists, 2024 M5 is "Distance over which the sign applies". So a lesson code
 * opens a catalogue sign only when it is listed here: 1975 code -> the 2024 code of the
 * sign with the same meaning. Every other code shows "not available yet".
 *
 * Drafted on 2026-12-17 by comparing the 1975 sign list (in the lesson
 * title-3/road-signs-and-markings) with the English names of the 2024 catalogue.
 * TODO: verify (owner): VERIFIED stays false until each pair is checked.
 *
 * Left out on purpose, because the 2024 sign with that code means something else:
 * A9, A13, C22, C23, C31, D11, D13, F7, F31, F33a, F33c, F49, F50, F51, F59, F61, F63,
 * F79, F95 and every M panel. C49 is left out: its 1975 meaning is not in the lesson.
 */
export const LESSON_SIGN_CODES_VERIFIED = false;

const SAME_CODE = [
  // Danger signs
  "A3",
  "A5",
  "A11",
  "A14",
  "A15",
  "A17",
  "A19",
  "A21",
  "A23",
  "A25",
  "A27",
  "A31",
  "A33",
  "A35",
  "A37",
  "A39",
  "A41",
  "A43",
  "A45",
  "A47",
  "A49",
  "A51",
  // Priority signs
  "B1",
  "B5",
  "B9",
  "B11",
  "B15",
  "B17",
  "B19",
  "B21",
  "B22",
  // Prohibition signs
  "C1",
  "C3",
  "C5",
  "C7",
  "C9",
  "C11",
  "C13",
  "C15",
  "C17",
  "C19",
  "C21",
  "C27",
  "C29",
  "C33",
  "C35",
  "C37",
  "C39",
  "C41",
  "C43",
  "C45",
  "C46",
  "C47",
  // Mandatory signs
  "D3",
  "D4",
  "D5",
  "D7",
  "D9",
  "D10",
  // Parking signs
  "E1",
  "E3",
  "E9",
  // Information signs
  "F13",
  "F14",
  "F15",
  "F17",
  "F19",
  "F21",
  "F23a",
  "F23b",
  "F23c",
  "F23d",
  "F25",
  "F27",
  "F29",
  "F33b",
  "F34a",
  "F35",
  "F37",
  "F39",
  "F41",
  "F43",
  "F53",
  "F55",
  "F67",
  "F69",
  "F71",
  "F73",
  "F75",
  "F77",
  "F81",
  "F83",
  "F85",
  "F87",
  "F91",
  "F93",
  "F97",
] as const;

/** 1975 code as the lessons write it (without spaces) -> 2024 catalogue code. */
export const LESSON_SIGN_CODES: ReadonlyMap<string, string> = new Map(
  SAME_CODE.map((code) => [code, code]),
);
