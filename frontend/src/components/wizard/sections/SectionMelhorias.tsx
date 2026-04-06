import { ProcessoDados } from "../types";
import { FieldWithHelp } from "../FieldWithHelp";

interface Props {
  dados: ProcessoDados;
  onChange: (updater: (prev: ProcessoDados) => ProcessoDados) => void;
  errors?: Record<string, string>;
}

export function SectionMelhorias({ dados, onChange, errors = {} }: Props) {
  const setField = <K extends keyof ProcessoDados>(field: K, value: ProcessoDados[K]) =>
    onChange((d) => ({ ...d, [field]: value }));

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-display font-bold text-foreground">
          Sua visao sobre o processo
        </h2>
        <p className="text-sm text-muted-foreground mt-1">
          O que poderia ser melhorado? Sua experiencia conta muito aqui.
        </p>
      </div>

      <div className="space-y-4">
        <FieldWithHelp
          fieldKey="oQueMudaria"
          value={dados.oQueMudaria}
          onChange={(v) => setField("oQueMudaria", v)}
          multiline
          error={errors.oQueMudaria}
        />
        <FieldWithHelp
          fieldKey="automatizaveis"
          value={dados.automatizaveis}
          onChange={(v) => setField("automatizaveis", v)}
          multiline
          error={errors.automatizaveis}
        />
        <FieldWithHelp
          fieldKey="informacoesValidar"
          value={dados.informacoesValidar}
          onChange={(v) => setField("informacoesValidar", v)}
          multiline
          error={errors.informacoesValidar}
        />
        <FieldWithHelp
          fieldKey="feedbackAdicional"
          value={dados.feedbackAdicional}
          onChange={(v) => setField("feedbackAdicional", v)}
          multiline
          error={errors.feedbackAdicional}
        />
      </div>
    </div>
  );
}
