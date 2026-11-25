import "@testing-library/jest-dom/vitest";

import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

// Testing Library only cleans up automatically with Vitest globals, which we don't use.
afterEach(() => {
  cleanup();
});

// jsdom has no modal <dialog> (showModal/close). This stand-in only toggles `open`
// and fires "close"; focus trapping and Esc are the browser's job.
HTMLDialogElement.prototype.showModal = function showModal(this: HTMLDialogElement) {
  this.setAttribute("open", "");
};
HTMLDialogElement.prototype.close = function close(this: HTMLDialogElement) {
  if (!this.hasAttribute("open")) return;
  this.removeAttribute("open");
  this.dispatchEvent(new Event("close"));
};
