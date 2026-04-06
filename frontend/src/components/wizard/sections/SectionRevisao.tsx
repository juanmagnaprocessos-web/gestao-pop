import { ProcessoDados } from "../types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { parseFerramentas } from "../helpers";

interface Props {
  dados: ProcessoDados;
  nomeProcesso?: string | null;
}

const RAMO_COLORS = [
  "border-blue-300 bg-blue-50 text-blue-700",
  "border-amber-300 bg-amber-50 text-amber-700",
  "border-emerald-300 bg-emerald-50 text-emerald-700",
  "border-purple-300 bg-purple-50 text-purple-700",
];

function Field({ label, value }: { label: string; value: string }) {
  if (!value || !value.trim()) return null;
  return (
    <div>
      <span className="text-xs text-muted-foreground">{label}</span>
      <p className="text-sm whitespace-pre-wrap mt-0.5">{value}</p>
    </div>
  );
}

function Section({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="font-display text-base">{title}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">{children}</CardContent>
    </Card>
  );
}

export function SectionRevisao({ dados, nomeProcesso }: Props) {
  const ferramentas = parseFerramentas(dados.ferramentas);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-display font-bold text-foreground">
          Revise antes de enviar
        </h2>
        <p className="text-sm text-muted-foreground mt-1">
          Confira os dados preenchidos. Para alterar, clique em qualquer secao acima.
        </p>
      </div>

      <Section title="1. Processo">
        <Field label="Setor" value={dados.setor} />
        <Field label="Tipo de processo" value={dados.processoTipo} />
        <Field label="Nome do processo" value={nomeProcesso || ""} />
      </Section>

      <Section title="2. Identificacao">
        <Field label="Nome" value={dados.preenchidoPor} />
        <Field label="Cargo" value={dados.cargo} />
        <Field label="Tempo de execucao" value={dados.tempoExecucao} />
        <Field label="Frequencia" value={dados.frequencia} />
        <Field label="Volume mensal" value={dados.volumeMensal} />
        <Field label="Sucessividade" value={dados.sucessividade} />
      </Section>

      <Section title="3. Objetivo">
        <Field label="Objetivo" value={dados.objetivo} />
        <Field label="Gatilho" value={dados.gatilho} />
        <Field label="Resultado final" value={dados.resultadoFinal} />
        <Field label="Areas impactadas" value={dados.areasImpactadas} />
        <Field label="Participantes" value={dados.participantes} />
      </Section>

      <Section title="4. Passo a Passo">
        {ferramentas.length > 0 && (
          <div>
            <span className="text-xs text-muted-foreground">Ferramentas</span>
            <div className="flex flex-wrap gap-1.5 mt-1">
              {ferramentas.map((f, i) => (
                <Badge key={i} variant="secondary" className="text-xs">
                  {f}
                </Badge>
              ))}
            </div>
          </div>
        )}
        <div>
          <span className="text-xs text-muted-foreground">
            Etapas ({dados.etapas.length})
          </span>
          <div className="space-y-2 mt-2">
            {dados.etapas.map((etapa, i) => (
              <div key={i} className="p-2 border rounded text-sm">
                <p className="font-medium text-primary">
                  {i + 1}. {etapa.titulo || "(sem titulo)"}
                  {etapa.tipo === "ramificacao" && (
                    <Badge variant="outline" className="text-xs ml-2">
                      Decisao
                    </Badge>
                  )}
                </p>
                {etapa.tipo === "atividade" && (
                  <>
                    <p className="text-muted-foreground text-xs mt-0.5 line-clamp-2">
                      {etapa.descricao || "(sem descricao)"}
                    </p>
                    {etapa.ferramenta && (
                      <p className="text-xs text-muted-foreground mt-0.5">
                        Ferramenta: {etapa.ferramenta}
                      </p>
                    )}
                    {etapa.tempoMedio && (
                      <p className="text-xs text-muted-foreground mt-0.5">
                        Tempo medio: {etapa.tempoMedio}
                      </p>
                    )}
                    {etapa.imagePreview && (
                      <Badge variant="outline" className="text-xs mt-1">
                        Com imagem
                      </Badge>
                    )}
                  </>
                )}
                {etapa.tipo === "ramificacao" && (
                  <>
                    {etapa.pergunta && (
                      <p className="text-xs text-muted-foreground mt-0.5">
                        Condicao: {etapa.pergunta}
                      </p>
                    )}
                    {etapa.tempoMedio && (
                      <p className="text-xs text-muted-foreground mt-0.5">
                        Tempo medio: {etapa.tempoMedio}
                      </p>
                    )}
                    <div className="mt-1.5 space-y-1">
                      {(etapa.ramificacoes || []).map((ramo, ri) => (
                        <div
                          key={ri}
                          className={`pl-3 border-l-2 py-0.5 ${RAMO_COLORS[ri % RAMO_COLORS.length]}`}
                        >
                          <p className="text-xs">
                            <span className="font-medium">
                              {ramo.nome || `Ramo ${ri + 1}`}:
                            </span>{" "}
                            <span className="text-muted-foreground">
                              {ramo.sub_etapas.length} sub-etapa
                              {ramo.sub_etapas.length !== 1 ? "s" : ""}{" "}
                              {ramo.apos_ramo === "continua"
                                ? "— continua"
                                : "— encerra"}
                            </span>
                          </p>
                        </div>
                      ))}
                    </div>
                  </>
                )}
              </div>
            ))}
          </div>
        </div>
      </Section>

      <Section title="5. Responsaveis">
        <Field label="Executa normalmente" value={dados.responsavel} />
        <Field label="Substituto" value={dados.substituto} />
        <Field label="Aprovador" value={dados.aprovador} />
        <Field label="Notificados" value={dados.notificados} />
      </Section>

      <Section title="6. Excecoes">
        <Field label="Erros comuns" value={dados.errosComuns} />
        <Field label="Solucoes" value={dados.solucoes} />
        <Field label="Situacoes criticas" value={dados.situacoesCriticas} />
        <Field label="Prazos legais" value={dados.prazosLegais} />
        <Field
          label="Consequencias se nao executado"
          value={dados.consequenciasNaoExecucao}
        />
        <Field label="Regras / Normas" value={dados.regrasNormas} />
      </Section>

      <Section title="7. Melhorias">
        <Field label="O que mudaria" value={dados.oQueMudaria} />
        <Field label="Etapas automatizaveis" value={dados.automatizaveis} />
        <Field
          label="Informacoes que precisam ser validadas"
          value={dados.informacoesValidar}
        />
        <Field label="Feedback adicional" value={dados.feedbackAdicional} />
      </Section>
    </div>
  );
}
