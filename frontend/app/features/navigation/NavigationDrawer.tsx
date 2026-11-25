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
      className="m-0 h-full max-h-none w-80 max-w-[85vw] bg-white p-0 backdrop:bg-black/40 lg:hidden"
    >
      {open && (
        <div className="h-full overflow-y-auto p-3">
          <div className="mb-2 flex justify-end">
            <button
              type="button"
              onClick={onClose}
              aria-label={t("nav.closeMenu")}
              className="rounded px-3 py-1 text-xl leading-none hover:bg-gray-100"
            >
              <span aria-hidden="true">×</span>
            </button>
          </div>
          {children}
        </div>
      )}
    </dialog>
  );
}
