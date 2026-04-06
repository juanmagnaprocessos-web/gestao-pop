import { useState, useEffect, useMemo, useRef } from "react";
import { useParams } from "react-router-dom";
import axios from "axios";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useToast } from "@/hooks/use-toast";
import {
  Loader2,
  CheckCircle2,
  AlertTriangle,
  Save,
  CloudOff,
} from "lucide-react";
import {
  fetchFormularioStatus,
  fetchFormulario,
  salvarRascunhoFormulario,
  enviarFormulario,
  uploadStepImage,
} from "@/lib/api-helpers";
import { useDebouncedEffect } from "@/hooks/useDebouncedEffect";
import { FormWizard, clearWizardState } from "@/components/wizard/FormWizard";
import { ProcessoDados } from "@/components/wizard/types";
import {
  emptyProcessoDados,
  hidratarDados,
  parseFerramentas,
} from "@/components/wizard/helpers";
import magnaLogo from "@/assets/magna-logo.png";

type Fase =
  | "loading"
  | "nao_encontrado"
  | "expirado"
  | "enviado"
  | "carregando_form"
  | "preenchendo";

type SaveStatus = "idle" | "salvando" | "salvo" | "erro";

export default function FormularioPublico() {
  const { token } = useParams<{ token: string }>();
  const { toast } = useToast();

  // Maquina de estados do fluxo
  const [fase, setFase] = useState<Fase>("loading");
  const [nomeProcesso, setNomeProcesso] = useState<string | null>(null);
  const [departamentoNome, setDepartamentoNome] = useState<string | null>(null);
  const [comentariosAnalista, setComentariosAnalista] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // Autosave
  const [saveStatus, setSaveStatus] = useState<SaveStatus>("idle");
  const [ultimoSalvo, setUltimoSalvo] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const snapshotRef = useRef<string>("");
  const initializedRef = useRef(false);

  // Dados do formulario (estado unico)
  const [dados, setDados] = useState<ProcessoDados>(emptyProcessoDados());

  const carregarFormulario = async () => {
    if (!token) return;
    setFase("carregando_form");
    initializedRef.current = false;
    try {
      const data = await fetchFormulario(token);
      setNomeProcesso(data.processo?.nome || null);
      setDepartamentoNome(data.processo?.departamento_nome || null);
      setComentariosAnalista(data.processo?.comentarios || null);

      // Setor pre-preenchido a partir do departamento_nome (se nao houver setor definido)
      const setorPreenchido = data.processo?.departamento_nome || "";

      // Prioriza rascunho; se nao houver, cai para processo.dados (caso revisao)
      if (data.rascunho?.dados) {
        const hidr = hidratarDados(data.rascunho.dados);
        if (!hidr.setor) hidr.setor = setorPreenchido;
        setDados(hidr);
        setUltimoSalvo(data.rascunho.atualizado_em);
      } else if (data.processo?.dados) {
        const raw =
          typeof data.processo.dados === "string"
            ? JSON.parse(data.processo.dados)
            : data.processo.dados;
        const hidr = hidratarDados(raw);
        if (!hidr.setor) hidr.setor = setorPreenchido;
        setDados(hidr);
      } else {
        // Processo novo: so pre-preenche o setor
        setDados((d) => ({ ...d, setor: setorPreenchido }));
      }
      setFase("preenchendo");
    } catch (err: any) {
      if (err?.response?.status === 400) {
        setFase("enviado");
      } else if (err?.response?.status === 404) {
        setFase("nao_encontrado");
      } else {
        setFase("nao_encontrado");
      }
    }
  };

  useEffect(() => {
    if (!token) return;
    // Sem auth: vai direto pro formulario apos checar status do token.
    fetchFormularioStatus(token)
      .then((status) => {
        setNomeProcesso(status.nome_processo);
        if (status.estado === "nao_encontrado") return setFase("nao_encontrado");
        if (status.estado === "expirado") return setFase("expirado");
        if (status.estado === "enviado") return setFase("enviado");
        // 'novo' ou 'rascunho' — ambos vao direto pro formulario
        carregarFormulario();
      })
      .catch(() => setFase("nao_encontrado"));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  // Snapshot serializavel do estado atual (sem File que nao serializa).
  // Inclui TODOS os campos novos do ProcessoDados expandido.
  const dadosParaAutosave = useMemo(
    () => ({
      // Sec 1
      setor: dados.setor,
      processoTipo: dados.processoTipo,
      // Sec 2
      preenchidoPor: dados.preenchidoPor,
      cargo: dados.cargo,
      tempoExecucao: dados.tempoExecucao,
      frequencia: dados.frequencia,
      volumeMensal: dados.volumeMensal,
      sucessividade: dados.sucessividade,
      // Sec 3
      objetivo: dados.objetivo,
      gatilho: dados.gatilho,
      resultadoFinal: dados.resultadoFinal,
      areasImpactadas: dados.areasImpactadas,
      participantes: dados.participantes,
      // Sec 4
      ferramentas: dados.ferramentas,
      etapas: dados.etapas.map((e) => ({
        titulo: e.titulo,
        descricao: e.descricao,
        ferramenta: e.ferramenta,
        tempoMedio: e.tempoMedio,
        tipo: e.tipo,
        pergunta: e.pergunta,
        ramificacoes: e.ramificacoes,
        imagem_url: e.imagem_url,
      })),
      // Sec 5
      responsavel: dados.responsavel,
      substituto: dados.substituto,
      aprovador: dados.aprovador,
      notificados: dados.notificados,
      // Sec 6
      errosComuns: dados.errosComuns,
      solucoes: dados.solucoes,
      situacoesCriticas: dados.situacoesCriticas,
      prazosLegais: dados.prazosLegais,
      consequenciasNaoExecucao: dados.consequenciasNaoExecucao,
      regrasNormas: dados.regrasNormas,
      // Sec 7
      oQueMudaria: dados.oQueMudaria,
      automatizaveis: dados.automatizaveis,
      informacoesValidar: dados.informacoesValidar,
      feedbackAdicional: dados.feedbackAdicional,
      // Outros
      observacoes: dados.observacoes,
    }),
    [dados]
  );

  // Autosave debounced com AbortController
  useDebouncedEffect(
    () => {
      if (fase !== "preenchendo" || !token) return;
      const serial = JSON.stringify(dadosParaAutosave);

      if (!initializedRef.current) {
        initializedRef.current = true;
        snapshotRef.current = serial;
        return;
      }
      if (serial === snapshotRef.current) return;
      snapshotRef.current = serial;

      if (abortRef.current) abortRef.current.abort();
      const ctrl = new AbortController();
      abortRef.current = ctrl;
      setSaveStatus("salvando");

      salvarRascunhoFormulario(token, dadosParaAutosave, ctrl.signal)
        .then((res) => {
          if (ctrl.signal.aborted) return;
          setSaveStatus("salvo");
          setUltimoSalvo(res.atualizado_em);
        })
        .catch((err) => {
          if (axios.isCancel(err) || ctrl.signal.aborted) return;
          setSaveStatus("erro");
        });
    },
    [dadosParaAutosave, fase],
    1500
  );

  const handleSubmit = async () => {
    if (!token) return;
    setSubmitting(true);
    try {
      // Upload images first (only for atividade etapas with local File)
      const etapasComUrls = await Promise.all(
        dados.etapas.map(async (etapa, i) => {
          let imagem_url = etapa.imagem_url;
          if (etapa.tipo === "atividade" && etapa.imageFile) {
            imagem_url = await uploadStepImage(token, i + 1, etapa.imageFile);
          }
          const base: any = {
            titulo: etapa.titulo,
            tipo: etapa.tipo,
            tempoMedio: etapa.tempoMedio,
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

      // Payload completo: campos legados em snake_case + novos em camelCase
      const payloadDados: any = {
        // Identificacao do processo
        nome_processo: nomeProcesso || "",
        // Sec 1
        setor: dados.setor,
        processoTipo: dados.processoTipo,
        // Sec 2 (preenchidoPor vai como preenchido_por separado abaixo)
        cargo: dados.cargo,
        tempoExecucao: dados.tempoExecucao,
        frequencia: dados.frequencia,
        volumeMensal: dados.volumeMensal,
        sucessividade: dados.sucessividade,
        // Sec 3
        objetivo: dados.objetivo,
        gatilho: dados.gatilho,
        resultadoFinal: dados.resultadoFinal,
        areasImpactadas: dados.areasImpactadas,
        participantes: dados.participantes,
        // Sec 4
        ferramentas: parseFerramentas(dados.ferramentas),
        etapas: etapasComUrls,
        // Sec 5
        responsavel: dados.responsavel,
        substituto: dados.substituto,
        aprovador: dados.aprovador,
        notificados: dados.notificados,
        // Sec 6
        errosComuns: dados.errosComuns,
        solucoes: dados.solucoes,
        situacoesCriticas: dados.situacoesCriticas,
        prazosLegais: dados.prazosLegais,
        consequenciasNaoExecucao: dados.consequenciasNaoExecucao,
        regrasNormas: dados.regrasNormas,
        // Sec 7
        oQueMudaria: dados.oQueMudaria,
        automatizaveis: dados.automatizaveis,
        informacoesValidar: dados.informacoesValidar,
        feedbackAdicional: dados.feedbackAdicional,
        // Outros
        observacoes: dados.observacoes,
      };

      // Cancela autosave pendente antes de submeter
      if (abortRef.current) abortRef.current.abort();

      // data_revisao: nao e mais campo do publico — backend usa default 1 ano
      await enviarFormulario(token, dados.preenchidoPor, payloadDados);

      // Limpa estado do wizard
      clearWizardState(token);

      setFase("enviado");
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

  const formatHora = (iso: string | null) => {
    if (!iso) return "";
    try {
      const d = new Date(iso);
      return d.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
    } catch {
      return "";
    }
  };

  // ═════════════════════════════════════════════════════════════
  // Renderizacao por fase
  // ═════════════════════════════════════════════════════════════

  if (fase === "loading" || fase === "carregando_form") {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  if (fase === "expirado" || fase === "nao_encontrado") {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background p-4">
        <Card className="max-w-md w-full text-center">
          <CardContent className="py-12">
            <AlertTriangle className="h-12 w-12 mx-auto text-destructive mb-4" />
            <h2 className="text-xl font-display font-bold mb-2">
              {fase === "expirado" ? "Link Expirado" : "Link Invalido"}
            </h2>
            <p className="text-muted-foreground text-sm">
              {fase === "expirado"
                ? "Este link expirou. Solicite um novo link ao analista."
                : "Este link nao e valido. Verifique com o analista."}
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (fase === "enviado") {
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

  // ═════════════════════════════════════════════════════════════
  // Fase: preenchendo
  // ═════════════════════════════════════════════════════════════

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Header sticky com indicador de autosave */}
      <div className="border-b bg-card sticky top-0 z-10">
        <div className="max-w-3xl mx-auto px-4 py-4 flex items-center gap-3">
          <img src={magnaLogo} alt="Magna" className="h-8" />
          <div className="flex-1 min-w-0">
            <h1 className="font-display font-bold text-foreground">
              Processos e Projetos
            </h1>
            <p className="text-xs text-muted-foreground truncate">
              {nomeProcesso}
              {departamentoNome ? ` — ${departamentoNome}` : ""}
            </p>
          </div>
          <div className="text-xs flex items-center gap-1.5 shrink-0">
            {saveStatus === "salvando" && (
              <>
                <Loader2 className="h-3 w-3 animate-spin text-muted-foreground" />
                <span className="text-muted-foreground">Salvando...</span>
              </>
            )}
            {saveStatus === "salvo" && (
              <>
                <Save className="h-3 w-3 text-success" />
                <span className="text-muted-foreground">
                  Salvo{ultimoSalvo ? ` às ${formatHora(ultimoSalvo)}` : ""}
                </span>
              </>
            )}
            {saveStatus === "erro" && (
              <>
                <CloudOff className="h-3 w-3 text-destructive" />
                <span className="text-destructive">Erro ao salvar</span>
              </>
            )}
            {saveStatus === "idle" && ultimoSalvo && (
              <>
                <Save className="h-3 w-3 text-muted-foreground" />
                <span className="text-muted-foreground">
                  Rascunho de {formatHora(ultimoSalvo)}
                </span>
              </>
            )}
          </div>
        </div>
      </div>

      {/* Comentarios do analista (revisao) */}
      {comentariosAnalista && (
        <div className="max-w-3xl mx-auto w-full px-4 pt-4">
          <Card className="border-primary/20 bg-primary/5">
            <CardHeader className="pb-2">
              <CardTitle className="font-display text-sm">
                Observacoes do Analista
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-foreground whitespace-pre-wrap">
                {comentariosAnalista}
              </p>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Wizard com 8 secoes */}
      <FormWizard
        dados={dados}
        onChange={setDados}
        mode="public"
        onSubmit={handleSubmit}
        isSubmitting={submitting}
        nomeProcesso={nomeProcesso}
        uploadImage={(step, file) => uploadStepImage(token!, step, file)}
        persistKey={token}
        stickyFooter={true}
      />
    </div>
  );
}
