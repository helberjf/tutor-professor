# 26. Segurança de IA: agentes, aprovação humana e proteção de logs

## Mapa da aula
Um agente pode ler dados e executar ações. Os registros dessas interações também podem guardar informações sensíveis. Nesta aula:

• por que um agente precisa de controles fora do modelo;
• autorização de ferramentas e menor privilégio;
• isolamento de sessões e identidade do usuário;
• aprovação humana para ações sensíveis;
• o que o model invocation logging registra;
• mascaramento, criptografia, retenção e acesso aos logs;
• auditoria com CloudTrail e métricas sem conteúdo.

## Onde colocar os controles
Pense em quatro camadas:

1. Entrada: autentique o usuário, limite o tamanho e avalie o conteúdo com Guardrails.
2. Modelo: dê instruções claras e somente as ferramentas necessárias.
3. Ferramenta: valide a entrada, autorize a ação e use uma role restrita.
4. Saída e registros: filtre a resposta e proteja os logs.

O modelo é probabilístico, ou seja, pode responder de formas diferentes ao mesmo pedido. Regras que não podem falhar, como um limite de reembolso, devem estar em código ou em políticas determinísticas, que dão sempre o mesmo resultado.

## Autorização das ferramentas
Princípios para as ferramentas de um agente:

• uma ferramenta por ação, com entrada específica; evite "executar qualquer SQL";
• leitura separada de escrita;
• uma role por função, com permissão só para os recursos usados;
• verificação do usuário final em cada chamada;
• limites de valor, quantidade e frequência.

Se todas as ferramentas usam uma role com AdministratorAccess, uma única instrução maliciosa pode comprometer a conta. Com roles restritas, o dano fica limitado.

No Amazon Bedrock AgentCore, o recurso Policy avalia as chamadas feitas pelo Gateway antes da execução. A regra pode considerar quem chama, a ferramenta e os parâmetros, como "reembolso de até R$ 500".

## Identidade do usuário e do agente
Há duas perguntas diferentes:

• Quem pode chamar o agente? É a autenticação de entrada, feita com IAM ou com um token de um provedor, como o Amazon Cognito.
• Com qual identidade o agente chama outros serviços? É a autenticação de saída, feita com uma role ou com um token obtido para o usuário.

O AgentCore Identity ajuda nas duas partes e evita guardar tokens no código ou no prompt.

Quando o agente age em nome de uma pessoa, ele não deve ter mais acesso do que ela. Se o usuário não pode ver um documento no sistema original, o agente também não deve mostrá-lo.

Nunca coloque segredos em prompts, descrições de ferramentas ou no histórico. O modelo poderia repeti-los na resposta.

## Isolamento de sessões
O vazamento entre usuários costuma vir de estado compartilhado:

• um id de sessão fixo para todos;
• histórico buscado sem filtrar pelo usuário;
• uma variável global da Lambda com dados da requisição anterior;
• um cache cuja chave não inclui o usuário.

No AgentCore Runtime, cada sessão tem uma microVM isolada. O isolamento só ajuda se a aplicação criar um id diferente por usuário e conversa e verificar a quem ele pertence.

Na Lambda, o ambiente é reutilizado. Guarde clientes do SDK fora do handler, mas mantenha os dados do usuário dentro dele.

## Aprovação humana
Ações difíceis de desfazer pedem confirmação de uma pessoa: pagar, apagar, enviar mensagem externa ou mudar permissões.

Um desenho seguro:

1. O agente prepara a ação e grava um pedido com os parâmetros exatos.
2. O fluxo para até a decisão. No Step Functions, use .waitForTaskToken (aula 15).
3. A pessoa autorizada vê os dados reais e aprova ou recusa.
4. O sistema executa exatamente os parâmetros aprovados, uma única vez.
5. A decisão, a identidade e o horário ficam registrados.

A aprovação não pode ser uma resposta gerada pelo próprio modelo. Se os parâmetros mudarem depois da aprovação, peça outra.

```json
{
  "StartAt": "PedirAprovacao",
  "States": {
    "PedirAprovacao": {
      "Type": "Task",
      "Resource": "arn:aws:states:::sqs:sendMessage.waitForTaskToken",
      "TimeoutSeconds": 86400,
      "Parameters": {
        "QueueUrl": "https://sqs.us-east-1.amazonaws.com/111122223333/aprovacoes",
        "MessageBody": { "token.$": "$$.Task.Token", "reembolso.$": "$.reembolso" }
      },
      "ResultPath": "$.aprovacao",
      "Next": "ExecutarReembolso"
    },
    "ExecutarReembolso": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Parameters": { "FunctionName": "executar-reembolso", "Payload.$": "$.reembolso" },
      "End": true
    }
  }
}
```

## Model invocation logging
O registro de invocações do Amazon Bedrock guarda a requisição, a resposta e os metadados das chamadas aos modelos. Pontos importantes:

• vem desligado por padrão;
• os destinos são CloudWatch Logs, Amazon S3 ou ambos, na mesma conta e Região;
• corpos de até 100 KB podem ir no próprio registro; dados maiores ou binários vão para o S3;
• a configuração vale para a conta na Região, e não para uma única aplicação.

Atenção: um guardrail que mascara a resposta não limpa o registro da invocação. O conteúdo bloqueado ou original pode aparecer em texto claro nos logs. Proteja o destino antes de ativar o recurso.

## Mascarar dados no CloudWatch Logs
Uma política de proteção de dados do CloudWatch Logs detecta tipos de informação sensível e os mascara nos pontos de leitura, como Logs Insights, metric filters e subscription filters.

• A política pode valer para um log group ou para toda a conta.
• O mascaramento vale para eventos recebidos depois da criação da política. Os antigos continuam como estavam.
• Quem tem a permissão logs:Unmask pode ver o valor original. Conceda-a a poucas pessoas.
• Dados locais sem um tipo pronto podem usar identificadores personalizados.

O melhor controle continua sendo não registrar o dado. No código, registre o id da requisição, o modelo, os tokens, a latência e o motivo de parada, sem o texto completo.

## Criptografia, retenção e acesso
Para registros que precisam guardar prompts e respostas:

• use uma chave do KMS administrada pelo cliente, com acesso restrito;
• separe os papéis: a equipe de conformidade lê o conteúdo, e os desenvolvedores veem métricas;
• defina a retenção no log group ou uma regra de S3 Lifecycle;
• bloqueie o acesso público e registre as leituras do bucket com eventos de dados do CloudTrail;
• use S3 Object Lock quando a norma exigir que o registro não seja alterado.

Log groups não expiram por padrão. Sem uma retenção definida, dados pessoais ficam guardados por tempo indeterminado.

## Auditoria e detecção de abuso
• CloudTrail: mostra qual identidade chamou qual operação, quando e de onde. Não é o lugar para ler os prompts.
• Métricas do Bedrock no CloudWatch: invocações, latência, erros e tokens, sem expor conteúdo.
• Métricas do guardrail: aumento de intervenções pode indicar abuso ou uma regra rígida demais.
• Alarmes: avise quando tokens, custos ou bloqueios saírem do normal.

Para limitar o abuso de uma API pública de IA, combine autenticação, throttling por cliente, limite de tamanho da entrada e orçamento.

## Pegadinhas frequentes
• Guardrail mascara a resposta, mas não o registro da invocação.
• Model invocation logging não vem ligado.
• A política de mascaramento não altera eventos antigos.
• CloudTrail registra a chamada, e não substitui o registro de prompts.
• Pedir ao modelo que confirme uma ação não é aprovação humana.
• Limite de negócio no prompt pode ser contornado.

## Resumo para revisão
• Controles essenciais ficam fora do modelo.
• Ferramentas: entrada específica, validação, autorização e role restrita.
• Policy no AgentCore Gateway: limite determinístico antes da execução.
• Sessões: id por usuário e conversa; sem estado global.
• Aprovação: parâmetros exatos, pessoa autorizada e registro da decisão.
• Logs: desligados por padrão; proteja com mascaramento, KMS, retenção e IAM.
• logs:Unmask permite ver o dado original.

## Questões

Q: Um agente usa uma única ferramenta, executar_sql, com um usuário administrador do banco. Qual mudança mais reduz o risco?
- Pedir ao modelo que nunca gere comandos DELETE.
- Aumentar a memória da função que executa o SQL.
+ Trocar por ferramentas específicas, com parâmetros validados e acesso mínimo ao banco.
- Registrar todos os comandos em um log group sem expiração e revisá-los uma vez por semana.
E: Ferramentas específicas limitam o que pode ser feito, mesmo que o modelo seja enganado. Instruções no prompt não são garantia, e o log apenas mostra o dano depois.

Q: Uma política de proteção de dados foi criada em um log group para mascarar e-mails. Os eventos da semana anterior ainda mostram os endereços. Por quê?
+ O mascaramento vale somente para eventos recebidos depois da criação da política.
- A política só funciona em logs guardados no Amazon S3.
- A política só passa a valer depois de reiniciar todas as funções que gravam no log group.
- O CloudWatch Logs não reconhece endereços de e-mail.
E: Eventos antigos não são mascarados. Avalie restringir o acesso, reduzir a retenção ou apagar esses registros conforme as regras da empresa.

Q: Um desenvolvedor precisa descobrir qual role chamou um modelo do Amazon Bedrock às 3h, sem ver o conteúdo do prompt. Onde procurar?
- Nas traces do guardrail, que mostram o endereço IP.
- No histórico de mensagens da aplicação.
- No AWS Artifact, na lista de relatórios.
+ No AWS CloudTrail, nos eventos do serviço.
E: O CloudTrail registra identidade, operação, horário e origem. O Artifact traz documentos de conformidade, e o histórico da aplicação expõe conteúdo sem mostrar a chamada de API.

Q: Um agente pode apagar ambientes de teste. A empresa exige que uma pessoa aprove cada exclusão e que o processo aguarde até 24 horas. Qual solução atende?
- Pedir ao modelo que responda "aprovado" antes de executar.
+ Um workflow Standard do Step Functions com .waitForTaskToken e uma aprovação registrada.
- Uma função Lambda com timeout de 24 horas, que consulta uma tabela até encontrar a resposta.
- Uma regra de Guardrails que mascare o nome do ambiente.
E: O callback pausa o fluxo até a decisão da pessoa. O modelo não pode aprovar a própria ação, uma função comum não espera 24 horas, e mascarar texto não autoriza operações.

Q: O histórico de conversas fica no DynamoDB, com o id da conversa como chave. A API devolve qualquer conversa cujo id seja informado. Qual correção é necessária?
- Usar ids mais curtos, para facilitar o suporte.
- Ativar o DAX, para reduzir a latência da leitura.
- Mover o histórico para o prompt de sistema.
+ Verificar se a conversa pertence ao usuário autenticado antes de devolvê-la.
E: Conhecer um id não prova autorização. Incluir o usuário na chave e validá-lo a partir do token evita acesso a conversas alheias. O DAX apenas acelera leituras.

Q: Uma equipe quer acompanhar custo e uso de um assistente sem guardar o texto dos usuários. O que a aplicação deve registrar?
- O prompt e a resposta completos, em nível DEBUG.
- O prompt completo de cada chamada, com o nome do usuário trocado por iniciais.
+ Modelo, tokens, latência, motivo de parada e id da requisição.
- Somente a mensagem de erro, sem nenhum identificador.
E: Esses campos permitem medir e diagnosticar sem expor o conteúdo. Trocar só o nome deixa outros dados pessoais no texto, e um erro sem identificador dificulta a investigação.

Q: O model invocation logging de uma conta envia prompts para o CloudWatch Logs. Qual conjunto de controles protege melhor esses registros?
+ Mascaramento, chave do KMS, retenção definida e leitura restrita por IAM.
- Log group sem expiração, com leitura liberada para todos os desenvolvedores.
- Um guardrail com ANONYMIZE nas respostas, sem outras mudanças.
- Compressão dos registros e exportação para um bucket público.
E: Os controles se somam: menos exposição, criptografia, tempo limitado e acesso mínimo. O guardrail não limpa o registro da invocação.

Q: Um agente acessa documentos com uma role que lê todos os arquivos da empresa. Um estagiário pergunta sobre salários e recebe a resposta. Qual é a causa principal?
- O modelo tem uma temperature muito alta.
- O bucket não usa criptografia com KMS.
- A sessão do agente ficou ociosa por mais de 15 minutos.
+ O agente usa seu próprio acesso amplo, sem aplicar as permissões do usuário.
E: Ao agir por alguém, o agente deve respeitar o acesso dessa pessoa. A criptografia não resolve, porque a role do agente pode decifrar os arquivos, e temperature não controla autorização.

Q: Uma API pública de resumo por IA teve um aumento de custo causado por um único cliente, que envia textos enormes sem parar. Quais medidas atacam o problema?
- Aumentar a cota de tokens e desligar os alarmes.
+ Throttling por cliente, limite de tamanho da entrada e alarme de uso de tokens.
- Trocar o log group por outro com retenção menor.
- Desativar a autenticação, para reduzir a latência das chamadas.
E: Limitar frequência e tamanho reduz o consumo, e o alarme avisa sobre desvios. As outras opções ampliam a exposição ou tratam de assuntos diferentes.

Q: Um agente chama ferramentas pelo AgentCore Gateway. A empresa quer que somente gerentes usem a ferramenta aprovar_desconto, e que a regra não dependa do prompt. O que usar?
- Uma descrição da ferramenta com a frase "apenas gerentes".
- Uma instrução no prompt de sistema que liste os gerentes e proíba os demais de usar a ferramenta.
+ Uma política no Gateway que avalie a identidade e a ferramenta antes da execução.
- Um tema negado chamado "descontos" para todos os usuários.
E: A política é avaliada fora do modelo e decide de forma determinística. A descrição e a instrução no prompt podem ser ignoradas, e o tema negado bloquearia também os gerentes.

## Flashcards

F: O model invocation logging do Bedrock vem ligado?
V: Não. É preciso ativá-lo e escolher CloudWatch Logs, S3 ou ambos.

F: Um guardrail que mascara respostas também limpa os logs de invocação?
V: Não. Proteja os logs com mascaramento, criptografia, retenção e acesso restrito.

F: Para que serve a permissão logs:Unmask?
V: Ver os valores originais mascarados por uma política de proteção de dados do CloudWatch Logs.

F: A política de mascaramento altera eventos antigos?
V: Não. Ela vale para os eventos recebidos depois de sua criação.

F: Onde aplicar um limite que o agente não pode contornar?
V: Fora do modelo: no código da ferramenta ou em uma política no AgentCore Gateway.

F: Como implementar aprovação humana no Step Functions?
V: Com .waitForTaskToken. O fluxo continua quando a decisão é enviada com o token.

F: O que registrar sobre uma chamada de IA sem expor o conteúdo?
V: Id da requisição, modelo, tokens, latência, motivo de parada e erros.

F: Quais são causas comuns de vazamento entre usuários?
V: Id de sessão compartilhado, histórico sem filtro, variável global e cache sem o usuário na chave.

F: CloudTrail ou invocation logging?
V: CloudTrail: quem chamou e quando. Invocation logging: conteúdo e metadados da chamada ao modelo.

F: Que acesso um agente deve ter ao agir por uma pessoa?
V: No máximo o mesmo acesso dessa pessoa, com permissões verificadas em cada ação.
