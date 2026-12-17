/**
 * Sign codes a lesson mentions: "sign F19", "F17 and F18", "le signal C43", "biển báo D9",
 * and the entries of the sign list ("F 19", "(F77", "M 1 to M 10").
 *
 * Most codes can only be a sign, so they count wherever they stand. A1, A2, C1, D1 and
 * M1–M3 are also licence or vehicle categories ("categories C1, D1", "M1, N2"): those
 * count only after a word for a sign, in a list that starts with one, or at the start of
 * a sign-list entry. A code right after a road word ("motorway E40") is a road number.
 */
export interface SignMention {
  /** Where the code starts and ends in the text. */
  start: number;
  end: number;
  /** As written ("B 1", "M.2"). */
  text: string;
  /** Without spaces or dots ("B1", "M2"). */
  code: string;
}

// A sign code: a sign letter, a number, then lower-case letters ("F23b", "F50bis", "B 1").
const CODE = /(?<![\p{L}\p{N}])[A-FM][ .]?\d{1,3}[a-z]{0,3}(?![\p{L}\p{N}])/gu;
const CODE_LINE = /^\(?([A-FM][ .]?\d{1,3}[a-z]{0,3})\)?$/u;

// Codes that are also licence categories (A1, A2, C1, D1) or vehicle categories (M1–M3).
const AMBIGUOUS = new Set(["A1", "A2", "C1", "D1", "M1", "M2", "M3"]);
// Before a road number: "motorway E40", "l'autoroute E411", "de snelweg A12",
// "đường cao tốc E40", "quốc lộ N4".
const ROAD_WORDS = new Set([
  "motorway",
  "motorways",
  "road",
  "autoroute",
  "autoroutes",
  "route",
  "snelweg",
  "autosnelweg",
  "tốc",
  "lộ",
]);
// Before a sign-list entry's first code: nothing but "(" or "[".
const ENTRY_START = /^[\s([]*$/u;

// Words for a sign, in en, fr, nl and vi, that a code may follow.
const SIGN_WORDS = new Set([
  "sign",
  "signs",
  "panel",
  "panels",
  "model",
  "models",
  "signal",
  "signaux",
  "panneau",
  "panneaux",
  "modèle",
  "modèles",
  "verkeersbord",
  "verkeersborden",
  "bord",
  "borden",
  "onderbord",
  "onderborden",
  "modellen",
  "biển",
  "mẫu",
  "sein",
  "seinen",
  "voorrangsbord",
  "voorrangsborden",
  // "or zonal C43", "ou zonal C43": only signs are zonal.
  "zonal",
  "zonale",
  "zonaux",
]);
// Words that may stand between the sign word and the code: "road sign", "signaux
// routiers", "biển báo giao thông", "le signal de priorité B23", "signaux routiers
// relatifs à la priorité B22", "biển báo giao thông về quyền ưu tiên B22".
const QUALIFIERS = new Set([
  "road",
  "routier",
  "routiers",
  "additionnel",
  "additionnels",
  "indicateur",
  "báo",
  "phụ",
  "giao",
  "thông",
  "priority",
  "priorité",
  "voorrang",
  "ưu",
  "tiên",
  "về",
  "quyền",
  "relatifs",
  "de",
  "la",
  "à",
]);
// Words that join codes into a list: "F1, F1a or F1b", "M2 to M5", "D9 (or D10)".
const JOINERS = new Set([
  "and",
  "or",
  "to",
  "et",
  "ou",
  "à",
  "en",
  "of",
  "tot",
  "và",
  "hoặc",
  "đến",
  "tới",
  ...QUALIFIERS,
  ...SIGN_WORDS,
]);

const words = (text: string) => text.split(/[\s(),/'’]+/u).filter(Boolean);

function followsSignWord(before: string): boolean {
  const tokens = words(before.slice(-80));
  let index = tokens.length - 1;
  // Skip up to eight: "biển báo giao thông về quyền ưu tiên" has seven after "biển".
  for (let skipped = 0; skipped < 8; skipped += 1) {
    const token = tokens[index]?.toLowerCase();
    if (token === undefined || !QUALIFIERS.has(token)) break;
    index -= 1;
  }
  const word = tokens[index]?.toLowerCase();
  return word !== undefined && SIGN_WORDS.has(word);
}

function followsRoadWord(before: string): boolean {
  const word = words(before.slice(-30)).at(-1)?.toLowerCase();
  return word !== undefined && ROAD_WORDS.has(word);
}

function joinsList(gap: string): boolean {
  if (/[.;:]/u.test(gap)) return false;
  const tokens = words(gap);
  return tokens.length <= 3 && tokens.every((token) => JOINERS.has(token.toLowerCase()));
}

export function findSignMentions(text: string): SignMention[] {
  const line = CODE_LINE.exec(text.trim());
  if (line?.[1]) {
    const start = text.indexOf(line[1]);
    return [{ start, end: start + line[1].length, text: line[1], code: normalise(line[1]) }];
  }
  const mentions: SignMention[] = [];
  let previousEnd = -1;
  for (const match of text.matchAll(CODE)) {
    const start = match.index;
    const end = start + match[0].length;
    const before = text.slice(0, start);
    const code = normalise(match[0]);
    const inList = previousEnd >= 0 && joinsList(text.slice(previousEnd, start));
    const isSign =
      !followsRoadWord(before) &&
      (!AMBIGUOUS.has(code) || inList || followsSignWord(before) || ENTRY_START.test(before));
    if (isSign) {
      mentions.push({ start, end, text: match[0], code });
      previousEnd = end;
    } else {
      previousEnd = -1;
    }
  }
  return mentions;
}

const normalise = (code: string) => code.replace(/[ .]/gu, "");
