import { ProcessoDados } from "../types";
import { FieldWithHelp } from "../FieldWithHelp";

interface Props {
  dados: ProcessoDados;
  onChange: (updater: (prev: ProcessoDados) => ProcessoDados) => void;
  errors?: Record<string, string>;
}

export function SectionObjetivo({ dados, onChange, errors = {} }: Props) {
  const setField = <K extends keyof ProcessoDados>(field: K, value: ProcessoDados[K]) =>
    onChange((d) => ({ ...d, [field]: value }));

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-display font-bold text-foreground">
          Objetivo e abrangencia
        </h2>
        <p className="text-sm text-muted-foreground mt-1">
          Onde este processo comeca, onde termina e quem ele atinge.
        </p>
      </div>

      <div className="space-y-4">
        <FieldWithHelp
          fieldKey="objetivo"
          value={dados.objetivo}
          onChange={(v) => setField("objetivo", v)}
          required
          multiline
          error={errors.objetivo}
        />
        <FieldWithHelp
          fieldKey="gatilho"
          value={dados.gatilho}
          onChange={(v) => setField("gatilho", v)}
          multiline
          error={errors.gatilho}
        />
        <FieldWithHelp
          fieldKey="resultadoFinal"
          value={dados.resultadoFinal}
          onChange={(v) => setField("resultadoFinal", v)}
          multiline
          error={errors.resultadoFinal}
        />
        <FieldWithHelp
          fieldKey="areasImpactadas"
          value={dados.areasImpactadas}
          onChange={(v) => setField("areasImpactadas", v)}
          multiline
          error={errors.areasImpactadas}
        />
        <FieldWithHelp
          fieldKey="participantes"
          value={dados.participantes}
          onChange={(v) => setField("participantes", v)}
          multiline
          error={errors.participantes}
        />
      </div>
    </div>
  );
}
