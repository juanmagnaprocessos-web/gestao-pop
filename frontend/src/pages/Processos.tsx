import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { FolderOpen, Eye, CheckCircle2, XCircle, Clock, FileDown, Loader2, FileImage, Printer, Download, Pencil, ExternalLink } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { useToast } from "@/hooks/use-toast";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  fetchProcesses,
  updateProcessStatus,
  generateWordDoc,
  downloadBlob,
  fetchMermaidHtml,
  createMiroBoard,
} from "@/lib/api-helpers";

const statusConfig: Record<string, { label: string; variant: "default" | "secondary" | "destructive" | "outline" }> = {
  pendente: { label: "Pendente", variant: "default" },
  revisao: { label: "Em Revisão", variant: "outline" },
  aprovado: { label: "Aprovado", variant: "secondary" },
  obsoleto: { label: "Obsoleto", variant: "destructive" },
};

interface DadosParsed {
  nome_processo?: string;
  objetivo?: string;
  frequencia?: string;
  responsavel?: string;
  ferramentas?: string[];
  etapas?: Array<{
    titulo: string;
    descricao: string;
    tipo?: string;
    ferramenta?: string;
    imagem_url?: string;
    pergunta?: string;
    caminho_sim?: string;
    caminho_nao?: string;
  }>;
  observacoes?: string;
}

function parseDados(dados: any): DadosParsed {
  if (!dados) return {};
  if (typeof dados === "string") {
    try {
      return JSON.parse(dados);
    } catch {
      return {};
    }
  }
  return dados;
}

export default function Processos() {
  const [selectedProcess, setSelectedProcess] = useState<any>(null);
  const [parsedDados, setParsedDados] = useState<DadosParsed>({});
  const [notes, setNotes] = useState("");
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [mermaidHtml, setMermaidHtml] = useState<string | null>(null);
  const [mermaidCode, setMermaidCode] = useState<string | null>(null);
  const [mermaidProcessName, setMermaidProcessName] = useState("");
  const [mermaidProcessId, setMermaidProcessId] = useState<number | null>(null);
  const [miroLoading, setMiroLoading] = useState(false);
  const { toast } = useToast();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { data: processes = [], isLoading } = useQuery({
    queryKey: ["processes"],
    queryFn: fetchProcesses,
  });

  const openProcess = (process: any) => {
    setSelectedProcess(process);
    setNotes(process.comentarios || "");
    setParsedDados(parseDados(process.dados));
  };

  const handleUpdateStatus = async (status: string) => {
    if (!selectedProcess) return;
    setActionLoading(status);
    try {
      const result = await updateProcessStatus(selectedProcess.id, status, notes);
      queryClient.invalidateQueries({ queryKey: ["processes"] });
      setSelectedProcess(null);

      if (status === "revisao" && result.token) {
        const reviewUrl = `${window.location.origin}/formulario/${result.token}`;
        await navigator.clipboard.writeText(reviewUrl);
        toast({
          title: "Link de revisao gerado",
          description: "O link foi copiado para a area de transferencia.",
        });
      } else {
        toast({ title: `Processo ${statusConfig[status]?.label || status}` });
      }
    } catch (err) {
      console.error(err);
      toast({ variant: "destructive", title: "Erro ao atualizar" });
    }
    setActionLoading(null);
  };

  const handleGenerateWord = async (process: any) => {
    setActionLoading("word");
    try {
      const response = await generateWordDoc(process.id);
      downloadBlob(response, `POP_${process.codigo || process.nome.replace(/\s+/g, "_")}.docx`);
      toast({ title: "Word gerado com sucesso!" });
    } catch (err) {
      console.error(err);
      toast({ variant: "destructive", title: "Erro ao gerar Word" });
    }
    setActionLoading(null);
  };

  const handleViewFlowchart = async (process: any) => {
    setActionLoading("bpmn");
    try {
      const result = await fetchMermaidHtml(process.id);
      setMermaidHtml(result.html);
      setMermaidCode(result.mermaid_code);
      setMermaidProcessName(process.nome);
      setMermaidProcessId(process.id);
    } catch (err) {
      console.error(err);
      toast({ variant: "destructive", title: "Erro ao gerar fluxograma" });
    }
    setActionLoading(null);
  };

  const submittedProcesses = processes.filter((p: any) => p.status !== "rascunho");

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-display font-bold text-foreground">Processos</h1>
        <p className="text-muted-foreground mt-1">
          Gerencie e valide procedimentos operacionais padrão
        </p>
      </div>

      <Card className="border shadow-sm">
        <CardHeader>
          <CardTitle className="text-lg font-display">POPs Cadastrados</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex justify-center py-12">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          ) : submittedProcesses.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-16 text-muted-foreground">
              <FolderOpen className="h-12 w-12 mb-3 opacity-30" />
              <p className="text-sm">Nenhum processo cadastrado</p>
              <p className="text-xs mt-1">Os processos aparecerão aqui após serem submetidos via link</p>
            </div>
          ) : (
            <div className="space-y-3">
              {submittedProcesses.map((p: any) => {
                const status = statusConfig[p.status] || { label: p.status, variant: "outline" as const };
                return (
                  <div
                    key={p.id}
                    className="flex items-center justify-between p-4 rounded-lg border bg-card hover:shadow-sm transition-shadow"
                  >
                    <div className="min-w-0 flex-1">
                      <p className="font-medium text-foreground">{p.nome}</p>
                      <div className="flex items-center gap-2 mt-1">
                        <Badge variant="outline" className="text-xs">
                          {p.departamento_nome || p.departamento_sigla}
                        </Badge>
                        <Badge variant={status.variant} className="text-xs">
                          {status.label}
                        </Badge>
                        {p.codigo && (
                          <span className="text-xs font-mono text-muted-foreground">{p.codigo}</span>
                        )}
                        {p.versao && (
                          <span className="text-xs text-muted-foreground">v{p.versao}</span>
                        )}
                      </div>
                    </div>
                    <div className="flex items-center gap-2 ml-4">
                      <Button variant="outline" size="sm" className="gap-1.5" onClick={() => openProcess(p)}>
                        <Eye className="h-3.5 w-3.5" /> Ver
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        className="gap-1.5"
                        onClick={() => handleGenerateWord(p)}
                        disabled={actionLoading === "word"}
                      >
                        {actionLoading === "word" ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <FileDown className="h-3.5 w-3.5" />
                        )}
                        Word
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        className="gap-1.5"
                        onClick={() => handleViewFlowchart(p)}
                        disabled={actionLoading === "bpmn"}
                      >
                        {actionLoading === "bpmn" ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <FileImage className="h-3.5 w-3.5" />
                        )}
                        BPMN
                      </Button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Process Detail Dialog */}
      <Dialog open={!!selectedProcess} onOpenChange={() => setSelectedProcess(null)}>
        <DialogContent className="max-w-2xl max-h-[85vh] overflow-y-auto">
          {selectedProcess && (
            <>
              <DialogHeader>
                <DialogTitle className="font-display">{selectedProcess.nome}</DialogTitle>
              </DialogHeader>
              <div className="space-y-4 py-4">
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span className="text-muted-foreground">Departamento:</span>
                    <p className="font-medium">{selectedProcess.departamento_nome}</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Preenchido por:</span>
                    <p className="font-medium">{selectedProcess.preenchido_por || "—"}</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Objetivo:</span>
                    <p className="font-medium">{parsedDados.objetivo || "—"}</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Frequência:</span>
                    <p className="font-medium">{parsedDados.frequencia || "—"}</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Responsável:</span>
                    <p className="font-medium">{parsedDados.responsavel || "—"}</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Data de revisão:</span>
                    <p className="font-medium">
                      {selectedProcess.data_revisao
                        ? new Date(selectedProcess.data_revisao).toLocaleDateString("pt-BR")
                        : "—"}
                    </p>
                  </div>
                  {selectedProcess.codigo && (
                    <div>
                      <span className="text-muted-foreground">Código:</span>
                      <p className="font-medium font-mono">{selectedProcess.codigo}</p>
                    </div>
                  )}
                  <div>
                    <span className="text-muted-foreground">Versão:</span>
                    <p className="font-medium">{selectedProcess.versao || 1}</p>
                  </div>
                </div>

                {parsedDados.ferramentas && parsedDados.ferramentas.length > 0 && (
                  <div>
                    <span className="text-sm text-muted-foreground">Ferramentas:</span>
                    <div className="flex flex-wrap gap-1.5 mt-1">
                      {parsedDados.ferramentas.map((t, i) => (
                        <Badge key={i} variant="secondary">{t}</Badge>
                      ))}
                    </div>
                  </div>
                )}

                {parsedDados.etapas && parsedDados.etapas.length > 0 && (
                  <div>
                    <span className="text-sm text-muted-foreground font-medium">Etapas:</span>
                    <div className="space-y-3 mt-2">
                      {parsedDados.etapas.map((etapa: any, i: number) => (
                        <div key={i} className="p-3 border rounded-lg">
                          <div className="flex items-center gap-2 mb-1">
                            <p className="font-display font-bold text-primary text-sm">
                              {etapa.titulo || `Etapa ${i + 1}`}
                            </p>
                            {etapa.tipo === "ramificacao" && (
                              <Badge variant="outline" className="text-xs">Ponto de decisao</Badge>
                            )}
                          </div>

                          {etapa.tipo === "atividade" && (
                            <>
                              {etapa.ferramenta && (
                                <p className="text-xs text-muted-foreground mb-1">
                                  Ferramenta: {etapa.ferramenta}
                                </p>
                              )}
                              <p className="text-sm">{etapa.descricao}</p>
                              {etapa.imagem_url && (
                                <img
                                  src={etapa.imagem_url}
                                  alt={etapa.titulo || `Etapa ${i + 1}`}
                                  className="mt-2 rounded-lg max-h-40 object-contain border"
                                />
                              )}
                            </>
                          )}

                          {etapa.tipo === "ramificacao" && etapa.ramificacoes && (
                            <div className="mt-2 space-y-2">
                              <p className="text-xs font-medium text-muted-foreground">
                                Condicao: {etapa.pergunta}
                              </p>
                              {etapa.ramificacoes.map((ramo: any, ri: number) => {
                                const borderColors = [
                                  "border-blue-400", "border-amber-400",
                                  "border-emerald-400", "border-purple-400",
                                ];
                                const textColors = [
                                  "text-blue-700", "text-amber-700",
                                  "text-emerald-700", "text-purple-700",
                                ];
                                const bgColors = [
                                  "bg-blue-50", "bg-amber-50",
                                  "bg-emerald-50", "bg-purple-50",
                                ];
                                return (
                                  <div
                                    key={ri}
                                    className={`pl-3 border-l-3 ${borderColors[ri % 4]} ${bgColors[ri % 4]} rounded-r-md py-2 pr-2`}
                                  >
                                    <div className="flex items-center justify-between">
                                      <span className={`text-xs font-semibold ${textColors[ri % 4]}`}>
                                        {ramo.nome || `Ramo ${ri + 1}`}
                                      </span>
                                      <Badge variant="outline" className="text-[10px]">
                                        {ramo.apos_ramo === "continua" ? "Continua" : "Encerra"}
                                      </Badge>
                                    </div>
                                    {ramo.sub_etapas?.map((sub: any, si: number) => (
                                      <div key={si} className="ml-2 mt-1 text-xs text-muted-foreground">
                                        <span className="font-medium text-foreground">{sub.titulo}</span>
                                        {sub.descricao && <span> — {sub.descricao}</span>}
                                        {sub.ferramenta && (
                                          <span className="text-muted-foreground"> ({sub.ferramenta})</span>
                                        )}
                                      </div>
                                    ))}
                                  </div>
                                );
                              })}
                            </div>
                          )}

                          {/* Formato antigo decisao */}
                          {etapa.tipo === "decisao" && (
                            <div className="mt-2 p-3 bg-muted rounded text-xs space-y-2">
                              <p className="font-medium">Pergunta: {etapa.pergunta}</p>
                              <div className="pl-3 border-l-2 border-green-500">
                                <p className="font-medium text-green-700">SIM: {etapa.caminho_sim || "Prosseguir"}</p>
                              </div>
                              <div className="pl-3 border-l-2 border-red-500">
                                <p className="font-medium text-red-700">NAO: {etapa.caminho_nao || "Retornar"}</p>
                              </div>
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {parsedDados.observacoes && (
                  <div>
                    <span className="text-sm text-muted-foreground font-medium">Observações:</span>
                    <p className="text-sm mt-1 whitespace-pre-wrap">{parsedDados.observacoes}</p>
                  </div>
                )}

                {selectedProcess.status !== "aprovado" && (
                  <div className="space-y-2">
                    <Label>Observações do Analista</Label>
                    <Textarea
                      value={notes}
                      onChange={(e) => setNotes(e.target.value)}
                      placeholder="Observações, correções necessárias..."
                      rows={3}
                    />
                  </div>
                )}
              </div>

              {selectedProcess.status !== "aprovado" && selectedProcess.status !== "obsoleto" && (
                <DialogFooter className="flex gap-2">
                  <Button
                    variant="destructive"
                    onClick={() => handleUpdateStatus("obsoleto")}
                    disabled={!!actionLoading}
                    className="gap-1.5"
                  >
                    {actionLoading === "obsoleto" ? <Loader2 className="h-4 w-4 animate-spin" /> : <XCircle className="h-4 w-4" />}
                    Reprovar
                  </Button>
                  <Button
                    variant="outline"
                    onClick={() => handleUpdateStatus("revisao")}
                    disabled={!!actionLoading}
                    className="gap-1.5"
                  >
                    {actionLoading === "revisao" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Clock className="h-4 w-4" />}
                    Solicitar Revisão
                  </Button>
                  <Button
                    onClick={() => handleUpdateStatus("aprovado")}
                    disabled={!!actionLoading}
                    className="gap-1.5"
                  >
                    {actionLoading === "aprovado" ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4" />}
                    Aprovar
                  </Button>
                </DialogFooter>
              )}
            </>
          )}
        </DialogContent>
      </Dialog>

      {/* Mermaid Flowchart Dialog */}
      <Dialog open={!!mermaidHtml} onOpenChange={() => { setMermaidHtml(null); setMermaidCode(null); setMermaidProcessId(null); }}>
        <DialogContent className="max-w-5xl max-h-[90vh]">
          <DialogHeader>
            <DialogTitle className="font-display">
              Fluxograma: {mermaidProcessName}
            </DialogTitle>
          </DialogHeader>
          <div className="flex items-center gap-2 flex-wrap">
            <Button
              variant="outline"
              size="sm"
              className="gap-1.5"
              onClick={() => {
                const iframe = document.getElementById("mermaid-frame") as HTMLIFrameElement;
                const svg = iframe?.contentDocument?.querySelector("svg");
                if (!svg) { toast({ variant: "destructive", title: "SVG nao encontrado" }); return; }
                const svgData = new XMLSerializer().serializeToString(svg);
                const blob = new Blob([svgData], { type: "image/svg+xml" });
                const url = URL.createObjectURL(blob);
                const a = document.createElement("a");
                a.href = url;
                a.download = `${mermaidProcessName.replace(/\s+/g, "_")}.svg`;
                a.click();
                URL.revokeObjectURL(url);
              }}
            >
              <Download className="h-3.5 w-3.5" /> SVG
            </Button>
            <Button
              variant="outline"
              size="sm"
              className="gap-1.5"
              onClick={() => {
                const iframe = document.getElementById("mermaid-frame") as HTMLIFrameElement;
                const svg = iframe?.contentDocument?.querySelector("svg");
                if (!svg) { toast({ variant: "destructive", title: "SVG nao encontrado" }); return; }
                const svgData = new XMLSerializer().serializeToString(svg);
                const canvas = document.createElement("canvas");
                const ctx = canvas.getContext("2d");
                const img = new Image();
                img.onload = () => {
                  canvas.width = img.width * 2;
                  canvas.height = img.height * 2;
                  ctx?.scale(2, 2);
                  ctx?.drawImage(img, 0, 0);
                  canvas.toBlob((blob) => {
                    if (!blob) return;
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement("a");
                    a.href = url;
                    a.download = `${mermaidProcessName.replace(/\s+/g, "_")}.png`;
                    a.click();
                    URL.revokeObjectURL(url);
                  });
                };
                img.src = "data:image/svg+xml;base64," + btoa(unescape(encodeURIComponent(svgData)));
              }}
            >
              <Download className="h-3.5 w-3.5" /> PNG
            </Button>
            <Button
              variant="outline"
              size="sm"
              className="gap-1.5"
              onClick={() => {
                const iframe = document.getElementById("mermaid-frame") as HTMLIFrameElement;
                iframe?.contentWindow?.print();
              }}
            >
              <Printer className="h-3.5 w-3.5" /> Imprimir
            </Button>
            <div className="flex-1" />
            <Button
              size="sm"
              className="gap-1.5"
              onClick={() => {
                if (mermaidProcessId) {
                  setMermaidHtml(null);
                  navigate(`/fluxograma/${mermaidProcessId}/editar`);
                }
              }}
            >
              <Pencil className="h-3.5 w-3.5" /> Editar Fluxograma
            </Button>
            <Button
              variant="outline"
              size="sm"
              className="gap-1.5"
              disabled={miroLoading}
              onClick={async () => {
                if (!mermaidProcessId) return;
                setMiroLoading(true);
                try {
                  const result = await createMiroBoard(mermaidProcessId);
                  window.open(result.board_url, "_blank");
                  toast({ title: "Board criado no Miro!", description: "Abrindo em nova aba..." });
                } catch (err: any) {
                  const msg = err?.response?.data?.detail || "Erro ao criar board no Miro";
                  toast({ variant: "destructive", title: "Erro Miro", description: msg });
                } finally {
                  setMiroLoading(false);
                }
              }}
            >
              {miroLoading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ExternalLink className="h-3.5 w-3.5" />}
              Abrir no Miro
            </Button>
          </div>
          <div className="w-full" style={{ height: "65vh" }}>
            <iframe
              id="mermaid-frame"
              srcDoc={mermaidHtml || ""}
              className="w-full h-full border rounded-lg"
              title="Fluxograma Mermaid"
            />
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
