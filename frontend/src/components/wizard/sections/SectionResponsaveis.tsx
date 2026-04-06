import { ProcessoDados } from "../types";
import { FieldWithHelp } from "../FieldWithHelp";

interface Props {
  dados: ProcessoDados;
  onChange: (updater: (prev: ProcessoDados) => ProcessoDados) => void;
  errors?: Record<string, string>;
}

export function SectionResponsaveis({ dados, onChange, errors = {} }: Props) {
  const setField = <K extends keyof ProcessoDados>(field: K, value: ProcessoDados[K]) =>
    onChange((d) => ({ ...d, [field]: value }));

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-display font-bold text-foreground">
          Responsabilidades
        </h2>
        <p className="text-sm text-muted-foreground mt-1">
          Quem faz, quem aprova, quem precisa saber.
        </p>
      </div>

      <div className="space-y-4">
        <FieldWithHelp
          fieldKey="responsavel"
          value={dados.responsavel}
          onChange={(v) => setField("responsavel", v)}
          error={errors.responsavel}
        />
        <FieldWithHelp
          fieldKey="substituto"
          value={dados.substituto}
          onChange={(v) => setField("substituto", v)}
          error={errors.substituto}
        />
        <FieldWithHelp
          fieldKey="aprovador"
          value={dados.aprovador}
          onChange={(v) => setField("aprovador", v)}
          multiline
          error={errors.aprovador}
        />
        <FieldWithHelp
          fieldKey="notificados"
          value={dados.notificados}
          onChange={(v) => setField("notificados", v)}
          multiline
          error={errors.notificados}
        />
      </div>
    </div>
  );
}
