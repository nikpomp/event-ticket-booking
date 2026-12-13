import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import BookDialog from "../components/BookDialog.jsx";
import Ticket, { unavailableReason } from "../components/Ticket.jsx";
import { useToast } from "../components/Toast.jsx";
import { Button, ErrorNote, inputClass } from "../components/ui.jsx";
import { CATEGORIES, formatMoney, localInputToIso } from "../format";

const NO_FILTERS = { name: "", venue: "", category: "", date_from: "", date_to: "", min_price: "", max_price: "" };

/** Turn the form state into API query params (dates converted from local time to UTC). */
export function toSearchParams(filters) {
  const params = { ...filters };
  ["date_from", "date_to"].forEach((k) => {
    params[k] = filters[k] ? localInputToIso(filters[k]) : "";
  });
  return params;
}

export default function EventsPage() {
  const toast = useToast();
  const [filters, setFilters] = useState(NO_FILTERS);
  const [events, setEvents] = useState(null);
  const [error, setError] = useState("");
  const [booking, setBooking] = useState(null);

  const filtering = Object.values(filters).some(Boolean);

  const load = useCallback(async () => {
    try {
      const data = filtering
        ? await api("/events/search", { params: toSearchParams(filters) })
        : await api("/events");
      setEvents(data);
      setError("");
    } catch (err) {
      setError(err.message);
      setEvents([]);
    }
  }, [filters, filtering]);

  // Debounce so typing in the search box doesn't fire a request per keystroke.
  useEffect(() => {
    const t = setTimeout(load, 250);
    return () => clearTimeout(t);
  }, [load]);

  const set = (key) => (e) => setFilters({ ...filters, [key]: e.target.value });

  async function confirmBooking(tickets) {
    const result = await api(`/events/${booking.id}/book`, { method: "POST", body: { tickets } });
    setBooking(null);
    toast(`Booked ${result.tickets} ticket${result.tickets > 1 ? "s" : ""} for ${formatMoney(result.total_price)}`);
    load();
  }

  return (
    <main className="mx-auto max-w-5xl px-4 py-8">
      <h1 className="text-4xl font-extrabold sm:text-5xl">Upcoming events</h1>

      <form
        onSubmit={(e) => e.preventDefault()}
        className="mt-6 grid gap-3 rounded-2xl bg-card p-4 sm:grid-cols-2 lg:grid-cols-4"
        aria-label="Search and filter events"
      >
        <input aria-label="Event name" placeholder="Search by event name" className={inputClass} value={filters.name} onChange={set("name")} />
        <input aria-label="Venue" placeholder="Venue" className={inputClass} value={filters.venue} onChange={set("venue")} />
        <select aria-label="Category" className={inputClass} value={filters.category} onChange={set("category")}>
          <option value="">All categories</option>
          {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <div className="flex gap-2">
          <input aria-label="Minimum price" type="number" min="0" placeholder="Min price" className={inputClass} value={filters.min_price} onChange={set("min_price")} />
          <input aria-label="Maximum price" type="number" min="0" placeholder="Max price" className={inputClass} value={filters.max_price} onChange={set("max_price")} />
        </div>
        <label className="text-xs text-ink-soft">
          From
          <input type="datetime-local" className={`${inputClass} mt-1`} value={filters.date_from} onChange={set("date_from")} />
        </label>
        <label className="text-xs text-ink-soft">
          To
          <input type="datetime-local" className={`${inputClass} mt-1`} value={filters.date_to} onChange={set("date_to")} />
        </label>
        <div className="flex items-end sm:col-span-2 lg:justify-end">
          <Button type="button" variant="ghost" disabled={!filtering} onClick={() => setFilters(NO_FILTERS)}>
            Clear filters
          </Button>
        </div>
      </form>

      <div className="mt-6 space-y-5" aria-live="polite">
        <ErrorNote>{error}</ErrorNote>
        {events === null && <p className="text-ink-soft">Loading events…</p>}
        {events?.length === 0 && !error && (
          <p className="rounded-2xl bg-card p-6 text-ink-soft">
            {filtering ? "No events match these filters. Try widening the price or date range." : "No upcoming events yet. Check back soon."}
          </p>
        )}
        {events?.map((event) => {
          const reason = unavailableReason(event);
          return (
            <Ticket key={event.id} event={event}>
              <Button disabled={Boolean(reason)} onClick={() => setBooking(event)} aria-label={`Book ${event.name}`}>
                {reason || "Book"}
              </Button>
            </Ticket>
          );
        })}
      </div>

      {booking && <BookDialog event={booking} onClose={() => setBooking(null)} onConfirm={confirmBooking} />}
    </main>
  );
}
