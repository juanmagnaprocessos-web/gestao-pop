import axios from "axios";

// Cliente Axios dedicado ao fluxo do formulario publico.
// - NAO le/escreve em localStorage (onde fica o JWT do admin)
// - JWT do formulario e guardado em sessionStorage por token,
//   para nunca poluir o AuthContext global
// - NAO redireciona para /login em caso de 401 (o fluxo do formulario
//   trata isso renderizando a tela de login propria)

const formClient = axios.create({
  baseURL: "/api",
});

export function formJwtKey(token: string) {
  return `form-jwt-${token}`;
}

export function setFormJwt(token: string, jwt: string) {
  sessionStorage.setItem(formJwtKey(token), jwt);
}

export function getFormJwt(token: string): string | null {
  return sessionStorage.getItem(formJwtKey(token));
}

export function clearFormJwt(token: string) {
  sessionStorage.removeItem(formJwtKey(token));
}

formClient.interceptors.request.use((config) => {
  // O token do formulario vai no path (.../formulario/{token}/...).
  // Extraimos dele para achar o JWT correto em sessionStorage.
  const match = (config.url || "").match(/formulario\/([^/?]+)/);
  if (match) {
    const jwt = getFormJwt(match[1]);
    if (jwt) {
      config.headers.Authorization = `Bearer ${jwt}`;
    }
  }
  return config;
});

// Proposital: nenhum interceptor de response. O caller decide o que fazer
// com 401/403/etc na propria tela do formulario.

export default formClient;
