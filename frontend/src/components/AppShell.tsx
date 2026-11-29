import { NavLink, Outlet } from "react-router-dom";
import { BrandMark } from "./BrandMark";
import { useAuth } from "../auth/AuthContext";

const links = [
  { to: "/app", label: "Overview", end: true },
  { to: "/app/scans/new", label: "New scan", end: false },
  { to: "/app/scans", label: "History", end: true },
  { to: "/app/compare", label: "Compare", end: false },
  { to: "/app/settings", label: "Account", end: false },
];

export function AppShell() {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen">
      <header className="border-b border-ink-700 bg-ink-900/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-3">
          <BrandMark />
          <nav className="flex flex-wrap items-center gap-1 text-sm">
            {links.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end={link.end}
                className={({ isActive }) =>
                  `rounded-sm px-3 py-1.5 ${isActive ? "bg-ink-700 text-mist-100" : "text-mist-400 hover:text-mist-100"}`
                }
              >
                {link.label}
              </NavLink>
            ))}
          </nav>
          <div className="flex items-center gap-3 text-sm text-mist-400">
            <span className="hidden sm:inline">{user?.email}</span>
            <button
              type="button"
              onClick={() => void logout()}
              className="rounded-sm border border-ink-600 px-3 py-1.5 text-mist-200 hover:border-mist-400"
            >
              Log out
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8">
        <Outlet />
      </main>
    </div>
  );
}