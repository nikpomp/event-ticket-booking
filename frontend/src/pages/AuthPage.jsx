import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import { Button, ErrorNote, Field, inputClass } from "../components/ui.jsx";

/** One form for both log in and register; `mode` switches the fields and copy. */
export default function AuthPage({ mode }) {
  const registering = mode === "register";
  const { user, login, register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />;
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (registering) await register(form.name, form.email, form.password);
      else await login(form.email, form.password);
      navigate("/");
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto grid max-w-5xl gap-10 px-4 py-12 md:grid-cols-2 md:items-center">
      <div>
        <h1 className="text-5xl font-extrabold leading-[1.05] sm:text-6xl">Your seat is waiting.</h1>
        <p className="mt-4 max-w-md text-lg text-ink-soft">
          Browse upcoming concerts, conferences, matches and plays, and book in a few taps.
        </p>
      </div>
      <form onSubmit={submit} className="space-y-4 rounded-2xl bg-card p-6 shadow-[0_10px_24px_-14px_rgba(27,31,59,0.35)]">
        <h2 className="text-2xl font-bold">{registering ? "Create your account" : "Log in"}</h2>
        {registering && (
          <Field label="Name">
            <input required className={inputClass} value={form.name} onChange={set("name")} autoComplete="name" />
          </Field>
        )}
        <Field label="Email">
          <input required type="email" className={inputClass} value={form.email} onChange={set("email")} autoComplete="email" />
        </Field>
        <Field label="Password" hint={registering ? "At least 8 characters" : undefined}>
          <input
            required
            type="password"
            minLength={registering ? 8 : 1}
            className={inputClass}
            value={form.password}
            onChange={set("password")}
            autoComplete={registering ? "new-password" : "current-password"}
          />
        </Field>
        <ErrorNote>{error}</ErrorNote>
        <Button type="submit" disabled={busy} className="w-full">
          {busy ? "One moment…" : registering ? "Create account" : "Log in"}
        </Button>
        <p className="text-center text-sm text-ink-soft">
          {registering ? "Already have an account? " : "New here? "}
          <Link className="font-semibold text-action underline" to={registering ? "/login" : "/register"}>
            {registering ? "Log in" : "Create an account"}
          </Link>
        </p>
      </form>
    </main>
  );
}
