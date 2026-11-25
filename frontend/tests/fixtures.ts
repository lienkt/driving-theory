import type { ChapterDetail, ChapterSummary, PageEntry } from "~/lib/api-types";

// Placeholder test data shaped like the API responses; not real driving-theory content.

export const chapters: ChapterSummary[] = [
  {
    slug: "public-roads",
    position: 1,
    title: "Public roads",
    contentLang: "en",
    questionCount: 0,
    lessons: [],
  },
  {
    slug: "speed",
    position: 2,
    title: "Speed",
    contentLang: "en",
    questionCount: 3,
    lessons: [
      {
        slug: "limits",
        position: 1,
        title: "Limits",
        regions: [],
        contentLang: "en",
        availableLangs: ["en"],
      },
      {
        slug: "zones",
        position: 2,
        title: "Zones",
        regions: ["brussels"],
        contentLang: "en",
        availableLangs: ["en", "fr", "nl"],
      },
    ],
  },
];

export const speed: ChapterDetail = {
  slug: "speed",
  position: 2,
  title: "Speed",
  description: "About speed",
  contentLang: "en",
  availableLangs: ["en", "fr", "nl"],
  questionCount: 3,
  lessons: chapters[1]?.lessons ?? [],
};

export const pages: PageEntry[] = [
  { kind: "home", availableLangs: ["en", "fr", "nl"], updatedAt: "2026-11-25T10:00:00Z" },
  {
    kind: "chapter",
    chapterSlug: "speed",
    availableLangs: ["en", "fr", "nl"],
    updatedAt: "2026-11-25T10:00:00Z",
  },
  {
    kind: "lesson",
    chapterSlug: "speed",
    lessonSlug: "limits",
    availableLangs: ["en"],
    updatedAt: "2026-11-25T10:00:00Z",
  },
  { kind: "quiz", chapterSlug: "speed", availableLangs: ["en"], updatedAt: "2026-11-25T10:00:00Z" },
];
