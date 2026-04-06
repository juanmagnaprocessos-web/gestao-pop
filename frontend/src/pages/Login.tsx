import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth, isVisualizadorExterno } from "@/contexts/AuthContext";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent } from "@/components/ui/card";
import { useToast } from "@/hooks/use-toast";
import { Loader2 } from "lucide-react";
import magnaLogo from "@/assets/magna-logo.png";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const { login } = useAuth();
  const { toast } = useToast();

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const userData = await login(email, password);
      navigate(isVisualizadorExterno(userData) ? "/processos" : "/dashboard");
    } catch {
      toast({
        variant: "destructive",
        title: "Erro ao entrar",
        description: "E-mail ou senha invalidos.",
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-background p-4">
      <div className="fixed left-0 top-0 w-1.5 h-full bg-primary" />
      <Card className="w-full max-w-md border-0 shadow-xl">
        <CardContent className="p-8 space-y-8">
          <div className="text-center space-y-4">
            <img src={magnaLogo} alt="Magna Protecao Automotiva" className="h-14 mx-auto" />
            <div>
              <h1 className="text-2xl font-display font-bold text-foreground">
                Sistema de Gestao de POPs
              </h1>
              <p className="text-sm text-muted-foreground mt-1">
                Procedimentos Operacionais Padrao
              </p>
            </div>
          </div>
          <form onSubmit={handleLogin} className="space-y-5">
            <div className="space-y-2">
              <Label htmlFor="email">E-mail</Label>
              <Input id="email" type="email" placeholder="seu@email.com" value={email} onChange={(e) => setEmail(e.target.value)} required className="h-11" />
            </div>
            <div className="space-y-2">
              <Label htmlFor="password">Senha</Label>
              <Input id="password" type="password" placeholder="••••••••" value={password} onChange={(e) => setPassword(e.target.value)} required className="h-11" />
            </div>
            <Button type="submit" className="w-full h-11 font-semibold" disabled={loading}>
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : "Entrar"}
            </Button>
          </form>
          <p className="text-center text-xs text-muted-foreground">
            Magna Protecao Automotiva &copy; {new Date().getFullYear()}
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
