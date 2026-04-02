import { useState } from "react";
import { FileText, Plus, Link2, Copy, Check, ExternalLink, Loader2 } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter } from "@/components/ui/dialog";
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/hooks/use-toast";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { fetchDepartments, fetchTokens, createSolicitation } from "@/lib/api-helpers";

export default function Solicitacoes() {
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [deptId, setDeptId] = useState("");
  const [dataRevisao, setDataRevisao] = useState("");
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const { toast } = useToast();
  const queryClient = useQueryClient();

  const { data: departments = [] } = useQuery({ queryKey: ["departments"], queryFn: fetchDepartments });
  const { data: tokens = [], isLoading } = useQuery({ queryKey: ["tokens"], queryFn: fetchTokens });

  const mutation = useMutation({
    mutationFn: () => createSolicitation(title, Number(deptId), dataRevisao || undefined),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tokens"] });
      setOpen(false);
      setTitle("");
      setDeptId("");
      setDataRevisao("");
      toast({ title: "Solicitação criada!", description: "Link gerado com sucesso." });
    },
    onError: () => {
      toast({ variant: "destructive", title: "Erro", description: "Não foi possível criar a solicitação." });
    },
  });

  const getFormUrl = (token: string) => `${window.location.origin}/formulario/${token}`;

  const copyLink = (token: string, id: string) => {
    navigator.clipboard.writeText(getFormUrl(token));
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
    toast({ title: "Link copiado!" });
  };

  return (
    <div className="space-y-8">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-3xl font-display font-bold text-foreground">Solicitações</h1>
          <p className="text-muted-foreground mt-1">
            Crie solicitações e gere links para gestores preencherem
          </p>
        </div>
        <Dialog open={open} onOpenChange={setOpen}>
          <DialogTrigger asChild>
            <Button className="gap-2 font-semibold">
              <Plus className="h-4 w-4" />
              Nova Solicitação
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle className="font-display">Nova Solicitação de POP</DialogTitle>
            </DialogHeader>
            <div className="space-y-4 py-4">
              <div className="space-y-2">
                <Label>Nome do Processo</Label>
                <Input
                  placeholder="Ex: Controle de Frotas"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label>Departamento</Label>
                <Select value={deptId} onValueChange={setDeptId}>
                  <SelectTrigger>
                    <SelectValue placeholder="Selecione o departamento" />
                  </SelectTrigger>
                  <SelectContent>
                    {departments.map((d) => (
                      <SelectItem key={d.id} value={String(d.id)}>
                        {d.nome} ({d.sigla})
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Data de Revisao</Label>
                <Input
                  type="date"
                  value={dataRevisao}
                  onChange={(e) => setDataRevisao(e.target.value)}
                  placeholder="Data limite para revisao"
                />
                <p className="text-xs text-muted-foreground">
                  Define quando o processo devera ser revisado. O preenchedor podera ajustar.
                </p>
              </div>
            </div>
            <DialogFooter>
              <Button
                onClick={() => mutation.mutate()}
                disabled={!title || !deptId || !dataRevisao || mutation.isPending}
                className="gap-2"
              >
                {mutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Link2 className="h-4 w-4" />}
                Gerar Link
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>

      <Card className="border shadow-sm">
        <CardHeader>
          <CardTitle className="text-lg font-display flex items-center gap-2">
            <Link2 className="h-5 w-5 text-primary" />
            Links Gerados
          </CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex justify-center py-12">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          ) : tokens.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-16 text-muted-foreground">
              <FileText className="h-12 w-12 mb-3 opacity-30" />
              <p className="text-sm">Nenhuma solicitação criada</p>
              <p className="text-xs mt-1">Clique em "Nova Solicitação" para gerar um link</p>
            </div>
          ) : (
            <div className="space-y-3">
              {tokens.map((t: any) => (
                <div
                  key={t.id}
                  className="flex items-center justify-between p-4 rounded-lg border bg-card hover:shadow-sm transition-shadow"
                >
                  <div className="min-w-0 flex-1">
                    <p className="font-medium text-foreground truncate">
                      {t.processo_nome}
                    </p>
                    <div className="flex items-center gap-2 mt-1">
                      <Badge variant="outline" className="text-xs">
                        {t.departamento_nome}
                      </Badge>
                      <Badge
                        variant={t.usado ? "secondary" : "default"}
                        className="text-xs"
                      >
                        {t.usado ? "Preenchido" : "Pendente"}
                      </Badge>
                      <span className="text-xs text-muted-foreground">
                        {t.tipo === "novo" ? "Novo" : "Revisão"}
                      </span>
                      {t.criador_nome && (
                        <span className="text-xs text-muted-foreground">
                          por {t.criador_nome}
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-2 ml-4">
                    <Button
                      variant="outline"
                      size="sm"
                      className="gap-1.5"
                      onClick={() => copyLink(t.token, t.id)}
                    >
                      {copiedId === String(t.id) ? (
                        <Check className="h-3.5 w-3.5 text-success" />
                      ) : (
                        <Copy className="h-3.5 w-3.5" />
                      )}
                      {copiedId === String(t.id) ? "Copiado" : "Copiar"}
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => window.open(getFormUrl(t.token), "_blank")}
                    >
                      <ExternalLink className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
