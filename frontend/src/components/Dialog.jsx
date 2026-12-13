import { useEffect, useRef } from "react";

/** Accessible modal: closes on Escape or backdrop click, returns focus to the opener. */
export default function Dialog({ title, onClose, children, wide = false }) {
  const panelRef = useRef(null);

  useEffect(() => {
    const opener = document.activeElement;
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    panelRef.current?.querySelector("input, select, button")?.focus();
    return () => {
      document.removeEventListener("keydown", onKey);
      opener?.focus?.();
    };
  }, [onClose]);

  return (
    <div
      className="fixed inset-0 z-40 grid place-items-center overflow-y-auto bg-ink/50 p-4"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-label={title}
        className={`dialog-in w-full ${wide ? "max-w-2xl" : "max-w-md"} rounded-2xl bg-card p-6 shadow-2xl`}
      >
        <h2 className="mb-4 text-2xl font-bold">{title}</h2>
        {children}
      </div>
    </div>
  );
}
