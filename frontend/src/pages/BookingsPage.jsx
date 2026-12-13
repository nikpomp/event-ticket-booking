import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import ConfirmDialog from "../components/ConfirmDialog.jsx";
import Ticket from "../components/Ticket.jsx";
import { useToast } from "../components/Toast.jsx";
import { Button, ErrorNote } from "../components/ui.jsx";
import { formatDateTime, formatMoney } from "../format";

export default function BookingsPage() {
  const toast = useToast();
  const [bookings, setBookings] = useState(null);
  const [error, setError] = useState("");
  const [cancelling, setCancelling] = useState(null);

  const load = useCallback(async () => {
    try {
      setBookings(await api("/bookings/me"));
    } catch (err) {
      setError(err.message);
      setBookings([]);
    }
  }, []);
  useEffect(() => {
    load();
  }, [load]);

  async function cancel() {
    await api(`/bookings/${cancelling.id}/cancel`, { method: "POST" });
    setCancelling(null);
    toast("Booking cancelled. Your tickets went back on sale.");
    load();
  }

  return (
    <main className="mx-auto max-w-5xl px-4 py-8">
      <h1 className="text-4xl font-extrabold sm:text-5xl">My bookings</h1>
      <div className="mt-6 space-y-5">
        <ErrorNote>{error}</ErrorNote>
        {bookings === null && <p className="text-ink-soft">Loading your bookings…</p>}
        {bookings?.length === 0 && !error && (
          <p className="rounded-2xl bg-card p-6 text-ink-soft">
            You haven't booked anything yet. <Link to="/" className="font-semibold text-action underline">Find an event</Link>
          </p>
        )}
        {bookings?.map((b) => {
          const cancelled = b.status === "cancelled";
          return (
            <div key={b.id} className={cancelled ? "opacity-60" : ""}>
              <Ticket
                event={{ ...b.event, price: b.total_price }}
                showSeats={false}
                priceLabel="Total paid"
                footer={
                  <p className="mt-1 text-sm">
                    <span className="font-semibold">{b.tickets} ticket{b.tickets > 1 ? "s" : ""}</span>
                    <span className="text-ink-soft"> · booked {formatDateTime(b.booked_at)}</span>
                  </p>
                }
              >
                <p className={`text-sm font-semibold ${cancelled ? "text-danger" : "text-ok"}`}>
                  {cancelled ? "Cancelled" : "Confirmed"}
                </p>
                {b.can_cancel && (
                  <Button variant="danger" onClick={() => setCancelling(b)} aria-label={`Cancel booking for ${b.event.name}`}>
                    Cancel
                  </Button>
                )}
              </Ticket>
            </div>
          );
        })}
      </div>
      {cancelling && (
        <ConfirmDialog
          title="Cancel this booking?"
          message={`${cancelling.tickets} ticket${cancelling.tickets > 1 ? "s" : ""} for ${cancelling.event.name} (${formatMoney(cancelling.total_price)}) will be released.`}
          confirmLabel="Cancel booking"
          onClose={() => setCancelling(null)}
          onConfirm={cancel}
        />
      )}
    </main>
  );
}
