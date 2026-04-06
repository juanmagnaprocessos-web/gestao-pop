import { ProcessoDados, Etapa } from "../types";
import { emptyEtapa } from "../helpers";
import { EtapaEditor } from "../EtapaEditor";
import { Button } from "@/components/ui/button";
import { Plus } from "lucide-react";
import { FieldWithHelp } from "../FieldWithHelp";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { useMemo } from "react";
import { parseFerramentas } from "../helpers";

interface Props {
  dados: ProcessoDados;
  onChange: (updater: (prev: ProcessoDados) => ProcessoDados) => void;
  uploadImage?: (stepNumber: number, file: File) => Promise<string>;
  errors?: Record<string, string>;
}

export function SectionPassoAPasso({ dados, onChange, uploadImage }: Props) {
  const ferramentasList = useMemo(
    () => parseFerramentas(dados.ferramentas),
    [dados.ferramentas]
  );

  const updateEtapas = (fn: (etapas: Etapa[]) => Etapa[]) =>
    onChange((d) => ({ ...d, etapas: fn(d.etapas) }));

  const addEtapa = () => updateEtapas((es) => [...es, emptyEtapa()]);

  const removeEtapa = (index: number) =>
    updateEtapas((es) => (es.length <= 1 ? es : es.filter((_, i) => i !== index)));

  const updateEtapa = (index: number, fn: (e: Etapa) => Etapa) =>
    updateEtapas((es) => {
      const next = [...es];
      next[index] = fn(next[index]);
      return next;
    });

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-display font-bold text-foreground">
          Passo a passo
        </h2>
        <p className="text-sm text-muted-foreground mt-1">
          Detalhe as etapas que compoem este processo do inicio ao fim.
        </p>
      </div>

      {/* Ferramentas (compartilhadas pelo processo todo) */}
      <div className="space-y-2">
        <Label>Ferramentas utilizadas no processo (separadas por virgula)</Label>
        <Input
          value={dados.ferramentas}
          onChange={(e) =>
            onChange((d) => ({ ...d, ferramentas: e.target.value }))
          }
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
        <p className="text-xs text-muted-foreground italic">
          Lista geral das ferramentas usadas. Voce pode informar tambem por etapa abaixo.
        </p>
      </div>

      {/* Etapas */}
      <div className="space-y-4">
        {dados.etapas.map((etapa, i) => (
          <EtapaEditor
            key={i}
            etapa={etapa}
            index={i}
            total={dados.etapas.length}
            onUpdate={(fn) => updateEtapa(i, fn)}
            onRemove={() => removeEtapa(i)}
            uploadImage={uploadImage}
          />
        ))}
        <Button variant="outline" onClick={addEtapa} className="gap-1.5 w-full">
          <Plus className="h-4 w-4" /> Adicionar Etapa
        </Button>
      </div>
    </div>
  );
}
