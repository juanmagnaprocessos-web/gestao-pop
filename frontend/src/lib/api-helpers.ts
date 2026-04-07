import api from "@/api/client";
import axios from "axios";
import formClient, { setFormJwt, clearFormJwt } from "@/lib/formClient";

// Departamentos
export async function fetchDepartments() {
  const { data } = await api.get("/departamentos");
  return data as Array<{ id: number; nome: string; sigla: string; criado_em: string }>;
}

// Processos
export async function fetchProcesses() {
  const { data } = await api.get("/processos");
  return data as any[];
}

export async function fetchProcessById(id: number) {
  const { data } = await api.get(`/processos/${id}`);
  return data as any;
}

export async function fetchProcessHistory(id: number) {
  const { data } = await api.get(`/processos/${id}/historico`);
  return data as any[];
}

export async function updateProcessStatus(id: number, status: string, comentarios?: string) {
  const { data } = await api.patch(`/processos/${id}/status`, { status, comentarios });
  return data;
}

export async function updateProcessDados(
  id: number,
  dados: any,
  data_revisao?: string
) {
  const { data } = await api.patch(`/processos/${id}/dados`, { dados, data_revisao });
  return data as { mensagem: string; processo_id: number };
}

export async function fetchProcessCount() {
  const { data } = await api.get("/processos/contagem");
  return data as Record<string, number>;
}

export async function fetchExpiringProcesses(dias: number = 30) {
  const { data } = await api.get(`/processos/vencendo?dias=${dias}`);
  return data as any[];
}

// Solicitacoes
export async function fetchTokens() {
  const { data } = await api.get("/solicitacoes/tokens");
  return data as any[];
}

export async function createSolicitation(nome_processo: string, departamento_id: number, data_revisao?: string) {
  const { data } = await api.post("/solicitacoes", { nome_processo, departamento_id, data_revisao });
  return data as { processo_id: number; token: string };
}

// Import de POP a partir de Word
export interface ImportWordSuccess {
  processo_id: number;
  codigo: string;
  nome: string;
  departamento_id: number;
  campos_extraidos: string[];
  warnings: string[];
  formato: "A" | "B";
}

export interface ImportWordNeedsDepartamento {
  erro: "departamento_nao_identificado";
  preview: {
    nome: string;
    campos_extraidos: string[];
    warnings: string[];
    formato: "A" | "B";
  };
}

export type ImportWordResponse = ImportWordSuccess | ImportWordNeedsDepartamento;

export async function importarProcessoWord(
  file: File,
  departamentoId?: number,
): Promise<ImportWordResponse> {
  const formData = new FormData();
  formData.append("file", file);
  if (departamentoId !== undefined) {
    formData.append("departamento_id", String(departamentoId));
  }
  const { data } = await api.post("/processos/import-word", formData);
  return data as ImportWordResponse;
}

// ═══════════════════════════════════════════════════════════════
// Formulario publico — rascunho persistente + login vinculado
// ═══════════════════════════════════════════════════════════════

export type EstadoFormulario =
  | "nao_encontrado"
  | "expirado"
  | "enviado"
  | "novo"
  | "rascunho";

export interface StatusFormulario {
  estado: EstadoFormulario;
  nome_processo: string | null;
  tem_acesso_criado: boolean;
}

export async function fetchFormularioStatus(token: string): Promise<StatusFormulario> {
  // Sem auth — usa axios cru para nao carregar nenhum JWT
  const { data } = await axios.get(`/api/formulario/${token}/status`);
  return data;
}

export async function claimFormulario(
  token: string,
  body: { nome: string; email: string; senha: string }
) {
  // Sem auth — usa axios cru (sem interceptor)
  const { data } = await axios.post(`/api/formulario/${token}/claim`, body);
  setFormJwt(token, data.access_token);
  return data as { access_token: string; user: any };
}

export async function loginFormulario(
  token: string,
  body: { email: string; senha: string }
) {
  // Login pelo endpoint global, mas em axios cru — NAO toca no localStorage
  const { data } = await axios.post(`/api/auth/login`, body);
  setFormJwt(token, data.access_token);
  return data as { access_token: string; user: any };
}

export async function fetchFormulario(token: string) {
  const { data } = await formClient.get(`/formulario/${token}`);
  return data as {
    token: string;
    tipo: string;
    processo: any;
    rascunho: { dados: any; atualizado_em: string } | null;
  };
}

export async function salvarRascunhoFormulario(
  token: string,
  dados: any,
  signal?: AbortSignal
) {
  const { data } = await formClient.patch(
    `/formulario/${token}/rascunho`,
    { dados },
    { signal }
  );
  return data as { atualizado_em: string };
}

export async function enviarFormulario(
  token: string,
  preenchido_por: string,
  dados: any,
  data_revisao?: string
) {
  const { data } = await formClient.post(`/formulario/${token}`, {
    preenchido_por,
    dados,
    data_revisao,
  });
  clearFormJwt(token);
  return data;
}

export async function uploadStepImage(token: string, stepNumber: number, file: File) {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("step_number", String(stepNumber));
  const { data } = await formClient.post(`/formulario/${token}/upload`, formData);
  return data.url as string;
}

// Documentos
export async function generateWord(processoId: number) {
  const response = await api.get(`/documentos/${processoId}/download/word`, {
    responseType: "blob",
  });
  return response;
}

export async function generateFlowchart(processoId: number) {
  const response = await api.get(`/documentos/${processoId}/download/fluxograma`, {
    responseType: "blob",
  });
  return response;
}

export async function generateWordDoc(processoId: number) {
  const response = await api.post(`/documentos/${processoId}/word`, null, {
    responseType: "blob",
  });
  return response;
}

export async function generateFlowchartDoc(processoId: number) {
  const response = await api.post(`/documentos/${processoId}/fluxograma`, null, {
    responseType: "blob",
  });
  return response;
}

export async function fetchMermaidHtml(processoId: number) {
  const { data } = await api.get(`/documentos/${processoId}/mermaid-html`);
  return data as { html: string; mermaid_code: string };
}

export async function createMiroBoard(processoId: number) {
  const { data } = await api.post(`/miro/${processoId}/create-board`);
  return data as { board_url: string; board_id: string; reused: boolean };
}

// Calendario
export async function fetchCalendarReviews(mes?: number, ano?: number) {
  const params = new URLSearchParams();
  if (mes) params.set("mes", String(mes));
  if (ano) params.set("ano", String(ano));
  const { data } = await api.get(`/calendario/revisoes?${params}`);
  return data as any[];
}

export async function fetchUpcomingReviews(dias: number = 30) {
  const { data } = await api.get(`/calendario/proximas?dias=${dias}`);
  return data as any[];
}

// Usuarios
export async function fetchUsers() {
  const { data } = await api.get("/usuarios");
  return data as any[];
}

export async function createUser(nome: string, email: string, senha: string, perfil: string) {
  const { data } = await api.post("/usuarios", { nome, email, senha, perfil });
  return data;
}

export async function updateUser(
  id: number,
  payload: { nome?: string; perfil?: string; ativo?: boolean }
) {
  const { data } = await api.patch(`/usuarios/${id}`, payload);
  return data;
}

export async function resetUserPassword(id: number, nova_senha: string) {
  const { data } = await api.patch(`/usuarios/${id}/senha`, { nova_senha });
  return data;
}

// Notificacoes
export async function fetchNotifications() {
  const { data } = await api.get("/notificacoes");
  return data as any[];
}

// Helper para download de blob
export function downloadBlob(response: any, filename: string) {
  const blob = new Blob([response.data]);
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
