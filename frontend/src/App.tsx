import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes, Navigate } from "react-router-dom";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { Toaster } from "@/components/ui/toaster";
import { TooltipProvider } from "@/components/ui/tooltip";
import { AuthProvider } from "@/contexts/AuthContext";
import { AppLayout } from "@/components/AppLayout";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Processos from "./pages/Processos";
import Solicitacoes from "./pages/Solicitacoes";
import Calendario from "./pages/Calendario";
import Usuarios from "./pages/Usuarios";
import FormularioPublico from "./pages/FormularioPublico";
import FluxogramaEditor from "./pages/FluxogramaEditor";
import NotFound from "./pages/NotFound";

const queryClient = new QueryClient();

const App = () => (
  <QueryClientProvider client={queryClient}>
    <AuthProvider>
      <TooltipProvider>
        <Toaster />
        <Sonner />
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/formulario/:token" element={<FormularioPublico />} />
            <Route path="/fluxograma/:processoId/editar" element={<FluxogramaEditor />} />
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route element={<AppLayout />}>
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/processos" element={<Processos />} />
              <Route path="/solicitacoes" element={<Solicitacoes />} />
              <Route path="/calendario" element={<Calendario />} />
              <Route path="/configuracoes" element={<Usuarios />} />
              <Route path="/usuarios" element={<Navigate to="/configuracoes" replace />} />
            </Route>
            <Route path="*" element={<NotFound />} />
          </Routes>
        </BrowserRouter>
      </TooltipProvider>
    </AuthProvider>
  </QueryClientProvider>
);

export default App;
