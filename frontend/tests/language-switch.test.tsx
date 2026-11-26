import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { I18nextProvider } from "react-i18next";
import { createRoutesStub, Outlet, useParams } from "react-router";
import { describe, expect, it } from "vitest";

import { AppShell } from "~/features/navigation/AppShell";
import { getI18n } from "~/i18n";
import { isLanguage } from "~/i18n/languages";
import LessonPage from "~/routes/lesson";

import { chapters } from "./fixtures";

// Like root.tsx: the i18n instance follows the URL's language.
function Root() {
  const { lang } = useParams();
  return (
    <I18nextProvider i18n={getI18n(isLanguage(lang) ? lang : "en")}>
      <Outlet />
    </I18nextProvider>
  );
}

function Layout() {
  const { lang } = useParams();
  return (
    <AppShell lang={isLanguage(lang) ? lang : "en"} chapters={chapters}>
      <Outlet />
    </AppShell>
  );
}

const lesson = (lang: "en" | "fr") => ({
  slug: "limits",
  position: 1,
  title: lang === "fr" ? "Les limites" : "Limits",
  metaDescription: "",
  bodyMd: lang === "fr" ? "## Vitesse\n\nTexte officiel." : "## Speed\n\nStudy guide.",
  regions: [],
  contentLang: lang,
  availableLangs: ["en", "fr"],
  chapter: { slug: "speed", title: lang === "fr" ? "La vitesse" : "Speed" },
  lawReferences: [],
});

describe("switching language (client-side navigation)", () => {
  it("shows the other language at once, without a reload", async () => {
    const Stub = createRoutesStub([
      {
        path: "/:lang",
        Component: Root,
        children: [
          {
            Component: Layout,
            children: [
              {
                path: ":chapter/:lesson",
                id: "routes/lesson",
                Component: LessonPage as never,
                loader: ({ params }) => ({
                  lang: params.lang,
                  lesson: lesson(params.lang === "fr" ? "fr" : "en"),
                }),
              },
            ],
          },
        ],
      },
    ]);
    const user = userEvent.setup();
    render(<Stub initialEntries={["/en/speed/limits"]} />);

    expect(await screen.findByRole("heading", { level: 1, name: "Limits" })).toBeVisible();
    await user.click(screen.getByRole("link", { name: "Français" }));

    expect(await screen.findByRole("heading", { level: 1, name: "Les limites" })).toBeVisible();
    expect(screen.getByText("Texte officiel.")).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "Chapitres" })).toBeInTheDocument();
    expect(screen.getByText("Sommaire")).toBeInTheDocument();
  });
});
