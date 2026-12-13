import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";

const linkClass = ({ isActive }) =>
  `rounded-lg px-3 py-2 text-sm font-semibold ${isActive ? "bg-ink text-white" : "text-ink hover:bg-white"}`;

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <header className="border-b border-line bg-paper/90 backdrop-blur">
      <nav className="mx-auto flex max-w-5xl flex-wrap items-center gap-2 px-4 py-3" aria-label="Main">
        <NavLink to="/" className="mr-auto font-display text-2xl font-extrabold tracking-tight text-action">
          Stubs
        </NavLink>
        {user ? (
          <>
            <NavLink to="/" end className={linkClass}>Events</NavLink>
            <NavLink to="/bookings" className={linkClass}>My bookings</NavLink>
            {user.role === "admin" && <NavLink to="/admin" className={linkClass}>Manage events</NavLink>}
            <span className="hidden px-2 text-sm text-ink-soft sm:inline">{user.name}</span>
            <button
              onClick={() => {
                logout();
                navigate("/login");
              }}
              className="rounded-lg border border-line px-3 py-2 text-sm font-semibold hover:border-ink"
            >
              Log out
            </button>
          </>
        ) : (
          <>
            <NavLink to="/login" className={linkClass}>Log in</NavLink>
            <NavLink to="/register" className={linkClass}>Create account</NavLink>
          </>
        )}
      </nav>
    </header>
  );
}
