import { ProcessoDados } from "../types";
import { FieldWithHelp } from "../FieldWithHelp";

interface Props {
  dados: ProcessoDados;
  onChange: (updater: (prev: ProcessoDados) => ProcessoDados) => void;
  errors?: Record<string, string>;
}

export function SectionExcecoes({ dados, onChange, errors = {} }: Props) {
  const setField = <K extends keyof ProcessoDados>(field: K, value: ProcessoDados[K]) =>
    onChange((d) => ({ ...d, [field]: value }));

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-display font-bold text-foreground">
          O que pode dar errado?
        </h2>
        <p className="text-sm text-muted-foreground mt-1">
          E muito importante para garantir que o proximo executor funcione mesmo em situacoes dificeis.
        </p>
      </div>

      <div className="space-y-4">
        <FieldWithHelp
          fieldKey="errosComuns"
          value={dados.errosComuns}
          onChange={(v) => setField("errosComuns", v)}
          multiline
          error={errors.errosComuns}
        />
        <FieldWithHelp
          fieldKey="solucoes"
          value={dados.solucoes}
          onChange={(v) => setField("solucoes", v)}
          multiline
          error={errors.solucoes}
        />
        <FieldWithHelp
          fieldKey="situacoesCriticas"
          value={dados.situacoesCriticas}
          onChange={(v) => setField("situacoesCriticas", v)}
          multiline
          error={errors.situacoesCriticas}
        />
        <FieldWithHelp
          fieldKey="prazosLegais"
          value={dados.prazosLegais}
          onChange={(v) => setField("prazosLegais", v)}
          multiline
          error={errors.prazosLegais}
        />
        <FieldWithHelp
          fieldKey="consequenciasNaoExecucao"
          value={dados.consequenciasNaoExecucao}
          onChange={(v) => setField("consequenciasNaoExecucao", v)}
          multiline
          error={errors.consequenciasNaoExecucao}
        />
        <FieldWithHelp
          fieldKey="regrasNormas"
          value={dados.regrasNormas}
          onChange={(v) => setField("regrasNormas", v)}
          multiline
          error={errors.regrasNormas}
        />
      </div>
    </div>
  );
}
