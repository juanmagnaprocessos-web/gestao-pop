import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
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
import { Plus, Trash2, ImageIcon, ChevronDown } from "lucide-react";
import { Etapa, Ramificacao } from "./types";
import { emptyRamificacao, emptySubEtapa } from "./helpers";

const RAMO_COLORS = [
  { border: "border-blue-300", bg: "bg-blue-50", text: "text-blue-700", dot: "bg-blue-500" },
  { border: "border-amber-300", bg: "bg-amber-50", text: "text-amber-700", dot: "bg-amber-500" },
  { border: "border-emerald-300", bg: "bg-emerald-50", text: "text-emerald-700", dot: "bg-emerald-500" },
  { border: "border-purple-300", bg: "bg-purple-50", text: "text-purple-700", dot: "bg-purple-500" },
];

export interface EtapaEditorProps {
  etapa: Etapa;
  index: number;
  total: number;
  onUpdate: (updater: (e: Etapa) => Etapa) => void;
  onRemove: () => void;
  uploadImage?: (stepNumber: number, file: File) => Promise<string>;
}

export function EtapaEditor({
  etapa,
  index,
  total,
  onUpdate,
  onRemove,
  uploadImage,
}: EtapaEditorProps) {
  const i = index;

  const setField = <K extends keyof Etapa>(field: K, value: Etapa[K]) =>
    onUpdate((e) => ({ ...e, [field]: value }));

  const handleImageFile = async (file: File) => {
    if (!uploadImage) {
      onUpdate((e) => ({
        ...e,
        imageFile: file,
        imagePreview: URL.createObjectURL(file),
      }));
      return;
    }
    try {
      const url = await uploadImage(i + 1, file);
      onUpdate((e) => ({
        ...e,
        imageFile: file,
        imagePreview: URL.createObjectURL(file),
        imagem_url: url,
      }));
    } catch {
      onUpdate((e) => ({
        ...e,
        imageFile: file,
        imagePreview: URL.createObjectURL(file),
      }));
    }
  };

  const changeTipo = (newTipo: "atividade" | "ramificacao") => {
    onUpdate((e) => {
      const next = { ...e };
      if (newTipo === "ramificacao") {
        next.pergunta = next.pergunta || "";
        next.ramificacoes = next.ramificacoes || [
          emptyRamificacao("Caminho A"),
          emptyRamificacao("Caminho B"),
        ];
      }
      next.tipo = newTipo;
      return next;
    });
  };

  // ─── Helpers de ramificacao ─────────────────────────────────
  const updateRamos = (fn: (ramos: Ramificacao[]) => Ramificacao[]) =>
    onUpdate((e) => ({ ...e, ramificacoes: fn(e.ramificacoes || []) }));

  const addRamificacao = () =>
    updateRamos((ramos) => {
      if (ramos.length >= 4) return ramos;
      const letra = String.fromCharCode(65 + ramos.length);
      return [...ramos, emptyRamificacao(`Caminho ${letra}`)];
    });

  const removeRamificacao = (ramoIndex: number) =>
    updateRamos((ramos) => {
      if (ramos.length <= 2) return ramos;
      const next = [...ramos];
      next.splice(ramoIndex, 1);
      return next;
    });

  const updateRamificacao = (ramoIndex: number, field: keyof Ramificacao, value: any) =>
    updateRamos((ramos) => {
      const next = [...ramos];
      next[ramoIndex] = { ...next[ramoIndex], [field]: value };
      return next;
    });

  const addSubEtapa = (ramoIndex: number) =>
    updateRamos((ramos) => {
      const next = [...ramos];
      next[ramoIndex] = {
        ...next[ramoIndex],
        sub_etapas: [...next[ramoIndex].sub_etapas, emptySubEtapa()],
      };
      return next;
    });

  const removeSubEtapa = (ramoIndex: number, subIndex: number) =>
    updateRamos((ramos) => {
      const next = [...ramos];
      const subs = [...next[ramoIndex].sub_etapas];
      subs.splice(subIndex, 1);
      next[ramoIndex] = { ...next[ramoIndex], sub_etapas: subs };
      return next;
    });

  const updateSubEtapa = (
    ramoIndex: number,
    subIndex: number,
    field: "titulo" | "descricao" | "ferramenta",
    value: string
  ) =>
    updateRamos((ramos) => {
      const next = [...ramos];
      const subs = [...next[ramoIndex].sub_etapas];
      subs[subIndex] = { ...subs[subIndex], [field]: value };
      next[ramoIndex] = { ...next[ramoIndex], sub_etapas: subs };
      return next;
    });

  const renderRamificacao = (ramo: Ramificacao, ramoIndex: number) => {
    const colors = RAMO_COLORS[ramoIndex % RAMO_COLORS.length];
    return (
      <Collapsible key={ramoIndex} defaultOpen>
        <div className={`border-l-4 ${colors.border} rounded-lg overflow-hidden`}>
          <CollapsibleTrigger
            className={`flex items-center gap-2 w-full text-left p-3 ${colors.bg} hover:brightness-95 transition`}
          >
            <div className={`h-2.5 w-2.5 rounded-full ${colors.dot}`} />
            <ChevronDown className={`h-4 w-4 ${colors.text} transition-transform`} />
            <span className={`text-sm font-semibold ${colors.text} flex-1`}>
              {ramo.nome || `Ramificacao ${ramoIndex + 1}`}
            </span>
            <Badge variant="outline" className="text-xs">
              {ramo.apos_ramo === "continua" ? "Continua no fluxo" : "Encerra"}
            </Badge>
            {(etapa.ramificacoes?.length || 0) > 2 && (
              <Button
                variant="ghost"
                size="sm"
                onClick={(ev) => {
                  ev.stopPropagation();
                  removeRamificacao(ramoIndex);
                }}
              >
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
                    onChange={(e) => updateRamificacao(ramoIndex, "nome", e.target.value)}
                    placeholder="Ex: Aprovado, Completa, Com erro..."
                    className="h-8 text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">Apos esta ramificacao</Label>
                  <Select
                    value={ramo.apos_ramo}
                    onValueChange={(val) => updateRamificacao(ramoIndex, "apos_ramo", val)}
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
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => removeSubEtapa(ramoIndex, si)}
                        >
                          <Trash2 className="h-3 w-3 text-destructive" />
                        </Button>
                      )}
                    </div>
                    <div className="space-y-1">
                      <Label className="text-xs">Titulo</Label>
                      <Input
                        value={sub.titulo}
                        onChange={(e) =>
                          updateSubEtapa(ramoIndex, si, "titulo", e.target.value)
                        }
                        placeholder="Titulo da sub-etapa"
                        className="h-8 text-sm"
                      />
                    </div>
                    <div className="space-y-1">
                      <Label className="text-xs">Descricao</Label>
                      <Textarea
                        value={sub.descricao}
                        onChange={(e) =>
                          updateSubEtapa(ramoIndex, si, "descricao", e.target.value)
                        }
                        placeholder="Descreva o que fazer neste passo"
                        rows={2}
                        className="text-sm"
                      />
                    </div>
                    <div className="space-y-1">
                      <Label className="text-xs">Ferramenta</Label>
                      <Input
                        value={sub.ferramenta}
                        onChange={(e) =>
                          updateSubEtapa(ramoIndex, si, "ferramenta", e.target.value)
                        }
                        placeholder="Ferramenta utilizada"
                        className="h-8 text-sm"
                      />
                    </div>
                  </div>
                ))}
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => addSubEtapa(ramoIndex)}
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
    <div className="p-4 border rounded-lg space-y-3 relative">
      {/* Header com nome + switch decisao + remover */}
      <div className="flex items-center justify-between flex-wrap gap-2">
        <span className="font-display font-bold text-primary">Etapa {i + 1}</span>
        <div className="flex items-center gap-3 ml-auto">
          <div className="flex items-center gap-2">
            <Switch
              id={`decisao-${i}`}
              checked={etapa.tipo === "ramificacao"}
              onCheckedChange={(checked) =>
                changeTipo(checked ? "ramificacao" : "atividade")
              }
            />
            <Label htmlFor={`decisao-${i}`} className="text-sm cursor-pointer">
              É ponto de decisão?
            </Label>
          </div>
          {total > 1 && (
            <Button variant="ghost" size="sm" onClick={onRemove}>
              <Trash2 className="h-4 w-4 text-destructive" />
            </Button>
          )}
        </div>
      </div>

      <div className="space-y-2">
        <Label>Titulo *</Label>
        <Input
          value={etapa.titulo}
          onChange={(e) => setField("titulo", e.target.value)}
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
              onChange={(e) => setField("descricao", e.target.value)}
              placeholder="Descreva esta etapa detalhadamente..."
              rows={3}
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label>Ferramenta utilizada nesta etapa</Label>
              <Input
                value={etapa.ferramenta}
                onChange={(e) => setField("ferramenta", e.target.value)}
                placeholder="Ex: Quiver, ERP, Planilha"
              />
            </div>
            <div className="space-y-2">
              <Label>Quanto tempo leva esta etapa, em media?</Label>
              <Input
                value={etapa.tempoMedio}
                onChange={(e) => setField("tempoMedio", e.target.value)}
                placeholder="Ex: 5 minutos, 2 horas"
              />
            </div>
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
                  onClick={() =>
                    onUpdate((e) => ({
                      ...e,
                      imageFile: null,
                      imagePreview: null,
                      imagem_url: null,
                    }))
                  }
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
                    if (file) handleImageFile(file);
                  }}
                />
              </label>
            )}
          </div>
        </>
      )}

      {etapa.tipo === "ramificacao" && (
        <div className="space-y-4 pt-1">
          <div className="space-y-2">
            <Label>Quanto tempo leva esta etapa, em media?</Label>
            <Input
              value={etapa.tempoMedio}
              onChange={(e) => setField("tempoMedio", e.target.value)}
              placeholder="Ex: 5 minutos, 2 horas"
            />
          </div>
          <div className="space-y-2">
            <Label>Condicao / Pergunta *</Label>
            <Input
              value={etapa.pergunta || ""}
              onChange={(e) => setField("pergunta", e.target.value)}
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
                  onClick={addRamificacao}
                  className="gap-1 text-xs"
                >
                  <Plus className="h-3 w-3" /> Adicionar Ramificacao
                </Button>
              )}
            </div>
            {(etapa.ramificacoes || []).map((ramo, ri) => renderRamificacao(ramo, ri))}
          </div>
        </div>
      )}
    </div>
  );
}
