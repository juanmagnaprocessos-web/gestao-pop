import {
  ProcessoDados,
  Etapa,
  SubEtapa,
  Ramificacao,
  ValidationResult,
} from "./types";

// ═══════════════════════════════════════════════════════════════
// Factories
// ═══════════════════════════════════════════════════════════════

export const emptySubEtapa = (): SubEtapa => ({
  titulo: "",
  descricao: "",
  ferramenta: "",
});

export const emptyRamificacao = (nome: string = ""): Ramificacao => ({
  nome,
  sub_etapas: [emptySubEtapa()],
  apos_ramo: "continua",
});

export const emptyEtapa = (): Etapa => ({
  titulo: "",
  descricao: "",
  ferramenta: "",
  tempoMedio: "",
  tipo: "atividade",
  imageFile: null,
  imagePreview: null,
  imagem_url: null,
});

export const emptyProcessoDados = (): ProcessoDados => ({
  setor: "",
  processoTipo: "",
  preenchidoPor: "",
  cargo: "",
  tempoExecucao: "",
  frequencia: "",
  volumeMensal: "",
  sucessividade: "",
  objetivo: "",
  gatilho: "",
  resultadoFinal: "",
  areasImpactadas: "",
  participantes: "",
  etapas: [emptyEtapa()],
  ferramentas: "",
  responsavel: "",
  substituto: "",
  aprovador: "",
  notificados: "",
  errosComuns: "",
  solucoes: "",
  situacoesCriticas: "",
  prazosLegais: "",
  consequenciasNaoExecucao: "",
  regrasNormas: "",
  oQueMudaria: "",
  automatizaveis: "",
  informacoesValidar: "",
  feedbackAdicional: "",
  observacoes: "",
});

// ═══════════════════════════════════════════════════════════════
// Utilitarios
// ═══════════════════════════════════════════════════════════════

export function parseFerramentas(raw: string): string[] {
  return raw
    .split(",")
    .map((f) => f.trim())
    .filter(Boolean);
}

// ═══════════════════════════════════════════════════════════════
// Hidratacao: converte JSON do servidor para o shape do form.
// Trata fallback de nomes camelCase/snake_case e processos antigos
// que nao tem os campos novos.
// ═══════════════════════════════════════════════════════════════

function pick<T = string>(raw: any, ...keys: string[]): T | "" {
  for (const k of keys) {
    if (raw && raw[k] !== undefined && raw[k] !== null) return raw[k] as T;
  }
  return "" as any;
}

function hidratarEtapas(rawEtapas: any[] | undefined): Etapa[] {
  if (!Array.isArray(rawEtapas) || rawEtapas.length === 0) {
    return [emptyEtapa()];
  }
  return rawEtapas.map((e: any) => ({
    titulo: e.titulo || "",
    descricao: e.descricao || "",
    ferramenta: e.ferramenta || "",
    tempoMedio: e.tempoMedio || e.tempo_medio || "",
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
  }));
}

export function hidratarDados(raw: any): ProcessoDados {
  if (!raw || typeof raw !== "object") return emptyProcessoDados();

  // Ferramentas: pode vir como array (legado) ou string
  const ferramentasRaw = raw.ferramentas;
  const ferramentas = Array.isArray(ferramentasRaw)
    ? ferramentasRaw.join(", ")
    : typeof ferramentasRaw === "string"
    ? ferramentasRaw
    : "";

  return {
    // Sec 1
    setor: pick(raw, "setor", "departamento_nome"),
    processoTipo: pick(raw, "processoTipo", "processo_tipo"),
    // Sec 2
    preenchidoPor: pick(raw, "preenchidoPor", "preenchido_por"),
    cargo: pick(raw, "cargo"),
    tempoExecucao: pick(raw, "tempoExecucao", "tempo_execucao"),
    frequencia: pick(raw, "frequencia"),
    volumeMensal: pick(raw, "volumeMensal", "volume_mensal"),
    sucessividade: pick(raw, "sucessividade"),
    // Sec 3
    objetivo: pick(raw, "objetivo"),
    gatilho: pick(raw, "gatilho"),
    resultadoFinal: pick(raw, "resultadoFinal", "resultado_final"),
    areasImpactadas: pick(raw, "areasImpactadas", "areas_impactadas"),
    participantes: pick(raw, "participantes"),
    // Sec 4
    etapas: hidratarEtapas(raw.etapas),
    ferramentas,
    // Sec 5
    responsavel: pick(raw, "responsavel"),
    substituto: pick(raw, "substituto"),
    aprovador: pick(raw, "aprovador"),
    notificados: pick(raw, "notificados"),
    // Sec 6
    errosComuns: pick(raw, "errosComuns", "erros_comuns"),
    solucoes: pick(raw, "solucoes"),
    situacoesCriticas: pick(raw, "situacoesCriticas", "situacoes_criticas"),
    prazosLegais: pick(raw, "prazosLegais", "prazos_legais"),
    consequenciasNaoExecucao: pick(
      raw,
      "consequenciasNaoExecucao",
      "consequencias_nao_execucao"
    ),
    regrasNormas: pick(raw, "regrasNormas", "regras_normas"),
    // Sec 7
    oQueMudaria: pick(raw, "oQueMudaria", "o_que_mudaria"),
    automatizaveis: pick(raw, "automatizaveis"),
    informacoesValidar: pick(raw, "informacoesValidar", "informacoes_validar"),
    feedbackAdicional: pick(raw, "feedbackAdicional", "feedback_adicional"),
    // Outros
    observacoes: pick(raw, "observacoes"),
  };
}

// ═══════════════════════════════════════════════════════════════
// Validacao das etapas (Sec 4)
// ═══════════════════════════════════════════════════════════════

export function validarEtapas(etapas: Etapa[]): ValidationResult {
  const errors: Record<string, string> = {};
  let ok = true;
  etapas.forEach((e, i) => {
    if (e.titulo.trim() === "") {
      errors[`etapa-${i}-titulo`] = "Titulo obrigatorio";
      ok = false;
    }
    if (e.tipo === "atividade" && e.descricao.trim() === "") {
      errors[`etapa-${i}-descricao`] = "Descricao obrigatoria";
      ok = false;
    }
    if (e.tipo === "ramificacao") {
      if (!e.pergunta || e.pergunta.trim() === "") {
        errors[`etapa-${i}-pergunta`] = "Pergunta obrigatoria";
        ok = false;
      }
      if (!e.ramificacoes || e.ramificacoes.length < 2) {
        errors[`etapa-${i}-ramificacoes`] = "Pelo menos 2 ramos";
        ok = false;
      }
      if (e.ramificacoes?.some((r) => r.nome.trim() === "")) {
        errors[`etapa-${i}-ramo-nome`] = "Nome do caminho obrigatorio";
        ok = false;
      }
      if (
        e.ramificacoes?.some(
          (r) =>
            !r.sub_etapas.length ||
            r.sub_etapas.every((s) => s.titulo.trim() === "")
        )
      ) {
        errors[`etapa-${i}-sub-etapas`] = "Cada ramo precisa de sub-etapa";
        ok = false;
      }
    }
  });
  return { ok, errors };
}

// ═══════════════════════════════════════════════════════════════
// Validators por secao do wizard (8 indices: 0..7)
// Estrategia: so manter os obrigatorios atuais (preenchidoPor,
// objetivo, etapas validas). Os 22 campos novos sao todos opcionais.
// ═══════════════════════════════════════════════════════════════

export const sectionValidators: Array<(d: ProcessoDados) => ValidationResult> = [
  // 0 — Processo (tudo opcional)
  (_d) => ({ ok: true, errors: {} }),

  // 1 — Identificacao (preenchidoPor obrigatorio)
  (d) =>
    d.preenchidoPor.trim()
      ? { ok: true, errors: {} }
      : {
          ok: false,
          errors: { preenchidoPor: "Informe o nome do preenchedor" },
        },

  // 2 — Objetivo (objetivo obrigatorio)
  (d) =>
    d.objetivo.trim()
      ? { ok: true, errors: {} }
      : { ok: false, errors: { objetivo: "Descreva o objetivo" } },

  // 3 — Passo a Passo (validar etapas)
  (d) => validarEtapas(d.etapas),

  // 4 — Responsaveis (opcional)
  (_d) => ({ ok: true, errors: {} }),

  // 5 — Excecoes (opcional)
  (_d) => ({ ok: true, errors: {} }),

  // 6 — Melhorias (opcional)
  (_d) => ({ ok: true, errors: {} }),

  // 7 — Revisao (apenas re-checa todos os anteriores)
  (_d) => ({ ok: true, errors: {} }),
];

// Validacao global (usada pelo botao Enviar)
export function computeIsValid(d: ProcessoDados): boolean {
  // Roda validators das secoes 0..6 (a 7 e revisao readonly)
  for (let i = 0; i < 7; i++) {
    if (!sectionValidators[i](d).ok) return false;
  }
  return true;
}

// Validacao permissiva (usada no admin) — so checa o minimo absoluto
// para evitar bloquear edicao de processos legados.
export function computeIsValidPermissive(d: ProcessoDados): boolean {
  if (!d.preenchidoPor.trim()) return false;
  if (!d.objetivo.trim()) return false;
  if (!validarEtapas(d.etapas).ok) return false;
  return true;
}
