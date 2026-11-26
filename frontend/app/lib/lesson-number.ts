export interface NumberedLessonTitle {
  reference: string;
  title: string;
}

/** Split a lesson title's statute reference from its readable topic label. */
export function numberedLessonTitle(title: string): NumberedLessonTitle | null {
  const separator = title.indexOf(" — ");
  if (separator < 0) return null;

  const reference = title
    .slice(0, separator)
    .replace(/^Titles? /, "")
    .replace(" · Articles ", " · Arts. ")
    .replace(" · Article ", " · Art. ")
    .replace(" · Chapters ", " · Chs. ")
    .replace(" & Chapter ", " · Ch. ");

  return { reference, title: title.slice(separator + 3) };
}
