import { useMemo } from "react";
import { FileText, FolderOpen, Clock, CheckCircle2, AlertTriangle, CalendarDays } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useQuery } from "@tanstack/react-query";
import { fetchProcesses, fetchExpiringProcesses } from "@/lib/api-helpers";
import { format, differenceInDays, isBefore } from "date-fns";
import { ptBR } from "date-fns/locale";
import { Link } from "react-router-dom";

const statusLabels: Record<string, string> = {
  rascunho: "Rascunho",
  pendente: "Pendente",
  revisao: "Em Revisão",
  aprovado: "Aprovado",
  obsoleto: "Obsoleto",
};

export default function Dashboard() {
  const { data: processes = [] } = useQuery({
    queryKey: ["processes"],
    queryFn: fetchProcesses,
  });

  const { data: expiring = [] } = useQuery({
    queryKey: ["expiring-processes"],
    queryFn: () => fetchExpiringProcesses(30),
  });

  const submitted = processes.filter((p: any) => p.status !== "rascunho");

  const stats = useMemo(() => {
    const total = submitted.length;
    const pending = submitted.filter((p: any) => p.status === "pendente").length;
    const approved = submitted.filter((p: any) => p.status === "aprovado").length;
    const reviewsDue = expiring.length;
    return [
      { label: "Total de POPs", value: total, icon: FolderOpen, color: "text-primary" },
      { label: "Aguardando Validação", value: pending, icon: Clock, color: "text-warning" },
      { label: "Aprovados", value: approved, icon: CheckCircle2, color: "text-success" },
      { label: "Revisões Pendentes", value: reviewsDue, icon: AlertTriangle, color: "text-destructive" },
    ];
  }, [submitted, expiring]);

  const recentProcesses = submitted
    .sort((a: any, b: any) => new Date(b.atualizado_em).getTime() - new Date(a.atualizado_em).getTime())
    .slice(0, 5);

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-display font-bold text-foreground">Dashboard</h1>
        <p className="text-muted-foreground mt-1">Visão geral do sistema de gestão de procedimentos</p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {stats.map(({ label, value, icon: Icon, color }) => (
          <Card key={label} className="border shadow-sm hover:shadow-md transition-shadow">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">{label}</CardTitle>
              <Icon className={`h-5 w-5 ${color}`} />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-display font-bold">{value}</div>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card className="border shadow-sm">
        <CardHeader>
          <CardTitle className="text-lg font-display flex items-center gap-2">
            <CalendarDays className="h-5 w-5 text-primary" />
            Próximos Vencimentos (30 dias)
            <Link to="/calendario" className="ml-auto text-xs font-normal text-muted-foreground hover:text-primary underline">
              Ver calendário
            </Link>
          </CardTitle>
        </CardHeader>
        <CardContent>
          {expiring.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
              <CheckCircle2 className="h-10 w-10 mb-2 opacity-30" />
              <p className="text-sm">Nenhum POP vence nos próximos 30 dias</p>
            </div>
          ) : (
            <div className="space-y-2">
              {expiring.slice(0, 5).map((p: any) => {
                const data = new Date(p.data_revisao);
                const hoje = new Date();
                const dias = differenceInDays(data, hoje);
                const vencido = isBefore(data, hoje);
                return (
                  <div key={p.id} className="flex items-center justify-between p-3 rounded-lg border">
                    <div className="min-w-0 flex-1">
                      <p className="font-medium text-sm truncate">{p.nome}</p>
                      <div className="flex gap-2 mt-1 items-center">
                        <Badge variant="outline" className="text-xs">
                          {p.departamento_nome || p.departamento_sigla}
                        </Badge>
                        {p.codigo && (
                          <span className="text-xs font-mono text-muted-foreground">{p.codigo}</span>
                        )}
                      </div>
                    </div>
                    <div className="text-right ml-3 shrink-0">
                      <Badge variant={vencido ? "destructive" : dias <= 7 ? "default" : "secondary"} className="text-xs">
                        {format(data, "dd/MM/yyyy", { locale: ptBR })}
                      </Badge>
                      <p className="text-xs text-muted-foreground mt-1">
                        {vencido
                          ? `vencido há ${Math.abs(dias)} dia${Math.abs(dias) !== 1 ? "s" : ""}`
                          : dias === 0
                          ? "vence hoje"
                          : `em ${dias} dia${dias !== 1 ? "s" : ""}`}
                      </p>
                    </div>
                  </div>
                );
              })}
              {expiring.length > 5 && (
                <p className="text-xs text-muted-foreground text-center pt-1">
                  +{expiring.length - 5} outros — ver no calendário
                </p>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="border shadow-sm">
        <CardHeader>
          <CardTitle className="text-lg font-display flex items-center gap-2">
            <FileText className="h-5 w-5 text-primary" />
            Atividade Recente
          </CardTitle>
        </CardHeader>
        <CardContent>
          {recentProcesses.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
              <FolderOpen className="h-12 w-12 mb-3 opacity-30" />
              <p className="text-sm">Nenhuma atividade registrada ainda</p>
              <p className="text-xs mt-1">Crie sua primeira solicitação de POP para começar</p>
            </div>
          ) : (
            <div className="space-y-2">
              {recentProcesses.map((p: any) => (
                <div key={p.id} className="flex items-center justify-between p-3 rounded-lg border">
                  <div>
                    <p className="font-medium text-sm">{p.nome}</p>
                    <div className="flex gap-2 mt-1">
                      <Badge variant="outline" className="text-xs">
                        {p.departamento_nome || p.departamento_sigla}
                      </Badge>
                      <span className="text-xs text-muted-foreground">
                        {p.atualizado_em && format(new Date(p.atualizado_em), "dd/MM/yyyy")}
                      </span>
                    </div>
                  </div>
                  <Badge
                    variant={
                      p.status === "aprovado"
                        ? "secondary"
                        : p.status === "pendente"
                          ? "default"
                          : "outline"
                    }
                    className="text-xs"
                  >
                    {statusLabels[p.status] || p.status}
                  </Badge>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
