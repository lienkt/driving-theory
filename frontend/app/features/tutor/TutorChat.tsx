import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { components } from "~/api/schema";
import type { Language } from "~/i18n/languages";
import { createApiClient } from "~/lib/api";
import { lessonPath, signPath } from "~/lib/paths";

type TutorAnswer = components["schemas"]["TutorAnswer"];
interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  sources?: TutorAnswer["sources"];
  hasSufficientContext?: boolean;
}

interface TutorChatProps {
  lang: Language;
}

export function TutorChat({ lang }: TutorChatProps) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const examples = [
    {
      question: t("tutor.examplePriority"),
      href: lessonPath(lang, "title-2", "priority-and-manoeuvres"),
      source: t("tutor.lessonSource", { lesson: t("tutor.priorityLesson") }),
    },
    {
      question: t("tutor.exampleZipper"),
      href: lessonPath(lang, "title-2", "priority-and-manoeuvres"),
      source: t("tutor.lessonSource", { lesson: t("tutor.priorityLesson") }),
    },
    {
      question: t("tutor.exampleTrafficLight"),
      href: lessonPath(lang, "title-3", "traffic-signals"),
      source: t("tutor.lessonSource", { lesson: t("tutor.signalsLesson") }),
    },
    {
      question: t("tutor.exampleSignB17"),
      href: signPath(lang, "b", "b17"),
      source: t("tutor.signSource", { sign: "B17" }),
    },
    {
      question: t("tutor.exampleSignB5"),
      href: signPath(lang, "b", "b5"),
      source: t("tutor.signSource", { sign: "B5" }),
    },
  ];

  async function submitQuestion(value: string) {
    const trimmed = value.trim();
    if (!trimmed || busy) return;
    setQuestion("");
    setError(null);
    const history = messages.slice(-8).map(({ role, content }) => ({ role, content }));
    setMessages((current) => [...current, { role: "user", content: trimmed }]);
    setBusy(true);
    try {
      const { data, response } = await createApiClient().POST("/api/v1/tutor/ask", {
        body: { question: trimmed, language: lang, history },
      });
      if (!response.ok || !data) throw new Error("tutor_request_failed");
      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content: data.hasSufficientContext ? data.answer : t("tutor.insufficient"),
          sources: data.sources,
          hasSufficientContext: data.hasSufficientContext,
        },
      ]);
    } catch {
      setError(t("tutor.error"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div
      className="fixed right-4 bottom-4 z-[100] flex flex-col items-end gap-3 sm:right-6 sm:bottom-6"
      style={{
        right: "max(1rem, env(safe-area-inset-right))",
        bottom: "max(1rem, env(safe-area-inset-bottom))",
      }}
    >
      {open && (
        <section
          aria-label={t("tutor.title")}
          aria-modal="false"
          className="surface flex h-[min(72vh,640px)] w-[calc(100vw-2rem)] max-w-[420px] flex-col overflow-hidden shadow-xl"
          role="dialog"
        >
          <header className="flex items-center justify-between gap-3 bg-sign-blue px-4 py-3 text-white">
            <div>
              <h2 className="font-display text-lg font-extrabold">{t("tutor.title")}</h2>
              <p className="text-xs text-white/85">{t("tutor.subtitle")}</p>
            </div>
            <button
              type="button"
              onClick={() => {
                setOpen(false);
              }}
              aria-label={t("tutor.close")}
              className="flex size-10 items-center justify-center rounded-full text-xl hover:bg-white/15"
            >
              ×
            </button>
          </header>

          <div className="flex-1 space-y-3 overflow-y-auto p-3" aria-live="polite">
            {messages.length === 0 ? (
              <div className="space-y-3 rounded-xl bg-chip p-4 text-sm text-ink">
                <p>{t("tutor.empty")}</p>
                <div className="space-y-2">
                  <p className="text-xs font-bold uppercase tracking-wide text-muted">
                    {t("tutor.examplesHeading")}
                  </p>
                  {examples.map((example) => (
                    <div
                      className="rounded-xl border border-line bg-white px-3 py-2"
                      key={example.question}
                    >
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => {
                          void submitQuestion(example.question);
                        }}
                        className="w-full text-left text-sm font-medium hover:text-sign-blue disabled:opacity-50"
                      >
                        {example.question}
                      </button>
                      <a
                        href={example.href}
                        className="mt-1 inline-block text-xs font-semibold text-sign-blue underline underline-offset-2"
                      >
                        {example.source}
                      </a>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((message, index) => (
                <article
                  key={`${message.role}-${String(index)}`}
                  className={`max-w-[92%] rounded-2xl px-3 py-2.5 text-sm ${
                    message.role === "user"
                      ? "ml-auto bg-sign-blue text-white"
                      : "mr-auto bg-chip text-ink"
                  }`}
                >
                  <p className="whitespace-pre-wrap">{message.content}</p>
                  {message.role === "assistant" &&
                    message.sources &&
                    message.sources.length > 0 && (
                      <div className="mt-3 border-t border-line pt-2 text-xs text-ink">
                        <h3 className="mb-1 font-bold">{t("tutor.sources")}</h3>
                        <ol className="list-inside list-decimal space-y-1">
                          {message.sources.map((source, sourceIndex) => {
                            return (
                              <li key={`${source.contentId}-${String(sourceIndex)}`}>
                                {source.navigationUrl ? (
                                  <a
                                    href={source.navigationUrl}
                                    className="font-semibold text-sign-blue underline underline-offset-2"
                                  >
                                    {source.title}
                                  </a>
                                ) : (
                                  <span className="font-semibold">{source.title}</span>
                                )}
                                {source.sourceUrl && (
                                  <a
                                    href={source.sourceUrl}
                                    target="_blank"
                                    rel="noreferrer"
                                    className="ml-2 text-sign-blue underline underline-offset-2"
                                  >
                                    {t("tutor.officialText")}
                                  </a>
                                )}
                                {source.legalArticle && (
                                  <span className="ml-1 text-muted">
                                    {t("tutor.article", { article: source.legalArticle })}
                                    {!source.legalArticleVerified && (
                                      <> · {t("tutor.articleUnverified")}</>
                                    )}
                                  </span>
                                )}
                              </li>
                            );
                          })}
                        </ol>
                      </div>
                    )}
                </article>
              ))
            )}
            {busy && (
              <p
                className="mr-auto rounded-2xl bg-chip px-3 py-2.5 text-sm text-muted"
                role="status"
              >
                {t("tutor.thinking")}
              </p>
            )}
            {error && (
              <p className="rounded-lg bg-red-50 p-3 text-sm text-red-800" role="alert">
                {error}
              </p>
            )}
          </div>

          <form
            className="flex items-end gap-2 border-t border-line bg-white p-3"
            onSubmit={(event) => {
              event.preventDefault();
              void submitQuestion(question);
            }}
          >
            <label className="sr-only" htmlFor="tutor-question">
              {t("tutor.inputLabel")}
            </label>
            <textarea
              id="tutor-question"
              value={question}
              onChange={(event) => {
                setQuestion(event.target.value.slice(0, 1_000));
              }}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  void submitQuestion(question);
                }
              }}
              maxLength={1_000}
              rows={2}
              placeholder={t("tutor.placeholder")}
              className="min-h-11 flex-1 resize-none rounded-xl border border-line px-3 py-2 text-sm focus:border-sign-blue focus:outline-none"
            />
            <button
              type="submit"
              disabled={busy || question.trim().length < 3}
              className="min-h-11 rounded-xl bg-sign-blue px-4 py-2 text-sm font-bold text-white disabled:cursor-not-allowed disabled:opacity-50"
            >
              {t("tutor.send")}
            </button>
          </form>
        </section>
      )}
      <button
        type="button"
        onClick={() => {
          setOpen((value) => !value);
        }}
        aria-expanded={open}
        aria-label={open ? t("tutor.close") : t("tutor.open")}
        className={`tutor-chat-launcher flex min-h-14 items-center gap-2 rounded-full border-2 border-white bg-sign-blue px-5 text-sm font-bold text-white shadow-xl ring-2 ring-sign-blue/20 hover:bg-sign-blue-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sign-blue ${open ? "" : "tutor-chat-launcher-attention"}`}
      >
        <svg aria-hidden="true" className="size-6 flex-none" fill="none" viewBox="0 0 24 24">
          <path
            d="M5 5.75A2.75 2.75 0 0 1 7.75 3h8.5A2.75 2.75 0 0 1 19 5.75v6.5A2.75 2.75 0 0 1 16.25 15H11l-4.5 4v-4.1A2.75 2.75 0 0 1 5 12.25z"
            stroke="currentColor"
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth="1.8"
          />
          <path
            d="M8.5 8.5h7m-7 3h4"
            stroke="currentColor"
            strokeLinecap="round"
            strokeWidth="1.8"
          />
        </svg>
        {open ? t("tutor.close") : t("tutor.open")}
      </button>
    </div>
  );
}
