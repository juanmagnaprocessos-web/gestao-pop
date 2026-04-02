import { useState, useEffect, useRef, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { useToast } from "@/hooks/use-toast";
import { ArrowLeft, Loader2, Download } from "lucide-react";
import { fetchMermaidHtml } from "@/lib/api-helpers";

const DRAWIO_ORIGIN = "https://embed.diagrams.net";
const DRAWIO_URL = `${DRAWIO_ORIGIN}/?embed=1&spin=1&proto=json&saveAndExit=1&noSaveBtn=0&noExitBtn=0`;

export default function FluxogramaEditor() {
  const { processoId } = useParams<{ processoId: string }>();
  const navigate = useNavigate();
  const { toast } = useToast();
  const iframeRef = useRef<HTMLIFrameElement>(null);
  const [loading, setLoading] = useState(true);
  const [initialXml, setInitialXml] = useState<string | null>(null);
  const [drawioReady, setDrawioReady] = useState(false);
  const sentRef = useRef(false);

  // 1. Buscar SVG do Mermaid (renderizado pelo browser) para carregar no Draw.io
  useEffect(() => {
    if (!processoId) return;
    let cancelled = false;

    const loadMermaid = async () => {
      try {
        const result = await fetchMermaidHtml(Number(processoId));

        // Renderizar Mermaid num iframe oculto para extrair o SVG
        const tempDiv = document.createElement("div");
        tempDiv.style.cssText = "position:absolute;left:-9999px;width:1200px;height:800px;";
        document.body.appendChild(tempDiv);

        const tempIframe = document.createElement("iframe");
        tempIframe.style.cssText = "width:1200px;height:800px;border:0;";
        tempIframe.srcdoc = result.html;
        tempDiv.appendChild(tempIframe);

        // Polling ate o Mermaid renderizar o SVG (max 10s)
        const svgStr = await new Promise<string | null>((resolve) => {
          let attempts = 0;
          const maxAttempts = 40; // 40 x 250ms = 10s
          const poll = setInterval(() => {
            attempts++;
            try {
              const svg = tempIframe.contentDocument?.querySelector("svg");
              if (svg) {
                clearInterval(poll);
                svg.setAttribute("width", "100%");
                svg.removeAttribute("height");
                resolve(new XMLSerializer().serializeToString(svg));
              } else if (attempts >= maxAttempts) {
                clearInterval(poll);
                resolve(null);
              }
            } catch {
              // iframe pode nao estar acessivel ainda
              if (attempts >= maxAttempts) {
                clearInterval(poll);
                resolve(null);
              }
            }
          }, 250);
        });

        document.body.removeChild(tempDiv);

        if (cancelled) return;

        if (svgStr) {
          setInitialXml(svgStr);
        } else {
          toast({ variant: "destructive", title: "Nao foi possivel renderizar o fluxograma" });
          setLoading(false);
        }
      } catch (err) {
        console.error(err);
        if (!cancelled) {
          toast({ variant: "destructive", title: "Erro ao carregar fluxograma" });
          setLoading(false);
        }
      }
    };

    loadMermaid();
    return () => { cancelled = true; };
  }, [processoId, toast]);

  // 2. Comunicacao com Draw.io via postMessage — handler unico
  const handleMessage = useCallback(
    (evt: MessageEvent) => {
      if (evt.origin !== DRAWIO_ORIGIN) return;
      if (typeof evt.data !== "string") return;

      let msg: any;
      try { msg = JSON.parse(evt.data); } catch { return; }

      if (msg.event === "init") {
        setDrawioReady(true);
        setLoading(false);
      } else if (msg.event === "save") {
        toast({ title: "Diagrama salvo na sessao" });
      } else if (msg.event === "exit") {
        navigate("/processos");
      } else if (msg.event === "export") {
        if (msg.data) {
          const mimeType = msg.format === "png" ? "image/png" : "image/svg+xml";
          const byteString = atob(msg.data.split(",").pop() || msg.data);
          const ab = new ArrayBuffer(byteString.length);
          const ia = new Uint8Array(ab);
          for (let i = 0; i < byteString.length; i++) ia[i] = byteString.charCodeAt(i);
          const blob = new Blob([ab], { type: mimeType });
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url;
          a.download = `fluxograma.${msg.format || "svg"}`;
          a.click();
          URL.revokeObjectURL(url);
        }
      }
    },
    [navigate, toast]
  );

  useEffect(() => {
    window.addEventListener("message", handleMessage);
    return () => window.removeEventListener("message", handleMessage);
  }, [handleMessage]);

  // 3. Enviar diagrama ao Draw.io — UMA UNICA VEZ quando ambos estiverem prontos
  useEffect(() => {
    if (!drawioReady || !initialXml || sentRef.current) return;
    sentRef.current = true;

    iframeRef.current?.contentWindow?.postMessage(
      JSON.stringify({
        action: "load",
        xml: initialXml,
      }),
      DRAWIO_ORIGIN
    );
  }, [drawioReady, initialXml]);

  const handleExport = (format: "svg" | "png") => {
    iframeRef.current?.contentWindow?.postMessage(
      JSON.stringify({ action: "export", format }),
      DRAWIO_ORIGIN
    );
  };

  return (
    <div className="h-screen flex flex-col bg-background">
      {/* Header */}
      <div className="flex items-center gap-3 px-4 py-3 border-b bg-card shrink-0">
        <Button variant="outline" size="sm" className="gap-1.5" onClick={() => navigate("/processos")}>
          <ArrowLeft className="h-3.5 w-3.5" /> Voltar
        </Button>
        <h1 className="font-display font-bold text-foreground flex-1">Editor de Fluxograma</h1>
        <Button variant="outline" size="sm" className="gap-1.5" onClick={() => handleExport("svg")}>
          <Download className="h-3.5 w-3.5" /> SVG
        </Button>
        <Button variant="outline" size="sm" className="gap-1.5" onClick={() => handleExport("png")}>
          <Download className="h-3.5 w-3.5" /> PNG
        </Button>
      </div>

      {/* Editor */}
      <div className="flex-1 relative">
        {loading && (
          <div className="absolute inset-0 flex items-center justify-center bg-background/80 z-10">
            <div className="flex flex-col items-center gap-3">
              <Loader2 className="h-8 w-8 animate-spin text-primary" />
              <p className="text-sm text-muted-foreground">Carregando editor...</p>
            </div>
          </div>
        )}
        <iframe
          ref={iframeRef}
          src={DRAWIO_URL}
          className="w-full h-full border-0"
          title="Editor Draw.io"
        />
      </div>
    </div>
  );
}
