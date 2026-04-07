import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";
import path from "path";

// ─────────────────────────────────────────────────────────────────────────────
// IMPORTANTE: a config `server.proxy` abaixo SO afeta `npm run dev` (Vite dev
// server). Em producao, o frontend e' buildado com `npm run build`, gerando
// arquivos estaticos em `dist/`. Esses estaticos sao servidos por um reverse
// proxy (Nginx, IIS ou similar) que tambem deve rotear `/api`, `/uploads` e
// `/saida` pro backend FastAPI. Os clientes Axios usam URLs relativas
// (`/api/...`), entao funcionam em qualquer hostname/porta sem alteracao.
// Ver `backend/.env.example` e o plano de deploy pra mais detalhes.
// ─────────────────────────────────────────────────────────────────────────────
export default defineConfig({
  server: {
    host: "::",
    port: 5175,
    strictPort: true,
    proxy: {
      "/api": {
        target: "http://localhost:8001",
        changeOrigin: true,
      },
      "/uploads": {
        target: "http://localhost:8001",
        changeOrigin: true,
      },
      "/saida": {
        target: "http://localhost:8001",
        changeOrigin: true,
      },
    },
  },
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
    dedupe: [
      "react",
      "react-dom",
      "react/jsx-runtime",
      "react/jsx-dev-runtime",
      "@tanstack/react-query",
      "@tanstack/query-core",
    ],
  },
});
