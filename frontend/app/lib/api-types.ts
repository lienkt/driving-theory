import type { components } from "~/api/schema";

// Short names for the generated API types (never hand-written: see `make gen-api`).
type Schemas = components["schemas"];

export type ChapterSummary = Schemas["ChapterSummary"];
export type ChapterDetail = Schemas["ChapterDetail"];
export type LessonSummary = Schemas["LessonSummary"];
export type LessonDetail = Schemas["LessonDetail"];
export type QuizResponse = Schemas["QuizResponse"];
export type QuizQuestion = Schemas["QuizQuestion"];
export type PageEntry = Schemas["PageEntry"];
export type SignCatalogue = Schemas["SignCatalogue"];
export type SignCategoryDetail = Schemas["SignCategoryDetail"];
export type SignDetail = Schemas["SignDetail"];
export type SignRef = Schemas["SignRef"];
export type PanelRule = Schemas["PanelRule"];
export type LawLink = Schemas["LawLink"];
