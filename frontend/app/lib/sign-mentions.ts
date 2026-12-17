/**
 * Sign codes a lesson mentions: "sign F19", "signs F1, F1a or F1b", "le signal C43",
 * "het verkeersbord C3", "biển báo D9", "panels M2 to M5", and the code lines of the sign
 * list ("F 19", "(F77"). A code counts only after a word for a sign, or in a list that
 * starts with one, so "licence category C1" and "vehicle category N2" stay plain text.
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

const words = (text: string) => text.split(/[\s(),/]+/u).filter(Boolean);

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
    const inList = previousEnd >= 0 && joinsList(text.slice(previousEnd, start));
    if (inList || followsSignWord(text.slice(0, start))) {
      mentions.push({ start, end, text: match[0], code: normalise(match[0]) });
      previousEnd = end;
    } else {
      previousEnd = -1;
    }
  }
  return mentions;
}

const normalise = (code: string) => code.replace(/[ .]/gu, "");
