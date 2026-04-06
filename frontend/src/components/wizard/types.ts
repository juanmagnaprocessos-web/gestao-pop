// Tipos compartilhados pelo wizard de POP. Definidos aqui para que tanto
// FormularioPublico (mode public) quanto Processos (mode admin) usem o
// mesmo formato de dados — sem duplicacao.

export interface SubEtapa {
  titulo: string;
  descricao: string;
  ferramenta: string;
}

export interface Ramificacao {
  nome: string;
  sub_etapas: SubEtapa[];
  apos_ramo: "continua" | "encerra";
}

export interface Etapa {
  titulo: string;
  descricao: string;
  ferramenta: string;
  tempoMedio: string; // NOVO — texto livre tipo "5 minutos"
  tipo: "atividade" | "ramificacao";
  pergunta?: string;
  ramificacoes?: Ramificacao[];
  imageFile?: File | null;
  imagePreview?: string | null;
  imagem_url?: string | null;
}

// Estrutura completa do formulario. Todos os campos sao string para
// compatibilidade com inputs/textareas. Apenas etapas e' uma colecao.
export interface ProcessoDados {
  // Sec 1 — Processo
  setor: string;
  processoTipo: string;

  // Sec 2 — Identificacao
  preenchidoPor: string;
  cargo: string;
  tempoExecucao: string;
  frequencia: string;
  volumeMensal: string;
  sucessividade: string;

  // Sec 3 — Objetivo
  objetivo: string;
  gatilho: string;
  resultadoFinal: string;
  areasImpactadas: string;
  participantes: string;

  // Sec 4 — Passo a Passo
  etapas: Etapa[];
  ferramentas: string; // string com virgulas; convertido para array no payload

  // Sec 5 — Responsaveis
  responsavel: string;
  substituto: string;
  aprovador: string;
  notificados: string;

  // Sec 6 — Excecoes
  errosComuns: string;
  solucoes: string;
  situacoesCriticas: string;
  prazosLegais: string;
  consequenciasNaoExecucao: string;
  regrasNormas: string;

  // Sec 7 — Melhorias
  oQueMudaria: string;
  automatizaveis: string;
  informacoesValidar: string;
  feedbackAdicional: string;

  // Campo livre extra (mantido por compatibilidade com processos antigos)
  observacoes: string;
}

export type WizardMode = "public" | "admin";

export interface ValidationResult {
  ok: boolean;
  errors: Record<string, string>;
}
