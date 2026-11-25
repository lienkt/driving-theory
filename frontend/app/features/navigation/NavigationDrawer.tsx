import { type ReactNode, useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";

interface NavigationDrawerProps {
  open: boolean;
  onClose: () => void;
  children: ReactNode;
}

/**
 * Mobile sidebar. A modal <dialog> gives focus trapping, Esc to close and an inert
 * page behind it natively. Its content is only rendered while open, so the
 * pre-rendered HTML holds one navigation, not two.
 */
export function NavigationDrawer({ open, onClose, children }: NavigationDrawerProps) {
  const { t } = useTranslation();
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const element = dialog.current;
    if (!element) return;
    if (open && !element.open) element.showModal();
    if (!open && element.open) element.close();
  }, [open]);

  return (
    <dialog
      ref={dialog}
      id="navigation-drawer"
      aria-label={t("nav.chapters")}
      onClose={onClose}
      onClick={(event) => {
        // A click on the dialog itself (not its content) is a click on the backdrop.
        if (event.target === event.currentTarget) onClose();
      }}
      className="m-0 h-full max-h-none w-80 max-w-[85vw] bg-white p-0 text-ink backdrop:bg-asphalt/60 lg:hidden"
    >
      {open && (
        <div className="flex h-full flex-col">
          <div className="flex items-center justify-between gap-3 border-b border-line px-4 py-2">
            <span className="font-display text-xs font-bold tracking-[0.14em] text-muted uppercase">
              {t("nav.chapters")}
            </span>
            <button
              type="button"
              onClick={onClose}
              aria-label={t("nav.closeMenu")}
              className="flex size-11 items-center justify-center rounded-lg bg-chip text-ink hover:bg-line"
            >
              <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">
                <path
                  d="M4 4l10 10M14 4L4 14"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                />
              </svg>
            </button>
          </div>
          <div className="flex-1 overflow-y-auto p-3">{children}</div>
        </div>
      )}
    </dialog>
  );
}
