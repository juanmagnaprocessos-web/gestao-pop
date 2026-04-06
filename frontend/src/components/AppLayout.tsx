import { Outlet, useNavigate, useLocation } from "react-router-dom";
import { AppSidebar } from "./AppSidebar";
import { useAuth, isVisualizadorExterno } from "@/contexts/AuthContext";
import { useEffect } from "react";
import { Loader2 } from "lucide-react";

// Rotas permitidas para o visualizador externo (criado via link).
const ROTAS_EXTERNAS = ["/processos"];

export function AppLayout() {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, loading, logout } = useAuth();
  const externo = isVisualizadorExterno(user);

  useEffect(() => {
    if (!loading && !user) {
      navigate("/login");
      return;
    }
    // Visualizador externo so pode estar em rotas permitidas.
    if (!loading && user && externo) {
      const permitida = ROTAS_EXTERNAS.some((r) => location.pathname.startsWith(r));
      if (!permitida) {
        navigate("/processos", { replace: true });
      }
    }
  }, [loading, user, externo, navigate, location.pathname]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!user) return null;

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="flex min-h-screen bg-background">
      <AppSidebar
        onLogout={handleLogout}
        userName={user.nome || user.email}
        externo={externo}
      />
      <main className="flex-1 overflow-auto">
        <div className="p-6 lg:p-8 max-w-7xl mx-auto animate-fade-in">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
