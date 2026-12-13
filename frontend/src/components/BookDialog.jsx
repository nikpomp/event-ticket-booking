import { useState } from "react";
import { formatMoney } from "../format";
import Dialog from "./Dialog.jsx";
import { Button, ErrorNote, Field, inputClass } from "./ui.jsx";

/** Lets the user pick how many tickets to book. Validates against the seats left. */
export default function BookDialog({ event, onClose, onConfirm }) {
  const [tickets, setTickets] = useState(1);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const valid = Number.isInteger(tickets) && tickets >= 1 && tickets <= event.seats_available;
  const total = valid ? formatMoney(Number(event.price) * tickets) : formatMoney(0);

  async function submit(e) {
    e.preventDefault();
    if (!valid) return;
    setBusy(true);
    setError("");
    try {
      await onConfirm(tickets);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <Dialog title={`Book ${event.name}`} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <Field label="Number of tickets" hint={`${event.seats_available} seats left at ${formatMoney(event.price)} each`}>
          <input
            type="number"
            min={1}
            max={event.seats_available}
            step={1}
            value={Number.isNaN(tickets) ? "" : tickets}
            onChange={(e) => setTickets(e.target.value === "" ? NaN : Number(e.target.value))}
            className={inputClass}
          />
        </Field>
        {!valid && (
          <p role="alert" className="text-sm text-danger">
            Enter a whole number from 1 to {event.seats_available}.
          </p>
        )}
        <p className="flex items-baseline justify-between border-t border-dashed border-line pt-3">
          <span className="text-sm text-ink-soft">Total</span>
          <span className="font-display text-2xl font-extrabold">{total}</span>
        </p>
        <ErrorNote>{error}</ErrorNote>
        <div className="flex justify-end gap-2">
          <Button type="button" variant="ghost" onClick={onClose}>Cancel</Button>
          <Button type="submit" disabled={!valid || busy}>{busy ? "Booking…" : "Confirm booking"}</Button>
        </div>
      </form>
    </Dialog>
  );
}
