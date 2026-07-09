import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../auth";

const links = [
  { to: "/app", end: true, label: "Overview" },
  { to: "/app/keys", end: false, label: "API keys" },
  { to: "/app/playground", end: false, label: "Playground" },
  { to: "/app/analytics", end: false, label: "Analytics" },
];

export function DashboardLayout() {
  const { user, logout } = useAuth();

  return (
    <div className="console">
      <aside className="console-side">
        <div className="console-brand">RateShield</div>
        <nav className="console-nav">
          {links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end={link.end}
              className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}
            >
              {link.label}
            </NavLink>
          ))}
        </nav>
        <div className="console-user">
          <div>
            <strong>{user?.name}</strong>
            <span>{user?.email}</span>
          </div>
          <button type="button" className="btn btn-ghost btn-sm" onClick={logout}>
            Sign out
          </button>
        </div>
      </aside>
      <main className="console-main">
        <Outlet />
      </main>
    </div>
  );
}
