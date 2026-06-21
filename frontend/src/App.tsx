import { useState, type ReactNode } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Navigate,
} from "react-router-dom";
import {
  Network,
  Monitor,
  History,
  Settings,
  Menu,
  X,
} from "lucide-react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { useWebSocket } from "@/hooks/useWebSocket";

import Dashboard from "@/pages/Dashboard";
import DevicesPage from "@/pages/Devices";
import HistoryPage from "@/pages/History";
import SettingsPage from "@/pages/Settings";

// React Query client — global for the app.
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

// ---------- Nav link ----------
function NavLinkItem({ to, icon, label }: { to: string; icon: ReactNode; label: string }) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) =>
        cn(
          "flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors",
          isActive
            ? "bg-primary/10 text-primary"
            : "text-muted-foreground hover:bg-accent hover:text-foreground"
        )
      }
    >
      {icon}
      {label}
    </NavLink>
  );
}

// ---------- Layout ----------
function Layout() {
  useWebSocket();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [mobileMenu, setMobileMenu] = useState(false);

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Sidebar (desktop) */}
      <aside
        className={cn(
          "hidden lg:flex flex-col border-r bg-card transition-all duration-200",
          sidebarOpen ? "w-56" : "w-16"
        )}
      >
        <div className="flex h-14 items-center justify-between border-b px-3">
          {sidebarOpen && (
            <span className="text-sm font-bold flex items-center gap-1.5">
              <Network className="h-4 w-4 text-primary" /> NTM
            </span>
          )}
          <Button
            variant="ghost"
            size="icon"
            className="h-8 w-8"
            onClick={() => setSidebarOpen(!sidebarOpen)}
          >
            <Menu className="h-4 w-4" />
          </Button>
        </div>
        <nav className="flex-1 space-y-1 p-2">
          <NavLinkItem to="/" icon={<Network className="h-4 w-4" />} label={sidebarOpen ? "Dashboard" : ""} />
          <NavLinkItem to="/devices" icon={<Monitor className="h-4 w-4" />} label={sidebarOpen ? "Devices" : ""} />
          <NavLinkItem to="/history" icon={<History className="h-4 w-4" />} label={sidebarOpen ? "History" : ""} />
          <NavLinkItem to="/settings" icon={<Settings className="h-4 w-4" />} label={sidebarOpen ? "Settings" : ""} />
        </nav>
      </aside>

      {/* Mobile top bar */}
      <div className="flex flex-1 flex-col">
        <header className="flex h-14 items-center border-b px-4 lg:hidden">
          <Button
            variant="ghost"
            size="icon"
            className="h-8 w-8"
            onClick={() => setMobileMenu(!mobileMenu)}
          >
            {mobileMenu ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </Button>
          <span className="ml-2 text-sm font-bold">NTM</span>
        </header>

        {/* Mobile menu overlay */}
        {mobileMenu && (
          <nav className="flex flex-col gap-1 border-b bg-card p-3 lg:hidden">
            <NavLinkItem to="/" icon={<Network className="h-4 w-4" />} label="Dashboard" />
            <NavLinkItem to="/devices" icon={<Monitor className="h-4 w-4" />} label="Devices" />
            <NavLinkItem to="/history" icon={<History className="h-4 w-4" />} label="History" />
            <NavLinkItem to="/settings" icon={<Settings className="h-4 w-4" />} label="Settings" />
          </nav>
        )}

        {/* Main content area */}
        <main className="flex-1 overflow-auto p-4 lg:p-6">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/devices" element={<DevicesPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}

// ---------- App ----------
export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Layout />
      </BrowserRouter>
    </QueryClientProvider>
  );
}
