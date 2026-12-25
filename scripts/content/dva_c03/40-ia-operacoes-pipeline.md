# 40. IA no pipeline, no diagnóstico e na otimização

## Mapa da aula
Esta aula reúne o uso de ferramentas de IA depois que o código foi escrito:

• apoio a aprovações e verificações no pipeline;
• criação de ambientes com infraestrutura como código;
• validação depois da implantação;
• CloudWatch investigations e AWS Ops Agent;
• consultas de logs em linguagem natural e detecção de anomalias;
• recomendações de desempenho e custo;
• diagnóstico de uma aplicação que usa IA;
• como conferir uma sugestão antes de agir.

## Regra geral: a IA sugere, controles decidem
Uma ferramenta de IA pode resumir mudanças, apontar riscos e propor hipóteses. Ela também pode errar ou responder de forma diferente na próxima execução.

Por isso, separe dois papéis:

• Informação: a IA lê a mudança e escreve um resumo para quem decide.
• Controle: testes, políticas, alarmes e aprovações definem se a mudança segue.

Em sistemas críticos, não use só a opinião de um modelo para liberar a produção. Use-a para ajudar uma pessoa, ou para bloquear e pedir uma análise extra.

## IA dentro do pipeline
Um uso comum é executar a Kiro CLI no modo headless em uma etapa do CodeBuild. Ela pode:

• resumir o que mudou e os riscos;
• verificar se faltam testes;
• analisar os logs de uma etapa que falhou;
• sugerir notas da versão.

Cuidados com a etapa:

• role com acesso mínimo e sem permissão para implantar;
• credencial da ferramenta no Secrets Manager;
• limite de tempo e de custo;
• saída guardada como artefato, para consulta;
• falha previsível: defina o que ocorre se a ferramenta estiver fora do ar.

Um texto dentro do código ou do pull request pode tentar dar ordens ao agente. Trate o conteúdo analisado como não confiável.

```yaml
version: 0.2
env:
  secrets-manager:
    KIRO_API_KEY: prod/kiro:api_key
phases:
  build:
    commands:
      - npm ci
      - npm test -- --ci
      - npx cdk synth --quiet
      - ./scripts/resumir-riscos.sh > resumo-riscos.md
artifacts:
  files:
    - resumo-riscos.md
    - cdk.out/**/*
```

## Aprovação, ambientes e validação
Aprovação: o CodePipeline tem uma ação de aprovação manual. O resumo gerado por IA pode aparecer junto com os resultados dos testes, e a pessoa decide.

Ambientes: uma ferramenta de IA pode gerar um template do CloudFormation ou código do CDK. Antes de aplicar, leia o change set. Preste atenção a substituições de recursos, permissões do IAM e custos.

Validação após a implantação: use verificações objetivas.

• testes de fumaça nos caminhos principais;
• canaries do CloudWatch Synthetics;
• alarmes de erros e latência;
• rollback automático do CodeDeploy quando um alarme dispara.

A IA pode comparar gráficos e logs antes e depois da mudança. O rollback deve depender de um alarme claro, e não de um texto gerado.

## CloudWatch investigations
O CloudWatch investigations é um assistente que reúne sinais relacionados a um problema: métricas, logs, traces, implantações e mudanças registradas no CloudTrail. Ele apresenta observações e hipóteses de causa.

Uma investigação pode começar no console, por um pedido em texto ou por uma ação de alarme.

A investigação não altera os recursos por conta própria. Ela pode sugerir um runbook do Systems Manager, mas a execução é um passo separado.

Se a investigação não encontra dados, verifique se a aplicação produz métricas, logs e traces e se as permissões permitem a leitura. A IA não compensa a falta de observabilidade.

## AWS Ops Agent
O AWS Ops Agent, antes chamado AWS DevOps Agent, investiga incidentes de forma autônoma. Ele relaciona telemetria, código e implantações e propõe planos de mitigação.

Para a prova, guarde a ideia: ferramentas de operações com IA aceleram a investigação, e a equipe confirma a causa e controla a mudança.

O nome desses serviços pode mudar. Em uma questão, identifique a função descrita: investigar um incidente, gerar uma consulta ou recomendar um tamanho.

## Logs: linguagem natural e anomalias
No CloudWatch Logs Insights, você pode descrever a consulta em linguagem natural e receber a sintaxe pronta. Confira o intervalo, os campos e os filtros antes de confiar no resultado.

Exemplo de pedido: "conte os erros por função em intervalos de 5 minutos". A consulta gerada pode ser parecida com a do exemplo.

A detecção de anomalias em logs aprende os padrões de um log group e aponta mudanças, como uma mensagem nova ou um aumento repentino. Ela funciona melhor com logs consistentes, por exemplo, estruturados em JSON.

Uma anomalia é um sinal, e não uma causa. Uma implantação planejada também muda os padrões.

```text
fields @timestamp, @message
| filter level = "ERROR"
| stats count(*) as erros by service, bin(5m)
| sort erros desc
```

## Encontrar oportunidades de otimização
• AWS Compute Optimizer: usa métricas do uso real para recomendar tamanhos, por exemplo, a memória de funções Lambda e o tamanho de instâncias. É preciso ativar o serviço na conta.
• Lambda Power Tuning: ferramenta de código aberto que executa a função com vários tamanhos de memória e compara tempo e custo.
• Traces: mostram qual chamada ocupa o tempo.
• Assistente de código: sugere uma mudança a partir do gargalo medido.

Faça nessa ordem: meça, encontre o maior gargalo, mude uma coisa, meça de novo.

Se 90% do tempo está em chamadas repetidas ao banco, melhorar um laço de 5 ms não muda a experiência. Agrupar chamadas ou usar cache traz mais resultado.

## Diagnosticar uma aplicação que usa IA
Além dos sinais comuns, acompanhe:

• tokens de entrada e saída;
• latência total e tempo até a primeira parte da resposta;
• stopReason;
• throttling e outros erros;
• intervenções do guardrail;
• quantidade de voltas e falhas de ferramentas.

Guia rápido:

• Custo subiu, mas o número de chamadas não: verifique o tamanho do histórico e dos documentos enviados.
• Resposta cortada: stopReason max_tokens.
• Muitos erros 429: cota, concorrência e retries.
• Resposta desatualizada com documentos: sincronização da Knowledge Base.
• Lentidão no agente: use traces para separar o tempo do modelo e o das ferramentas.

## Conferir uma sugestão antes de agir
Use quatro perguntas:

1. Qual evidência sustenta a hipótese? Procure a métrica, o log ou o trace.
2. Existe evidência contrária? Uso de memória em 40% não combina com falta de memória.
3. A mudança pode ser testada ou desfeita com facilidade?
4. Como saberemos que funcionou?

Aplique a correção pelo processo normal: código, revisão, testes e implantação gradual. Uma alteração manual em produção pode ser perdida na próxima implantação.

## Pegadinhas frequentes
• CloudWatch investigations sugere causas e não corrige recursos sozinho.
• Uma consulta gerada pode ter o filtro ou o período errado.
• Resumo de IA não substitui teste nem alarme.
• A etapa de análise não precisa da role de implantação.
• Compute Optimizer recomenda com base em métricas; Power Tuning mede executando a função.
• Aumento de tokens pode explicar custo sem aumento de chamadas.

## Resumo para revisão
• No pipeline, a IA informa; testes, políticas, alarmes e pessoas decidem.
• Kiro CLI headless: uso em automações, com acesso mínimo.
• Templates gerados: revise o change set.
• Investigations: reúne sinais e propõe hipóteses.
• Logs Insights: gera consultas a partir de linguagem natural.
• Compute Optimizer e Power Tuning: tamanho e memória.
• Confirme cada sugestão com evidências e meça o resultado.

## Questões

Q: Uma ferramenta de IA gerou um template do CloudFormation para mudar um banco Amazon RDS existente. Qual verificação é essencial antes de aplicar em produção?
- Confirmar se o template tem menos de 100 linhas.
+ Criar um change set e verificar se algum recurso será substituído.
- Aplicar direto e esperar o rollback automático recuperar os dados.
- Pedir à mesma ferramenta que diga se está segura da resposta.
E: O change set mostra as mudanças previstas, inclusive substituições que podem causar perda de dados. O rollback da stack não é um backup, e a confiança declarada pelo modelo não é evidência.

Q: Uma equipe quer que uma implantação da Lambda volte automaticamente se a nova versão aumentar os erros. Qual mecanismo deve tomar essa decisão?
- Um resumo de IA que classifique a versão como "boa" ou "ruim".
- Uma pessoa que leia os logs no dia seguinte.
- Uma consulta do Logs Insights executada manualmente.
+ Um alarme do CloudWatch ligado à implantação do CodeDeploy.
E: O alarme usa um limite definido e aciona o rollback durante a implantação. Um texto gerado pode variar, e as opções manuais são lentas.

Q: O pipeline tem uma etapa que usa um agente para analisar pull requests. A role da etapa pode implantar em produção. Um pull request traz um comentário com ordens para o agente. O que corrigir primeiro?
+ Retirar da etapa a permissão de implantar e tratar o conteúdo como não confiável.
- Aumentar o timeout da etapa, para uma análise mais longa.
- Manter a permissão e pedir ao agente, no prompt, que ignore ordens contidas nos comentários.
- Desativar os testes, para o agente ter mais tempo.
E: O texto do pull request pode ser uma prompt injection, e uma instrução no prompt pode ser contornada. Com acesso mínimo, a análise não consegue alterar a produção mesmo que o agente seja enganado.

Q: Uma investigação do CloudWatch não mostra quase nada sobre uma função que falha. A função não grava logs nem envia traces. Qual é a melhor ação?
- Repetir a investigação com um período maior, até ela encontrar a causa da falha.
- Criar uma segunda conta AWS para a função.
+ Adicionar logs estruturados, métricas e tracing e conferir as permissões.
- Trocar o modelo de IA usado pela função.
E: A análise depende dos sinais disponíveis. Sem telemetria, nenhuma ferramenta consegue relacionar os fatos. A role de execução também precisa permitir a gravação dos logs.

Q: O custo do Amazon Bedrock dobrou, mas o número de chamadas ficou igual. Qual métrica deve ser analisada primeiro?
- A quantidade de zonas de disponibilidade da VPC.
+ Os tokens de entrada e saída por chamada.
- O número de versões publicadas da função Lambda.
- O tamanho do pacote de implantação da aplicação.
E: A cobrança sob demanda costuma depender dos tokens. Um histórico que cresce ou documentos maiores aumentam a entrada sem aumentar as chamadas.

Q: Uma pessoa gerou em linguagem natural uma consulta do Logs Insights. O resultado mostra zero erros, mas os usuários relatam falhas. O que fazer?
- Concluir que os usuários estão enganados.
- Apagar o log group e aguardar novos eventos.
- Aumentar a memória de todas as funções.
+ Conferir o log group, o período, os campos e o filtro da consulta.
E: A consulta pode procurar um campo que não existe ou um período errado. Compare com alguns eventos brutos antes de concluir. Apagar os logs destrói evidências.

Q: Uma equipe quer medir como o tempo e o custo de uma função mudam com 512, 1.024 e 2.048 MB, executando a função em cada tamanho. O que usar?
+ AWS Lambda Power Tuning.
- AWS Compute Optimizer, que executa a função em cada tamanho.
- AWS Trusted Advisor, com testes de carga.
- Amazon Inspector, com varredura de código.
E: O Power Tuning executa a função com as configurações escolhidas e compara os resultados. O Compute Optimizer recomenda a partir das métricas históricas, sem fazer esse teste.

Q: Depois de uma implantação planejada, a detecção de anomalias em logs aponta uma mensagem nova. Como interpretar o aviso?
- Como prova de que a implantação causou uma falha.
- Como erro do CloudWatch, que deve ser desativado.
+ Como um sinal a verificar, porque a mudança pode ser esperada.
- Como motivo para apagar os logs anteriores.
E: A detecção mostra diferença em relação ao padrão, sem dizer se ela é ruim. Compare com erros, latência e mudanças da versão antes de decidir.

Q: Um agente responde em 14 segundos. A equipe quer trocar o modelo, mas não sabe onde o tempo é gasto. O que fazer antes?
- Contratar capacidade dedicada para o modelo atual, que é a parte mais lenta.
+ Analisar os traces e separar o tempo do modelo e o de cada ferramenta.
- Remover o guardrail, sem medir o efeito.
- Dobrar maxTokens, para a resposta terminar antes.
E: O gargalo pode estar em uma API chamada pela ferramenta. Medir evita uma troca que não resolve. Aumentar maxTokens pode deixar a resposta ainda mais longa.

Q: Uma investigação sugere reiniciar um serviço e aumentar uma cota. A equipe confirmou a causa nos traces. Como aplicar a mudança?
- Mudar direto no console, sem registrar a alteração.
- Pedir ao assistente acesso de administrador à produção.
- Aplicar todas as sugestões ao mesmo tempo em produção e verificar os traces no dia seguinte.
+ Usar o processo normal, com mudança controlada, verificação e plano de retorno.
E: Mudanças controladas permitem avaliar o efeito e desfazer. Várias alterações juntas escondem qual delas funcionou, e mudanças manuais podem ser perdidas na próxima implantação.

## Flashcards

F: Qual deve ser o papel da IA em um pipeline crítico?
V: Informar e apontar riscos. Testes, políticas, alarmes e pessoas controlam a publicação.

F: O que o CloudWatch investigations faz?
V: Reúne métricas, logs, traces e mudanças e propõe hipóteses de causa. Não altera recursos sozinho.

F: Como uma investigação do CloudWatch pode começar?
V: Pelo console, por um pedido em texto ou por uma ação de alarme.

F: Como obter uma consulta do Logs Insights sem conhecer a sintaxe?
V: Descreva o que procura em linguagem natural e confira a consulta gerada.

F: Compute Optimizer vs. Lambda Power Tuning
V: Compute Optimizer recomenda pelo uso histórico. Power Tuning executa a função com vários tamanhos de memória.

F: O que revisar em um template gerado por IA?
V: O change set, as substituições de recursos, as permissões do IAM e os custos.

F: O que verificar se o custo do Bedrock sobe sem aumento de chamadas?
V: Os tokens por chamada, o histórico enviado e o tamanho dos documentos.

F: Quais sinais acompanhar em uma aplicação com IA?
V: Tokens, latência, stopReason, erros, intervenções do guardrail e falhas de ferramentas.

F: Como proteger uma etapa de análise por IA no pipeline?
V: Acesso mínimo, segredo no Secrets Manager, limite de tempo e conteúdo tratado como não confiável.

F: Como confirmar uma hipótese gerada por IA?
V: Procure evidências a favor e contra, teste uma mudança e meça o resultado.
