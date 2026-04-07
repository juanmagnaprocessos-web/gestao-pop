import { useState, useEffect } from "react";
import { Upload, Loader2, CheckCircle2, AlertTriangle } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
  DialogDescription,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useToast } from "@/hooks/use-toast";
import {
  fetchDepartments,
  importarProcessoWord,
  ImportWordSuccess,
} from "@/lib/api-helpers";

interface ImportWordDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSuccess: (result: ImportWordSuccess) => void;
}

export function ImportWordDialog({
  open,
  onOpenChange,
  onSuccess,
}: ImportWordDialogProps) {
  const { toast } = useToast();
  const [file, setFile] = useState<File | null>(null);
  const [departamentoId, setDepartamentoId] = useState<string>("");
  const [departamentos, setDepartamentos] = useState<
    Array<{ id: number; nome: string; sigla: string }>
  >([]);
  const [loading, setLoading] = useState(false);
  const [needsDepartamento, setNeedsDepartamento] = useState(false);
  const [previewWarnings, setPreviewWarnings] = useState<string[]>([]);
  const [previewCampos, setPreviewCampos] = useState<string[]>([]);

  useEffect(() => {
    if (open) {
      fetchDepartments().then(setDepartamentos).catch(() => setDepartamentos([]));
    } else {
      // Reset ao fechar
      setFile(null);
      setDepartamentoId("");
      setNeedsDepartamento(false);
      setPreviewWarnings([]);
      setPreviewCampos([]);
    }
  }, [open]);

  const handleSubmit = async () => {
    if (!file) {
      toast({ variant: "destructive", title: "Selecione um arquivo .docx" });
      return;
    }
    setLoading(true);
    try {
      const depId = departamentoId ? Number(departamentoId) : undefined;
      const result = await importarProcessoWord(file, depId);

      // Checa se backend pediu departamento manual
      if ("erro" in result && result.erro === "departamento_nao_identificado") {
        setNeedsDepartamento(true);
        setPreviewWarnings(result.preview.warnings);
        setPreviewCampos(result.preview.campos_extraidos);
        toast({
          title: "Departamento nao identificado",
          description: "Selecione o departamento e tente novamente.",
        });
        setLoading(false);
        return;
      }

      // Sucesso
      const success = result as ImportWordSuccess;
      toast({
        title: "POP importado com sucesso",
        description: `${success.codigo} — ${success.campos_extraidos.length} campos extraidos`,
      });
      onSuccess(success);
      onOpenChange(false);
    } catch (err: any) {
      const msg =
        err?.response?.data?.detail ||
        err?.message ||
        "Erro ao importar Word";
      toast({ variant: "destructive", title: "Falha no import", description: msg });
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle className="font-display flex items-center gap-2">
            <Upload className="h-5 w-5" /> Importar POP do Word
          </DialogTitle>
          <DialogDescription>
            Envie um arquivo .docx. O sistema vai extrair os campos automaticamente
            e criar um processo com status <span className="font-medium">pendente</span>.
            Voce pode revisar e editar via "Editar" antes de aprovar.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-2">
          <div className="space-y-1.5">
            <Label htmlFor="word-file">Arquivo Word (.docx)</Label>
            <Input
              id="word-file"
              type="file"
              accept=".docx"
              onChange={(e) => {
                const f = e.target.files?.[0] || null;
                setFile(f);
                setNeedsDepartamento(false);
                setPreviewWarnings([]);
                setPreviewCampos([]);
              }}
              disabled={loading}
            />
            {file && (
              <p className="text-xs text-muted-foreground">
                {file.name} — {(file.size / 1024).toFixed(1)} KB
              </p>
            )}
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="dep-select">
              Departamento{" "}
              {needsDepartamento ? (
                <span className="text-destructive">(obrigatorio)</span>
              ) : (
                <span className="text-muted-foreground text-xs">(opcional — deteccao automatica)</span>
              )}
            </Label>
            <Select
              value={departamentoId}
              onValueChange={setDepartamentoId}
              disabled={loading}
            >
              <SelectTrigger id="dep-select">
                <SelectValue placeholder="Detectar do arquivo" />
              </SelectTrigger>
              <SelectContent>
                {departamentos.map((d) => (
                  <SelectItem key={d.id} value={String(d.id)}>
                    {d.nome} ({d.sigla})
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {needsDepartamento && (
            <div className="rounded-md border border-amber-300 bg-amber-50 p-3 text-sm">
              <div className="flex items-start gap-2">
                <AlertTriangle className="h-4 w-4 text-amber-600 mt-0.5 shrink-0" />
                <div className="space-y-1">
                  <p className="font-medium text-amber-900">
                    Departamento nao detectado automaticamente
                  </p>
                  <p className="text-xs text-amber-800">
                    O nome do arquivo nao tem sigla reconhecida (ex: POP-BO-001).
                    Selecione o departamento acima e clique em Importar de novo.
                  </p>
                  {previewCampos.length > 0 && (
                    <p className="text-xs text-amber-800">
                      Campos que serao extraidos: <span className="font-medium">{previewCampos.length}</span>
                    </p>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>

        <DialogFooter>
          <Button
            variant="outline"
            onClick={() => onOpenChange(false)}
            disabled={loading}
          >
            Cancelar
          </Button>
          <Button onClick={handleSubmit} disabled={!file || loading} className="gap-1.5">
            {loading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <CheckCircle2 className="h-4 w-4" />
            )}
            Importar
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
