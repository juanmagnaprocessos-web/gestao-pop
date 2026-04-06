import { ProcessoDados } from "../types";
import { FieldWithHelp } from "../FieldWithHelp";

interface Props {
  dados: ProcessoDados;
  onChange: (updater: (prev: ProcessoDados) => ProcessoDados) => void;
  errors?: Record<string, string>;
}

export function SectionIdentificacao({ dados, onChange, errors = {} }: Props) {
  const setField = <K extends keyof ProcessoDados>(field: K, value: ProcessoDados[K]) =>
    onChange((d) => ({ ...d, [field]: value }));

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-display font-bold text-foreground">
          Sobre o processo
        </h2>
        <p className="text-sm text-muted-foreground mt-1">
          Informacoes sobre voce e o contexto do processo.
        </p>
      </div>

      <div className="space-y-4">
        <FieldWithHelp
          fieldKey="preenchidoPor"
          value={dados.preenchidoPor}
          onChange={(v) => setField("preenchidoPor", v)}
          required
          error={errors.preenchidoPor}
        />
        <FieldWithHelp
          fieldKey="cargo"
          value={dados.cargo}
          onChange={(v) => setField("cargo", v)}
          error={errors.cargo}
        />
        <FieldWithHelp
          fieldKey="tempoExecucao"
          value={dados.tempoExecucao}
          onChange={(v) => setField("tempoExecucao", v)}
          error={errors.tempoExecucao}
        />
        <FieldWithHelp
          fieldKey="frequencia"
          value={dados.frequencia}
          onChange={(v) => setField("frequencia", v)}
          error={errors.frequencia}
        />
        <FieldWithHelp
          fieldKey="volumeMensal"
          value={dados.volumeMensal}
          onChange={(v) => setField("volumeMensal", v)}
          error={errors.volumeMensal}
        />
        <FieldWithHelp
          fieldKey="sucessividade"
          value={dados.sucessividade}
          onChange={(v) => setField("sucessividade", v)}
          multiline
          error={errors.sucessividade}
        />
      </div>
    </div>
  );
}
