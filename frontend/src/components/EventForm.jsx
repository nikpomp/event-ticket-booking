import { useState } from "react";
import { CATEGORIES, isoToLocalInput, localInputToIso } from "../format";
import Dialog from "./Dialog.jsx";
import { Button, ErrorNote, Field, inputClass } from "./ui.jsx";

const empty = { code: "", name: "", venue: "", category: "concert", starts_at: "", price: "", seats_available: "" };

/** Create (no `event`) or edit (with `event`) form for admins. */
export default function EventForm({ event, onClose, onSubmit }) {
  const editing = Boolean(event);
  const [form, setForm] = useState(
    editing ? { ...event, starts_at: isoToLocalInput(event.starts_at), price: String(event.price) } : empty,
  );
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await onSubmit({
        code: form.code,
        name: form.name,
        venue: form.venue,
        category: form.category,
        starts_at: localInputToIso(form.starts_at),
        price: form.price,
        seats_available: Number(form.seats_available),
      });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <Dialog title={editing ? "Edit event" : "Add event"} onClose={onClose} wide>
      <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
        <Field label="Event code" hint="Must be unique, for example ROCK-2027">
          <input required className={inputClass} value={form.code} onChange={set("code")} maxLength={32} />
        </Field>
        <Field label="Name">
          <input required className={inputClass} value={form.name} onChange={set("name")} maxLength={200} />
        </Field>
        <Field label="Venue">
          <input required className={inputClass} value={form.venue} onChange={set("venue")} maxLength={200} />
        </Field>
        <Field label="Category">
          <select className={inputClass} value={form.category} onChange={set("category")}>
            {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </Field>
        <Field label="Date and time">
          <input required type="datetime-local" className={inputClass} value={form.starts_at} onChange={set("starts_at")} />
        </Field>
        <Field label="Ticket price">
          <input required type="number" min="0" step="0.01" className={inputClass} value={form.price} onChange={set("price")} />
        </Field>
        <Field label="Seats available">
          <input required type="number" min="0" step="1" className={inputClass} value={form.seats_available} onChange={set("seats_available")} />
        </Field>
        <div className="space-y-3 sm:col-span-2">
          <ErrorNote>{error}</ErrorNote>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" onClick={onClose}>Cancel</Button>
            <Button type="submit" disabled={busy}>{busy ? "Saving…" : editing ? "Save changes" : "Add event"}</Button>
          </div>
        </div>
      </form>
    </Dialog>
  );
}
