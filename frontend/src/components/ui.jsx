/** Small shared form/button primitives so styling lives in one place. */
export const inputClass =
  "w-full rounded-lg border border-line bg-white px-3 py-2 text-sm text-ink placeholder:text-ink-soft/70 focus:border-action";

export function Field({ label, children, hint }) {
  return (
    <label className="block text-sm font-medium">
      <span className="mb-1 block">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs font-normal text-ink-soft">{hint}</span>}
    </label>
  );
}

const variants = {
  primary: "bg-action text-white hover:bg-action-dark disabled:bg-line disabled:text-ink-soft",
  ghost: "border border-line bg-white text-ink hover:border-ink disabled:text-ink-soft",
  danger: "border border-danger/40 bg-white text-danger hover:bg-danger hover:text-white",
};

export function Button({ variant = "primary", className = "", ...props }) {
  return (
    <button
      className={`rounded-lg px-4 py-2 text-sm font-semibold transition-colors disabled:cursor-not-allowed ${variants[variant]} ${className}`}
      {...props}
    />
  );
}

export function ErrorNote({ children }) {
  if (!children) return null;
  return (
    <p role="alert" className="rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger">
      {children}
    </p>
  );
}
