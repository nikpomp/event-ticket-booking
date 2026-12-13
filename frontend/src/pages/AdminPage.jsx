import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import ConfirmDialog from "../components/ConfirmDialog.jsx";
import Dialog from "../components/Dialog.jsx";
import EventForm from "../components/EventForm.jsx";
import Ticket from "../components/Ticket.jsx";
import { useToast } from "../components/Toast.jsx";
import { Button, ErrorNote, Field, inputClass } from "../components/ui.jsx";

function AddSeatsDialog({ event, onClose, onSubmit }) {
  const [seats, setSeats] = useState("10");
  const [error, setError] = useState("");
  const valid = /^[1-9]\d*$/.test(seats);

  async function submit(e) {
    e.preventDefault();
    try {
      await onSubmit(Number(seats));
    } catch (err) {
      setError(err.message);
    }
  }
  return (
    <Dialog title={`Add seats to ${event.name}`} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <Field label="Seats to add" hint={`Currently ${event.seats_available} available`}>
          <input type="number" min="1" step="1" className={inputClass} value={seats} onChange={(e) => setSeats(e.target.value)} />
        </Field>
        <ErrorNote>{error}</ErrorNote>
        <div className="flex justify-end gap-2">
          <Button type="button" variant="ghost" onClick={onClose}>Cancel</Button>
          <Button type="submit" disabled={!valid}>Add seats</Button>
        </div>
      </form>
    </Dialog>
  );
}

export default function AdminPage() {
  const toast = useToast();
  const [events, setEvents] = useState(null);
  const [error, setError] = useState("");
  const [dialog, setDialog] = useState(null); // { type: "create" | "edit" | "seats" | "delete", event? }

  const load = useCallback(async () => {
    try {
      setEvents(await api("/events"));
    } catch (err) {
      setError(err.message);
      setEvents([]);
    }
  }, []);
  useEffect(() => {
    load();
  }, [load]);

  const close = () => setDialog(null);
  const done = (message) => {
    close();
    toast(message);
    load();
  };

  return (
    <main className="mx-auto max-w-5xl px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-4xl font-extrabold sm:text-5xl">Manage events</h1>
        <Button onClick={() => setDialog({ type: "create" })}>Add event</Button>
      </div>
      <div className="mt-6 space-y-5">
        <ErrorNote>{error}</ErrorNote>
        {events === null && <p className="text-ink-soft">Loading events…</p>}
        {events?.length === 0 && !error && (
          <p className="rounded-2xl bg-card p-6 text-ink-soft">No upcoming events. Add the first one.</p>
        )}
        {events?.map((event) => (
          <Ticket key={event.id} event={event}>
            <div className="flex flex-wrap gap-2">
              <Button variant="ghost" onClick={() => setDialog({ type: "edit", event })} aria-label={`Edit ${event.name}`}>Edit</Button>
              <Button variant="ghost" onClick={() => setDialog({ type: "seats", event })} aria-label={`Add seats to ${event.name}`}>Add seats</Button>
              <Button variant="danger" onClick={() => setDialog({ type: "delete", event })} aria-label={`Delete ${event.name}`}>Delete</Button>
            </div>
          </Ticket>
        ))}
      </div>

      {dialog?.type === "create" && (
        <EventForm
          onClose={close}
          onSubmit={async (body) => {
            await api("/events", { method: "POST", body });
            done("Event added");
          }}
        />
      )}
      {dialog?.type === "edit" && (
        <EventForm
          event={dialog.event}
          onClose={close}
          onSubmit={async (body) => {
            await api(`/events/${dialog.event.id}`, { method: "PUT", body });
            done("Event updated");
          }}
        />
      )}
      {dialog?.type === "seats" && (
        <AddSeatsDialog
          event={dialog.event}
          onClose={close}
          onSubmit={async (seats) => {
            await api(`/events/${dialog.event.id}/add-seats`, { method: "POST", body: { seats } });
            done(`Added ${seats} seats`);
          }}
        />
      )}
      {dialog?.type === "delete" && (
        <ConfirmDialog
          title={`Delete ${dialog.event.name}?`}
          message="This removes the event for everyone. Events that already have bookings can't be deleted."
          confirmLabel="Delete event"
          onClose={close}
          onConfirm={async () => {
            await api(`/events/${dialog.event.id}`, { method: "DELETE" });
            done("Event deleted");
          }}
        />
      )}
    </main>
  );
}
