import { categoryColor, dateParts, formatMoney, hasStarted } from "../format";

/** Why a ticket can't be booked right now, or null if it can. */
export function unavailableReason(event, now = Date.now()) {
  if (hasStarted(event.starts_at, now)) return "Already started";
  if (event.seats_available <= 0) return "Sold out";
  return null;
}

/** One event drawn as a ticket. `children` renders in the stub (the action area). */
export default function Ticket({ event, children, footer, showSeats = true, priceLabel }) {
  const when = dateParts(event.starts_at);
  const color = categoryColor(event.category);
  const seatsLow = event.seats_available > 0 && event.seats_available <= 10;

  return (
    <article className="ticket" aria-label={event.name}>
      <div className="flex gap-4 p-5">
        <div
          className="flex h-20 w-16 shrink-0 flex-col items-center justify-center rounded-xl text-white"
          style={{ background: color }}
          aria-hidden="true"
        >
          <span className="text-xs font-semibold">{when.month}</span>
          <span className="font-display text-3xl font-extrabold leading-none">{when.day}</span>
          <span className="text-xs">{when.weekday}</span>
        </div>
        <div className="min-w-0">
          <p className="text-sm font-semibold capitalize" style={{ color }}>
            {event.category}
            <span className="font-normal text-ink-soft"> · {event.code}</span>
          </p>
          <h3 className="text-xl font-bold leading-tight">{event.name}</h3>
          <p className="mt-1 text-sm text-ink-soft">
            {event.venue}, {when.weekday} {when.day} {when.month} at {when.time}
          </p>
          {footer}
          {showSeats && (
            <p className={`mt-2 text-sm ${seatsLow ? "font-semibold text-danger" : "text-ink-soft"}`}>
              {event.seats_available <= 0 ? "No seats left" : `${event.seats_available} seats left`}
            </p>
          )}
        </div>
      </div>
      <div className="ticket-stub flex flex-col items-start justify-center gap-3 p-5">
        <div>
          {priceLabel && <p className="text-xs text-ink-soft">{priceLabel}</p>}
          <p className="font-display text-2xl font-extrabold">{formatMoney(event.price)}</p>
        </div>
        {children}
      </div>
    </article>
  );
}
