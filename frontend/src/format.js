const CURRENCY = import.meta.env?.VITE_CURRENCY || "USD";

export const formatMoney = (value) =>
  new Intl.NumberFormat(undefined, { style: "currency", currency: CURRENCY }).format(Number(value));

export const formatDateTime = (iso) =>
  new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(new Date(iso));

export const dateParts = (iso) => {
  const d = new Date(iso);
  return {
    day: d.getDate(),
    month: new Intl.DateTimeFormat(undefined, { month: "short" }).format(d),
    time: new Intl.DateTimeFormat(undefined, { timeStyle: "short" }).format(d),
    weekday: new Intl.DateTimeFormat(undefined, { weekday: "short" }).format(d),
  };
};

export const hasStarted = (iso, now = Date.now()) => new Date(iso).getTime() <= now;

/** Convert an <input type="datetime-local"> value (local time) to an ISO string in UTC. */
export const localInputToIso = (value) => new Date(value).toISOString();

/** Convert an ISO string to the value format <input type="datetime-local"> expects. */
export const isoToLocalInput = (iso) => {
  const d = new Date(iso);
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
};

export const CATEGORY_COLORS = {
  concert: "var(--color-concert)",
  conference: "var(--color-conference)",
  sports: "var(--color-sports)",
  theatre: "var(--color-theatre)",
};
export const categoryColor = (category) => CATEGORY_COLORS[category] || "var(--color-other)";
export const CATEGORIES = ["concert", "conference", "sports", "theatre"];
