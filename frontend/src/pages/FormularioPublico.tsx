import { useState, useEffect, useMemo } from "react";
import { useParams } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";
import { useToast } from "@/hooks/use-toast";
import {
  Loader2,
  Plus,
  Trash2,
  CheckCircle2,
  AlertTriangle,
  ImageIcon,
  ChevronDown,
} from "lucide-react";
import { fetchTokenData, submitForm, uploadStepImage } from "@/lib/api-helpers";
import magnaLogo from "@/assets/magna-logo.png";

interface SubEtapa {
  titulo: string;
  descricao: string;
  ferramenta: string;
}

interface Ramificacao {
  nome: string;
  sub_etapas: SubEtapa[];
  apos_ramo: "continua" | "encerra";
}

interface Etapa {
  titulo: string;
  descricao: string;
  ferramenta: string;
  tipo: "atividade" | "ramificacao";
  // Ramificacao fields:
  pergunta?: string;
  ramificacoes?: Ramificacao[];
  // Image (atividade only):
  imageFile?: File | null;
  imagePreview?: string | null;
  imagem_url?: string | null;
}

const RAMO_COLORS = [
  { border: "border-blue-300", bg: "bg-blue-50", text: "text-blue-700", dot: "bg-blue-500" },
  { border: "border-amber-300", bg: "bg-amber-50", text: "text-amber-700", dot: "bg-amber-500" },
  { border: "border-emerald-300", bg: "bg-emerald-50", text: "text-emerald-700", dot: "bg-emerald-500" },
  { border: "border-purple-300", bg: "bg-purple-50", text: "text-purple-700", dot: "bg-purple-500" },
];

const emptySubEtapa = (): SubEtapa => ({
  titulo: "",
  descricao: "",
  ferramenta: "",
});

const emptyRamificacao = (nome: string = ""): Ramificacao => ({
  nome,
  sub_etapas: [emptySubEtapa()],
  apos_ramo: "continua",
});

const emptyEtapa = (): Etapa => ({
  titulo: "",
  descricao: "",
  ferramenta: "",
  tipo: "atividade",
  imageFile: null,
  imagePreview: null,
  imagem_url: null,
});

function formatDateForInput(date: Date): string {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function getMaxRevisaoDate(): string {
  const d = new Date();
  d.setFullYear(d.getFullYear() + 2);
  return formatDateForInput(d);
}

export default function FormularioPublico() {
  const { token } = useParams<{ token: string }>();
  const { toast } = useToast();
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [expired, setExpired] = useState(false);
  const [tokenData, setTokenData] = useState<any>(null);

  // Card 1 - Dados Basicos
  const [preenchidoPor, setPreenchidoPor] = useState("");
  const [objetivo, setObjetivo] = useState("");
  const [frequencia, setFrequencia] = useState("");
  const [responsavel, setResponsavel] = useState("");
  const [ferramentas, setFerramentas] = useState("");
  const [dataRevisao, setDataRevisao] = useState("");

  // Card 2 - Etapas
  const [etapas, setEtapas] = useState<Etapa[]>([emptyEtapa()]);

  // Card 3 - Observacoes
  const [observacoes, setObservacoes] = useState("");

  useEffect(() => {
    if (!token) return;
    fetchTokenData(token)
      .then((data) => {
        if (data.usado) {
          setSubmitted(true);
        } else if (data.expira_em && new Date(data.expira_em) < new Date()) {
          setExpired(true);
        } else {
          setTokenData(data);
          // Pre-fill data_revisao from token
          if (data.data_revisao) {
            setDataRevisao(data.data_revisao.slice(0, 10));
          }
          // Pre-fill from existing dados if revision
          // Backend retorna processo_dados (alias SQL), fallback para dados
          const rawDados = data.processo_dados || data.dados;
          if (rawDados) {
            const d = typeof rawDados === "string" ? JSON.parse(rawDados) : rawDados;
            setObjetivo(d.objetivo || "");
            setFrequencia(d.frequencia || "");
            setResponsavel(d.responsavel || "");
            setFerramentas((d.ferramentas || []).join(", "));
            setObservacoes(d.observacoes || "");
            if (d.etapas && d.etapas.length > 0) {
              setEtapas(
                d.etapas.map((e: any) => ({
                  titulo: e.titulo || "",
                  descricao: e.descricao || "",
                  ferramenta: e.ferramenta || "",
                  tipo: e.tipo || "atividade",
                  pergunta: e.pergunta || "",
                  ramificacoes: e.ramificacoes
                    ? e.ramificacoes.map((r: any) => ({
                        nome: r.nome || "",
                        apos_ramo: r.apos_ramo || "continua",
                        sub_etapas: (r.sub_etapas || []).map((s: any) => ({
                          titulo: s.titulo || "",
                          descricao: s.descricao || "",
                          ferramenta: s.ferramenta || "",
                        })),
                      }))
                    : undefined,
                  imageFile: null,
                  imagePreview: e.imagem_url || null,
                  imagem_url: e.imagem_url || null,
                }))
              );
            }
          }
          if (data.preenchido_por) {
            setPreenchidoPor(data.preenchido_por);
          }
        }
      })
      .catch(() => setExpired(true))
      .finally(() => setLoading(false));
  }, [token]);

  const addEtapa = () => setEtapas([...etapas, emptyEtapa()]);

  const removeEtapa = (index: number) => {
    if (etapas.length <= 1) return;
    setEtapas(etapas.filter((_, i) => i !== index));
  };

  const updateEtapa = (index: number, field: keyof Etapa, value: any) => {
    const updated = [...etapas];
    if (field === "imageFile" && value instanceof File) {
      updated[index] = { ...updated[index], imageFile: value, imagePreview: URL.createObjectURL(value) };
    } else {
      updated[index] = { ...updated[index], [field]: value };
    }
    setEtapas(updated);
  };

  const changeEtapaTipo = (index: number, newTipo: "atividade" | "ramificacao") => {
    const updated = [...etapas];
    const etapa = { ...updated[index] };
    if (newTipo === "ramificacao") {
      etapa.pergunta = etapa.pergunta || "";
      etapa.ramificacoes = etapa.ramificacoes || [
        emptyRamificacao("Caminho A"),
        emptyRamificacao("Caminho B"),
      ];
    }
    // Ao voltar para atividade, preservamos pergunta/ramificacoes no state
    // para evitar perda de dados se o usuario alternar por acidente.
    // Na submissao, so enviamos campos relevantes ao tipo selecionado.
    etapa.tipo = newTipo;
    updated[index] = etapa;
    setEtapas(updated);
  };

  const addRamificacao = (etapaIndex: number) => {
    const updated = [...etapas];
    const ramos = [...(updated[etapaIndex].ramificacoes || [])];
    if (ramos.length >= 4) return;
    const letra = String.fromCharCode(65 + ramos.length); // A, B, C, D
    ramos.push(emptyRamificacao(`Caminho ${letra}`));
    updated[etapaIndex] = { ...updated[etapaIndex], ramificacoes: ramos };
    setEtapas(updated);
  };

  const removeRamificacao = (etapaIndex: number, ramoIndex: number) => {
    const updated = [...etapas];
    const ramos = [...(updated[etapaIndex].ramificacoes || [])];
    if (ramos.length <= 2) return;
    ramos.splice(ramoIndex, 1);
    updated[etapaIndex] = { ...updated[etapaIndex], ramificacoes: ramos };
    setEtapas(updated);
  };

  const updateRamificacao = (etapaIndex: number, ramoIndex: number, field: keyof Ramificacao, value: any) => {
    const updated = [...etapas];
    const ramos = [...(updated[etapaIndex].ramificacoes || [])];
    ramos[ramoIndex] = { ...ramos[ramoIndex], [field]: value };
    updated[etapaIndex] = { ...updated[etapaIndex], ramificacoes: ramos };
    setEtapas(updated);
  };

  const addSubEtapaRamo = (etapaIndex: number, ramoIndex: number) => {
    const updated = [...etapas];
    const ramos = [...(updated[etapaIndex].ramificacoes || [])];
    const subs = [...ramos[ramoIndex].sub_etapas];
    subs.push(emptySubEtapa());
    ramos[ramoIndex] = { ...ramos[ramoIndex], sub_etapas: subs };
    updated[etapaIndex] = { ...updated[etapaIndex], ramificacoes: ramos };
    setEtapas(updated);
  };

  const removeSubEtapaRamo = (etapaIndex: number, ramoIndex: number, subIndex: number) => {
    const updated = [...etapas];
    const ramos = [...(updated[etapaIndex].ramificacoes || [])];
    const subs = [...ramos[ramoIndex].sub_etapas];
    subs.splice(subIndex, 1);
    ramos[ramoIndex] = { ...ramos[ramoIndex], sub_etapas: subs };
    updated[etapaIndex] = { ...updated[etapaIndex], ramificacoes: ramos };
    setEtapas(updated);
  };

  const updateSubEtapaRamo = (
    etapaIndex: number,
    ramoIndex: number,
    subIndex: number,
    field: keyof SubEtapa,
    value: string,
  ) => {
    const updated = [...etapas];
    const ramos = [...(updated[etapaIndex].ramificacoes || [])];
    const subs = [...ramos[ramoIndex].sub_etapas];
    subs[subIndex] = { ...subs[subIndex], [field]: value };
    ramos[ramoIndex] = { ...ramos[ramoIndex], sub_etapas: subs };
    updated[etapaIndex] = { ...updated[etapaIndex], ramificacoes: ramos };
    setEtapas(updated);
  };

  const ferramentasList = useMemo(
    () =>
      ferramentas
        .split(",")
        .map((f) => f.trim())
        .filter(Boolean),
    [ferramentas]
  );

  const isDataRevisaoValid = () => {
    if (!dataRevisao) return true; // optional
    const selected = new Date(dataRevisao + "T00:00:00");
    const max = new Date();
    max.setFullYear(max.getFullYear() + 2);
    return selected <= max;
  };

  const isValid =
    preenchidoPor.trim() !== "" &&
    objetivo.trim() !== "" &&
    isDataRevisaoValid() &&
    etapas.every((e) => {
      if (e.titulo.trim() === "") return false;
      if (e.tipo === "atividade" && e.descricao.trim() === "") return false;
      if (e.tipo === "ramificacao") {
        if (!e.pergunta || e.pergunta.trim() === "") return false;
        if (!e.ramificacoes || e.ramificacoes.length < 2) return false;
        if (e.ramificacoes.some((r) => r.nome.trim() === "")) return false;
        // Cada ramo precisa de ao menos 1 sub-etapa com titulo preenchido
        if (e.ramificacoes.some((r) =>
          !r.sub_etapas.length || r.sub_etapas.every((s) => s.titulo.trim() === "")
        )) return false;
      }
      return true;
    });

  const handleSubmit = async () => {
    if (!token || !isValid) return;
    setSubmitting(true);

    try {
      // Upload images first (only for atividade etapas)
      const etapasComUrls = await Promise.all(
        etapas.map(async (etapa, i) => {
          let imagem_url = etapa.imagem_url;
          if (etapa.tipo === "atividade" && etapa.imageFile) {
            imagem_url = await uploadStepImage(token, i + 1, etapa.imageFile);
          }

          const base: any = {
            titulo: etapa.titulo,
            tipo: etapa.tipo,
          };

          if (etapa.tipo === "atividade") {
            base.descricao = etapa.descricao;
            base.ferramenta = etapa.ferramenta;
            base.imagem_url = imagem_url;
          } else if (etapa.tipo === "ramificacao") {
            base.pergunta = etapa.pergunta;
            base.ramificacoes = (etapa.ramificacoes || []).map((r) => ({
              nome: r.nome,
              apos_ramo: r.apos_ramo,
              sub_etapas: r.sub_etapas
                .filter((s) => s.titulo.trim() !== "")
                .map((s) => ({
                  titulo: s.titulo,
                  descricao: s.descricao,
                  ferramenta: s.ferramenta,
                })),
            }));
          }

          return base;
        })
      );

      const dados = {
        nome_processo: tokenData?.processo_nome || tokenData?.nome || "",
        objetivo,
        frequencia,
        responsavel,
        ferramentas: ferramentasList,
        etapas: etapasComUrls,
        observacoes,
      };

      await submitForm(token, preenchidoPor, dados, dataRevisao || undefined);

      setSubmitted(true);
      toast({ title: "Procedimento enviado com sucesso!" });
    } catch (err) {
      console.error(err);
      toast({
        variant: "destructive",
        title: "Erro ao enviar",
        description: "Tente novamente.",
      });
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  if (expired) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background p-4">
        <Card className="max-w-md w-full text-center">
          <CardContent className="py-12">
            <AlertTriangle className="h-12 w-12 mx-auto text-destructive mb-4" />
            <h2 className="text-xl font-display font-bold mb-2">Link Invalido ou Expirado</h2>
            <p className="text-muted-foreground text-sm">
              Este link nao e valido ou ja expirou. Solicite um novo link ao analista.
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (submitted) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background p-4">
        <Card className="max-w-md w-full text-center">
          <CardContent className="py-12">
            <CheckCircle2 className="h-12 w-12 mx-auto text-success mb-4" />
            <h2 className="text-xl font-display font-bold mb-2">Procedimento Enviado!</h2>
            <p className="text-muted-foreground text-sm">
              O procedimento foi registrado e sera analisado pelo nosso time.
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  const renderRamificacao = (etapaIndex: number, ramoIndex: number, ramo: Ramificacao) => {
    const colors = RAMO_COLORS[ramoIndex % RAMO_COLORS.length];
    return (
      <Collapsible key={ramoIndex} defaultOpen>
        <div className={`border-l-4 ${colors.border} rounded-lg overflow-hidden`}>
          <CollapsibleTrigger className={`flex items-center gap-2 w-full text-left p-3 ${colors.bg} hover:brightness-95 transition`}>
            <div className={`h-2.5 w-2.5 rounded-full ${colors.dot}`} />
            <ChevronDown className={`h-4 w-4 ${colors.text} transition-transform`} />
            <span className={`text-sm font-semibold ${colors.text} flex-1`}>
              {ramo.nome || `Ramificacao ${ramoIndex + 1}`}
            </span>
            <Badge variant="outline" className="text-xs">
              {ramo.apos_ramo === "continua" ? "Continua no fluxo" : "Encerra"}
            </Badge>
            {(etapas[etapaIndex].ramificacoes?.length || 0) > 2 && (
              <Button variant="ghost" size="sm" onClick={(e) => { e.stopPropagation(); removeRamificacao(etapaIndex, ramoIndex); }}>
                <Trash2 className="h-3 w-3 text-destructive" />
              </Button>
            )}
          </CollapsibleTrigger>
          <CollapsibleContent>
            <div className="p-3 space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <Label className="text-xs">Nome do caminho *</Label>
                  <Input
                    value={ramo.nome}
                    onChange={(e) => updateRamificacao(etapaIndex, ramoIndex, "nome", e.target.value)}
                    placeholder="Ex: Aprovado, Completa, Com erro..."
                    className="h-8 text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">Apos esta ramificacao</Label>
                  <Select
                    value={ramo.apos_ramo}
                    onValueChange={(val) => updateRamificacao(etapaIndex, ramoIndex, "apos_ramo", val)}
                  >
                    <SelectTrigger className="h-8 text-sm">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="continua">Continua no proximo passo</SelectItem>
                      <SelectItem value="encerra">Encerra o fluxo</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div className="space-y-2">
                <span className="text-xs font-medium text-muted-foreground">
                  Sub-etapas ({ramo.sub_etapas.length})
                </span>
                {ramo.sub_etapas.map((sub, si) => (
                  <div key={si} className={`p-3 rounded-md ${colors.bg} space-y-2`}>
                    <div className="flex items-center justify-between">
                      <span className={`text-xs font-semibold ${colors.text}`}>
                        Sub-etapa {si + 1}
                      </span>
                      {ramo.sub_etapas.length > 1 && (
                        <Button variant="ghost" size="sm" onClick={() => removeSubEtapaRamo(etapaIndex, ramoIndex, si)}>
                          <Trash2 className="h-3 w-3 text-destructive" />
                        </Button>
                      )}
                    </div>
                    <div className="space-y-1">
                      <Label className="text-xs">Titulo</Label>
                      <Input
                        value={sub.titulo}
                        onChange={(e) => updateSubEtapaRamo(etapaIndex, ramoIndex, si, "titulo", e.target.value)}
                        placeholder="Titulo da sub-etapa"
                        className="h-8 text-sm"
                      />
                    </div>
                    <div className="space-y-1">
                      <Label className="text-xs">Descricao</Label>
                      <Textarea
                        value={sub.descricao}
                        onChange={(e) => updateSubEtapaRamo(etapaIndex, ramoIndex, si, "descricao", e.target.value)}
                        placeholder="Descreva o que fazer neste passo"
                        rows={2}
                        className="text-sm"
                      />
                    </div>
                    <div className="space-y-1">
                      <Label className="text-xs">Ferramenta</Label>
                      <Input
                        value={sub.ferramenta}
                        onChange={(e) => updateSubEtapaRamo(etapaIndex, ramoIndex, si, "ferramenta", e.target.value)}
                        placeholder="Ferramenta utilizada"
                        className="h-8 text-sm"
                      />
                    </div>
                  </div>
                ))}
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => addSubEtapaRamo(etapaIndex, ramoIndex)}
                  className="gap-1 text-xs w-full"
                >
                  <Plus className="h-3 w-3" /> Adicionar sub-etapa
                </Button>
              </div>
            </div>
          </CollapsibleContent>
        </div>
      </Collapsible>
    );
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <div className="border-b bg-card">
        <div className="max-w-3xl mx-auto px-4 py-4 flex items-center gap-3">
          <img src={magnaLogo} alt="Magna" className="h-8" />
          <div>
            <h1 className="font-display font-bold text-foreground">Registro de Procedimento</h1>
            <p className="text-xs text-muted-foreground">
              {tokenData?.processo_nome || tokenData?.nome} — {tokenData?.departamento_nome}
            </p>
          </div>
        </div>
      </div>

      <div className="max-w-3xl mx-auto px-4 py-8 space-y-6">
        {/* Analyst notes for revision */}
        {tokenData?.comentarios && (
          <Card className="border-primary/20 bg-primary/5">
            <CardHeader>
              <CardTitle className="font-display text-lg">Observacoes do Analista</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-foreground whitespace-pre-wrap">
                {tokenData.comentarios}
              </p>
            </CardContent>
          </Card>
        )}

        {/* Card 1 - Dados Basicos */}
        <Card>
          <CardHeader>
            <CardTitle className="font-display text-lg">Dados Basicos</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Nome do Preenchedor *</Label>
              <Input
                value={preenchidoPor}
                onChange={(e) => setPreenchidoPor(e.target.value)}
                placeholder="Seu nome completo"
              />
            </div>
            <div className="space-y-2">
              <Label>Objetivo do Procedimento *</Label>
              <Textarea
                value={objetivo}
                onChange={(e) => setObjetivo(e.target.value)}
                placeholder="Descreva o objetivo deste procedimento..."
                rows={3}
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Frequencia</Label>
                <Input
                  value={frequencia}
                  onChange={(e) => setFrequencia(e.target.value)}
                  placeholder="Ex: Diaria, Semanal, Mensal"
                />
              </div>
              <div className="space-y-2">
                <Label>Responsavel</Label>
                <Input
                  value={responsavel}
                  onChange={(e) => setResponsavel(e.target.value)}
                  placeholder="Cargo ou nome"
                />
              </div>
            </div>
            <div className="space-y-2">
              <Label>Ferramentas (separadas por virgula)</Label>
              <Input
                value={ferramentas}
                onChange={(e) => setFerramentas(e.target.value)}
                placeholder="Ex: ERP, Planilha Excel, WhatsApp"
              />
              {ferramentasList.length > 0 && (
                <div className="flex flex-wrap gap-1.5 mt-1">
                  {ferramentasList.map((f, i) => (
                    <Badge key={i} variant="secondary" className="text-xs">
                      {f}
                    </Badge>
                  ))}
                </div>
              )}
            </div>
            <div className="space-y-2">
              <Label>Data de Revisao</Label>
              <Input
                type="date"
                value={dataRevisao}
                onChange={(e) => setDataRevisao(e.target.value)}
                max={getMaxRevisaoDate()}
              />
              {dataRevisao && !isDataRevisaoValid() && (
                <p className="text-xs text-destructive">
                  A data de revisao nao pode ser superior a 2 anos a partir de hoje.
                </p>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Card 2 - Etapas */}
        <Card>
          <CardHeader>
            <CardTitle className="font-display text-lg">Etapas</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            {etapas.map((etapa, i) => (
              <div key={i} className="p-4 border rounded-lg space-y-3 relative">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <span className="font-display font-bold text-primary">Etapa {i + 1}</span>
                    {etapa.tipo === "ramificacao" && (
                      <Badge variant="outline" className="text-xs">
                        Ponto de decisao
                      </Badge>
                    )}
                  </div>
                  {etapas.length > 1 && (
                    <Button variant="ghost" size="sm" onClick={() => removeEtapa(i)}>
                      <Trash2 className="h-4 w-4 text-destructive" />
                    </Button>
                  )}
                </div>

                <div className="space-y-2">
                  <Label>Titulo *</Label>
                  <Input
                    value={etapa.titulo}
                    onChange={(e) => updateEtapa(i, "titulo", e.target.value)}
                    placeholder={
                      etapa.tipo === "ramificacao"
                        ? "Ex: Verificar documentacao"
                        : "Ex: Abrir o sistema ERP"
                    }
                  />
                </div>

                {etapa.tipo === "atividade" && (
                  <>
                    <div className="space-y-2">
                      <Label>Descricao *</Label>
                      <Textarea
                        value={etapa.descricao}
                        onChange={(e) => updateEtapa(i, "descricao", e.target.value)}
                        placeholder="Descreva esta etapa detalhadamente..."
                        rows={3}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label>Ferramenta utilizada nesta etapa</Label>
                      <Input
                        value={etapa.ferramenta}
                        onChange={(e) => updateEtapa(i, "ferramenta", e.target.value)}
                        placeholder="Ex: Quiver, ERP, Planilha"
                      />
                    </div>
                    <div>
                      <Label className="text-sm text-muted-foreground mb-2 block">
                        Imagem / Screenshot (opcional)
                      </Label>
                      {etapa.imagePreview ? (
                        <div className="relative">
                          <img
                            src={etapa.imagePreview}
                            alt={`Etapa ${i + 1}`}
                            className="rounded-lg max-h-48 object-contain border"
                          />
                          <Button
                            variant="destructive"
                            size="sm"
                            className="absolute top-2 right-2"
                            onClick={() => {
                              const updated = [...etapas];
                              updated[i] = { ...updated[i], imageFile: null, imagePreview: null, imagem_url: null };
                              setEtapas(updated);
                            }}
                          >
                            <Trash2 className="h-3 w-3" />
                          </Button>
                        </div>
                      ) : (
                        <label className="flex flex-col items-center justify-center border-2 border-dashed rounded-lg p-6 cursor-pointer hover:border-primary/50 transition-colors">
                          <ImageIcon className="h-8 w-8 text-muted-foreground mb-2" />
                          <span className="text-sm text-muted-foreground">
                            Clique para enviar uma imagem
                          </span>
                          <input
                            type="file"
                            accept="image/*"
                            className="hidden"
                            onChange={(e) => {
                              const file = e.target.files?.[0];
                              if (file) updateEtapa(i, "imageFile", file);
                            }}
                          />
                        </label>
                      )}
                    </div>
                  </>
                )}

                <div className="flex items-center gap-2 pt-2 border-t">
                  <Switch
                    id={`decisao-${i}`}
                    checked={etapa.tipo === "ramificacao"}
                    onCheckedChange={(checked) =>
                      changeEtapaTipo(i, checked ? "ramificacao" : "atividade")
                    }
                  />
                  <Label htmlFor={`decisao-${i}`} className="text-sm cursor-pointer">
                    E ponto de decisao?
                  </Label>
                </div>

                {etapa.tipo === "ramificacao" && (
                  <div className="space-y-4 pt-1">
                    <div className="space-y-2">
                      <Label>Condicao / Pergunta *</Label>
                      <Input
                        value={etapa.pergunta || ""}
                        onChange={(e) => updateEtapa(i, "pergunta", e.target.value)}
                        placeholder="Ex: A documentacao esta completa?"
                      />
                    </div>

                    <div className="space-y-3">
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-medium text-muted-foreground">
                          Ramificacoes ({etapa.ramificacoes?.length || 0})
                        </span>
                        {(etapa.ramificacoes?.length || 0) < 4 && (
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => addRamificacao(i)}
                            className="gap-1 text-xs"
                          >
                            <Plus className="h-3 w-3" /> Adicionar Ramificacao
                          </Button>
                        )}
                      </div>
                      {(etapa.ramificacoes || []).map((ramo, ri) =>
                        renderRamificacao(i, ri, ramo)
                      )}
                    </div>
                  </div>
                )}
              </div>
            ))}
            <Button variant="outline" onClick={addEtapa} className="gap-1.5 w-full">
              <Plus className="h-4 w-4" /> Adicionar Etapa
            </Button>
          </CardContent>
        </Card>

        {/* Card 3 - Observacoes */}
        <Card>
          <CardHeader>
            <CardTitle className="font-display text-lg">Observacoes</CardTitle>
          </CardHeader>
          <CardContent>
            <Textarea
              value={observacoes}
              onChange={(e) => setObservacoes(e.target.value)}
              placeholder="Observacoes adicionais, excecoes, cuidados especiais..."
              rows={4}
            />
          </CardContent>
        </Card>

        {/* Card 4 - Revisao */}
        <Card>
          <CardHeader>
            <CardTitle className="font-display text-lg">Revisao</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <span className="text-muted-foreground">Preenchido por:</span>
                <p className="font-medium">{preenchidoPor || "\u2014"}</p>
              </div>
              <div>
                <span className="text-muted-foreground">Objetivo:</span>
                <p className="font-medium">{objetivo || "\u2014"}</p>
              </div>
              <div>
                <span className="text-muted-foreground">Frequencia:</span>
                <p className="font-medium">{frequencia || "\u2014"}</p>
              </div>
              <div>
                <span className="text-muted-foreground">Responsavel:</span>
                <p className="font-medium">{responsavel || "\u2014"}</p>
              </div>
              <div>
                <span className="text-muted-foreground">Data de Revisao:</span>
                <p className="font-medium">
                  {dataRevisao
                    ? new Date(dataRevisao + "T00:00:00").toLocaleDateString("pt-BR")
                    : "\u2014"}
                </p>
              </div>
            </div>

            {ferramentasList.length > 0 && (
              <div>
                <span className="text-sm text-muted-foreground">Ferramentas:</span>
                <div className="flex flex-wrap gap-1.5 mt-1">
                  {ferramentasList.map((f, i) => (
                    <Badge key={i} variant="secondary">
                      {f}
                    </Badge>
                  ))}
                </div>
              </div>
            )}

            <div>
              <span className="text-sm text-muted-foreground font-medium">
                Etapas ({etapas.length}):
              </span>
              <div className="space-y-2 mt-2">
                {etapas.map((etapa, i) => (
                  <div key={i} className="p-2 border rounded text-sm">
                    <p className="font-medium text-primary">
                      {i + 1}. {etapa.titulo || "(sem titulo)"}
                      {etapa.tipo === "ramificacao" && (
                        <Badge variant="outline" className="text-xs ml-2">Ramificacao</Badge>
                      )}
                    </p>
                    {etapa.tipo === "atividade" && (
                      <>
                        <p className="text-muted-foreground text-xs mt-0.5 line-clamp-2">
                          {etapa.descricao || "(sem descricao)"}
                        </p>
                        {etapa.ferramenta && (
                          <p className="text-xs text-muted-foreground mt-0.5">
                            Ferramenta: {etapa.ferramenta}
                          </p>
                        )}
                        {etapa.imagePreview && (
                          <Badge variant="outline" className="text-xs mt-1">Com imagem</Badge>
                        )}
                      </>
                    )}
                    {etapa.tipo === "ramificacao" && (
                      <>
                        {etapa.pergunta && (
                          <p className="text-xs text-muted-foreground mt-0.5">
                            Condicao: {etapa.pergunta}
                          </p>
                        )}
                        <div className="mt-1.5 space-y-1">
                          {(etapa.ramificacoes || []).map((ramo, ri) => {
                            const colors = RAMO_COLORS[ri % RAMO_COLORS.length];
                            return (
                              <div key={ri} className={`pl-3 border-l-2 ${colors.border} py-0.5`}>
                                <p className="text-xs">
                                  <span className={`font-medium ${colors.text}`}>{ramo.nome || `Ramo ${ri + 1}`}:</span>{" "}
                                  <span className="text-muted-foreground">
                                    {ramo.sub_etapas.length} sub-etapa{ramo.sub_etapas.length !== 1 ? "s" : ""}
                                    {" — "}
                                    {ramo.apos_ramo === "continua" ? "continua" : "encerra"}
                                  </span>
                                </p>
                              </div>
                            );
                          })}
                        </div>
                      </>
                    )}
                  </div>
                ))}
              </div>
            </div>

            {observacoes && (
              <div>
                <span className="text-sm text-muted-foreground">Observacoes:</span>
                <p className="text-sm mt-1 whitespace-pre-wrap">{observacoes}</p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Submit */}
        <Button
          onClick={handleSubmit}
          disabled={submitting || !isValid}
          className="w-full h-12 font-semibold text-base gap-2"
          size="lg"
        >
          {submitting ? (
            <Loader2 className="h-5 w-5 animate-spin" />
          ) : (
            <CheckCircle2 className="h-5 w-5" />
          )}
          Enviar Procedimento
        </Button>
      </div>
    </div>
  );
}
