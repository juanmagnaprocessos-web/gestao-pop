// Copy de cada campo do wizard. Centralizado aqui para que mudancas
// de texto nao exijam tocar em componentes JSX.
//
// label: titulo curto exibido acima do input
// helper: dica curta exibida abaixo do input
// ajuda: texto longo exibido no popover quando o usuario clica em "?"

export interface FieldMeta {
  label: string;
  helper: string;
  ajuda: string;
}

export const FIELD_META: Record<string, FieldMeta> = {
  // ─── Sec 1 — Processo ────────────────────────────────────────
  setor: {
    label: "Setor",
    helper: "Ex: RH, Sinistro, Financeiro",
    ajuda:
      "O setor (departamento) responsavel por este processo. Geralmente vem pre-preenchido a partir do link que voce recebeu — so altere se estiver errado.",
  },
  processoTipo: {
    label: "Processo",
    helper: "Ex: Admissao, Pagamento, Atendimento",
    ajuda:
      "Categoria geral do processo dentro do setor. Use uma palavra ou expressao curta que identifique o tipo de atividade.",
  },

  // ─── Sec 2 — Identificacao ───────────────────────────────────
  preenchidoPor: {
    label: "Seu nome",
    helper: "Como voce gostaria de ser identificado",
    ajuda:
      "Seu nome completo. Sera registrado como autor do mapeamento e utilizado para contato em caso de duvidas sobre as informacoes preenchidas.",
  },
  cargo: {
    label: "Seu cargo",
    helper: "Ex: Analista de RH, Coordenador",
    ajuda:
      "O cargo que voce ocupa atualmente. Ajuda a entender o nivel de envolvimento e responsabilidade no processo.",
  },
  tempoExecucao: {
    label: "Ha quanto tempo voce executa este processo?",
    helper: "Ex: 6 meses, 2 anos, desde 2020",
    ajuda:
      "Tempo de experiencia que voce tem com este processo especifico. Quanto mais tempo, mais detalhes voce pode fornecer.",
  },
  frequencia: {
    label: "Com que frequencia este processo acontece?",
    helper: "Ex: Diaria, Semanal, Mensal, Sob demanda",
    ajuda:
      "Quantas vezes este processo e' executado. Pode ser regular (todo dia, toda semana) ou irregular (sob demanda, quando ocorre algum evento).",
  },
  volumeMensal: {
    label: "Volume aproximado de execucoes por mes",
    helper: "Ex: 50, ate 100, cerca de 30",
    ajuda:
      "Estimativa de quantas vezes o processo e' executado num mes tipico. Use numeros aproximados — nao precisa ser exato.",
  },
  sucessividade: {
    label: "Sucessividade",
    helper: "Este processo depende de algum outro? Gera proximo?",
    ajuda:
      "Descreva se este processo recebe entrada de outro processo (ex: 'depende do fechamento da folha de pagamento') ou gera saida para outro (ex: 'gera os dados para o relatorio mensal').",
  },

  // ─── Sec 3 — Objetivo ────────────────────────────────────────
  objetivo: {
    label: "Qual e o objetivo deste processo?",
    helper: "1-3 frases sobre o proposito",
    ajuda:
      "Para que serve este processo? Pense no 'para que' ele existe — qual e' o resultado que ele pretende garantir para a empresa, para os clientes ou para a equipe.",
  },
  gatilho: {
    label: "Onde este processo comeca? Qual e o gatilho?",
    helper: "Ex: Quando recebo o e-mail de aprovacao",
    ajuda:
      "O evento, situacao ou solicitacao que da inicio a execucao do processo. Pode ser uma data fixa, um pedido, um e-mail, uma notificacao do sistema, etc.",
  },
  resultadoFinal: {
    label: "Onde este processo termina? Qual e o resultado final?",
    helper: "Ex: O cliente recebe o documento por e-mail",
    ajuda:
      "O entregavel ou marca de conclusao do processo. O que existe ou esta diferente apos a execucao? Pode ser um documento, um registro, um aviso, uma transferencia.",
  },
  areasImpactadas: {
    label: "Quais areas ou setores sao impactados?",
    helper: "Ex: TI, Financeiro, Compras",
    ajuda:
      "Quais outras equipes ou departamentos recebem alguma coisa deste processo, dependem dele, ou precisam ser comunicados quando ele acontece.",
  },
  participantes: {
    label: "Quem sao as pessoas que participam deste processo?",
    helper: "Liste os papeis ou nomes envolvidos",
    ajuda:
      "Todas as pessoas, papeis ou cargos que tem alguma acao dentro do processo — nao so quem executa, mas tambem quem aprova, recebe, valida, etc.",
  },

  // ─── Sec 4 — Passo a Passo ───────────────────────────────────
  // (etapas tem suas proprias labels dentro de EtapaEditor)

  // ─── Sec 5 — Responsaveis ────────────────────────────────────
  responsavel: {
    label: "Quem executa este processo normalmente?",
    helper: "Cargo ou nome da pessoa principal",
    ajuda:
      "A pessoa ou papel que normalmente conduz o processo do inicio ao fim. Se sao varias pessoas, mencione a principal.",
  },
  substituto: {
    label: "Existe um substituto quando essa pessoa esta ausente?",
    helper: "Quem assume quando ela falta",
    ajuda:
      "Se a pessoa principal estiver de ferias, doente ou indisponivel, quem assume a responsabilidade pelo processo? Se nao houver, escreva 'nenhum'.",
  },
  aprovador: {
    label: "Quem aprova ou valida alguma etapa?",
    helper: "Quem e em que momento",
    ajuda:
      "Pessoa ou cargo que precisa autorizar ou conferir o trabalho em algum ponto antes do processo continuar. Pode haver mais de um — descreva cada momento.",
  },
  notificados: {
    label: "Quem precisa ser notificado quando o processo e concluido?",
    helper: "Lista de pessoas, equipes ou sistemas",
    ajuda:
      "Quem recebe um aviso, e-mail, notificacao ou relatorio quando o processo termina. Pode ser uma pessoa, um time inteiro ou ate um sistema automatizado.",
  },

  // ─── Sec 6 — Excecoes ────────────────────────────────────────
  errosComuns: {
    label: "Erros ou falhas mais comuns",
    helper: "Problemas que acontecem com mais frequencia",
    ajuda:
      "Liste os erros, atrasos ou problemas que acontecem com regularidade na execucao deste processo. Ajuda a antecipar pontos de atencao para quem for executar pela primeira vez.",
  },
  solucoes: {
    label: "Qual a solucao para esses problemas?",
    helper: "Como voce contorna ou corrige",
    ajuda:
      "Para cada erro/problema mencionado acima, descreva como voce normalmente resolve ou contorna. Pode ser uma correcao, uma compensacao manual, ou um pedido de apoio.",
  },
  situacoesCriticas: {
    label: "Ja ocorreu alguma situacao critica? Como foi resolvida?",
    helper: "Casos extremos que deram trabalho",
    ajuda:
      "Casos atipicos, urgentes ou de alto impacto que ja aconteceram com este processo. Inclui o problema e como foi resolvido — serve de aprendizado para o time.",
  },
  prazosLegais: {
    label: "Prazos legais, contratuais ou internos que nao podem ser perdidos",
    helper: "Datas-limite criticas",
    ajuda:
      "Existe alguma data, prazo legal, exigencia regulamentaria ou acordo contratual que precisa ser respeitado obrigatoriamente neste processo? Liste cada um.",
  },
  consequenciasNaoExecucao: {
    label: "O que acontece se este processo nao for executado?",
    helper: "Impactos para a empresa ou cliente",
    ajuda:
      "Imagine que o processo simplesmente nao foi feito. Quais sao as consequencias? Pode ser financeiro, legal, operacional, reputacional, ou para o cliente final.",
  },
  regrasNormas: {
    label: "Regras, normas, leis ou politicas internas que regem este processo",
    helper: "Ex: CLT, LGPD, ISO 9001, politica interna",
    ajuda:
      "Liste qualquer regulamento, norma, lei ou politica interna da empresa que precisa ser observado durante a execucao do processo. Ajuda a manter conformidade.",
  },

  // ─── Sec 7 — Melhorias ───────────────────────────────────────
  oQueMudaria: {
    label: "O que voce mudaria neste processo se pudesse?",
    helper: "Sua opiniao sincera",
    ajuda:
      "Imagine que voce e' o dono do processo e tem total liberdade. O que voce melhoraria ou simplificaria? Pode ser pequeno ou grande — qualquer ideia conta.",
  },
  automatizaveis: {
    label: "Existe alguma etapa manual que poderia ser automatizada?",
    helper: "Tarefas repetitivas que tomam tempo",
    ajuda:
      "Pense nas atividades manuais que voce faz toda vez (copiar, colar, comparar, etc). Quais delas poderiam ser feitas por um sistema, planilha ou robo?",
  },
  informacoesValidar: {
    label: "Existe alguma informacao que voce precisaria que fosse validada?",
    helper: "Dados em que voce nao tem total certeza",
    ajuda:
      "Existe alguma decisao ou dado neste processo onde voce gostaria de uma confirmacao adicional, mas hoje nao tem? Quem poderia validar?",
  },
  feedbackAdicional: {
    label: "Ha algo importante que nao foi perguntado ainda?",
    helper: "Qualquer observacao livre sobre o processo",
    ajuda:
      "Espaco aberto para qualquer informacao que voce considere relevante mas que nao se encaixou nas perguntas anteriores. Vale tudo: contexto, historico, observacoes pessoais.",
  },
};
