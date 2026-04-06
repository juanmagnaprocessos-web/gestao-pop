import { NavLink, useLocation } from "react-router-dom";
import {
  LayoutDashboard,
  FolderOpen,
  FileText,
  CalendarDays,
  Settings,
  LogOut,
  ChevronLeft,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useState } from "react";
import magnaLogo from "@/assets/magna-logo.png";

const navItems = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard, interno: true },
  { to: "/processos", label: "Processos", icon: FolderOpen, interno: false },
  { to: "/solicitacoes", label: "Solicitações", icon: FileText, interno: true },
  { to: "/calendario", label: "Calendário", icon: CalendarDays, interno: true },
  { to: "/configuracoes", label: "Configurações", icon: Settings, interno: true },
];

interface AppSidebarProps {
  onLogout: () => void;
  userName?: string;
  externo?: boolean;
}

export function AppSidebar({ onLogout, userName, externo = false }: AppSidebarProps) {
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();
  const itensVisiveis = externo ? navItems.filter((i) => !i.interno) : navItems;

  return (
    <aside
      className={cn(
        "flex flex-col border-r border-sidebar-border bg-sidebar transition-all duration-300 h-screen sticky top-0",
        collapsed ? "w-[72px]" : "w-[260px]"
      )}
    >
      {/* Logo */}
      <div className="flex items-center gap-3 px-4 py-5 border-b border-sidebar-border">
        <img src={magnaLogo} alt="Magna Proteção" className="h-8 w-auto" />
        {!collapsed && (
          <div className="flex flex-col min-w-0">
            <span className="text-sm font-display font-bold text-foreground truncate">
              Magna Proteção
            </span>
            <span className="text-[11px] text-muted-foreground truncate">
              Gestão de POPs
            </span>
          </div>
        )}
      </div>

      {/* Navigation */}
      <nav className="flex-1 py-4 px-2 space-y-1">
        {itensVisiveis.map(({ to, label, icon: Icon }) => {
          const isActive = location.pathname.startsWith(to);
          return (
            <NavLink
              key={to}
              to={to}
              className={cn(
                "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                isActive
                  ? "bg-primary text-primary-foreground shadow-sm"
                  : "text-sidebar-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground"
              )}
            >
              <Icon className="h-[18px] w-[18px] shrink-0" />
              {!collapsed && <span>{label}</span>}
            </NavLink>
          );
        })}
      </nav>

      {/* User / Logout */}
      <div className="border-t border-sidebar-border p-3 space-y-2">
        {!collapsed && userName && (
          <div className="px-3 py-1.5">
            <p className="text-xs text-muted-foreground">Conectado como</p>
            <p className="text-sm font-medium text-foreground truncate">{userName}</p>
          </div>
        )}
        <button
          onClick={onLogout}
          className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium text-sidebar-foreground hover:bg-destructive/10 hover:text-destructive transition-colors w-full"
        >
          <LogOut className="h-[18px] w-[18px] shrink-0" />
          {!collapsed && <span>Sair</span>}
        </button>
      </div>

      {/* Collapse toggle */}
      <button
        onClick={() => setCollapsed(!collapsed)}
        className="absolute -right-3 top-20 h-6 w-6 rounded-full border border-border bg-card flex items-center justify-center shadow-sm hover:bg-accent transition-colors"
      >
        <ChevronLeft
          className={cn(
            "h-3.5 w-3.5 text-muted-foreground transition-transform",
            collapsed && "rotate-180"
          )}
        />
      </button>
    </aside>
  );
}
