import { ProcessoDados } from "../types";
import { FieldWithHelp } from "../FieldWithHelp";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";

interface Props {
  dados: ProcessoDados;
  onChange: (updater: (prev: ProcessoDados) => ProcessoDados) => void;
  /** Nome do processo (vem do metadado, read-only no formulario) */
  nomeProcesso?: string | null;
  errors?: Record<string, string>;
}

export function SectionProcesso({ dados, onChange, nomeProcesso, errors = {} }: Props) {
  const setField = <K extends keyof ProcessoDados>(field: K, value: ProcessoDados[K]) =>
    onChange((d) => ({ ...d, [field]: value }));

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-display font-bold text-foreground">
          Qual processo voce vai mapear hoje?
        </h2>
        <p className="text-sm text-muted-foreground mt-1">
          Selecione o setor e o processo para comecar.
        </p>
      </div>

      <div className="space-y-4">
        <FieldWithHelp
          fieldKey="setor"
          value={dados.setor}
          onChange={(v) => setField("setor", v)}
          error={errors.setor}
        />

        <FieldWithHelp
          fieldKey="processoTipo"
          value={dados.processoTipo}
          onChange={(v) => setField("processoTipo", v)}
          error={errors.processoTipo}
        />

        {/* Nome do processo: read-only, vem do backend */}
        <div className="space-y-1.5">
          <Label className="text-sm">Nome do processo</Label>
          <Input
            value={nomeProcesso || ""}
            disabled
            className="bg-muted/50"
            placeholder="(definido pelo administrador)"
          />
          <p className="text-xs text-muted-foreground italic">
            Este campo foi definido pelo administrador ao criar a solicitacao.
          </p>
        </div>
      </div>
    </div>
  );
}
