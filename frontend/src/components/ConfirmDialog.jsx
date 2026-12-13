import { useState } from "react";
import Dialog from "./Dialog.jsx";
import { Button, ErrorNote } from "./ui.jsx";

/** Asks before a destructive action; shows the server's error if it fails. */
export default function ConfirmDialog({ title, message, confirmLabel, onClose, onConfirm }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run() {
    setBusy(true);
    setError("");
    try {
      await onConfirm();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <Dialog title={title} onClose={onClose}>
      <div className="space-y-4">
        <p className="text-sm text-ink-soft">{message}</p>
        <ErrorNote>{error}</ErrorNote>
        <div className="flex justify-end gap-2">
          <Button variant="ghost" onClick={onClose}>Keep it</Button>
          <Button variant="danger" onClick={run} disabled={busy}>{busy ? "Working…" : confirmLabel}</Button>
        </div>
      </div>
    </Dialog>
  );
}
