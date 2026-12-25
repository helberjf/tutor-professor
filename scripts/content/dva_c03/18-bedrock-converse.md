# 18. Amazon Bedrock: chamar modelos de IA com a API Converse

## Mapa da aula
A DVA-C03 cobra a integração de serviços de IA gerenciados em aplicações. Nesta aula:

• o que é o Amazon Bedrock e o que fica com você;
• a operação Converse: mensagens, instruções de sistema e parâmetros;
• como ler a resposta, o motivo de parada e o uso de tokens;
• streaming com ConverseStream;
• inferência em lote, perfis de inferência entre Regiões e cache de prompt;
• erros, retries e timeouts.

A aula 19 trata de ferramentas, documentos e agentes. As aulas 25 e 26 tratam da segurança.

## O que é o Amazon Bedrock
O Amazon Bedrock oferece modelos de base de vários fornecedores por meio de APIs da AWS. Você não administra servidores nem GPUs: envia uma requisição e recebe a resposta.

Alguns termos:

• Modelo de base: modelo já treinado, capaz de gerar ou analisar texto, imagem e outros formatos.
• Prompt: o texto e as instruções enviados ao modelo.
• Token: pedaço de texto usado para medir a entrada e a saída. A cobrança sob demanda costuma ser por token.
• Inferência: a execução do modelo para gerar uma resposta.

A sua aplicação continua responsável por montar a requisição, validar a resposta, tratar erros e controlar o acesso. Um modelo pode errar com um texto convincente, então valide a saída antes de usá-la em uma decisão.

## Clientes do SDK
O Bedrock separa administração e uso em endpoints diferentes, e isso aparece no SDK:

• @aws-sdk/client-bedrock: administração, como listar modelos e criar guardrails.
• @aws-sdk/client-bedrock-runtime: chamar modelos, com Converse, ConverseStream e InvokeModel.
• @aws-sdk/client-bedrock-agent: administrar Knowledge Bases e outros recursos.
• @aws-sdk/client-bedrock-agent-runtime: consultar Knowledge Bases.

Na prova, "chamar o modelo" aponta para bedrock-runtime. Esse nome também aparece no VPC endpoint usado pelas aplicações.

## Converse: a mesma requisição para vários modelos
A operação Converse usa um formato único para os modelos que aceitam mensagens. Para trocar de modelo, na maioria dos casos basta mudar o modelId.

Partes principais da requisição:

• modelId: o modelo ou o perfil de inferência.
• system: instruções gerais, como o papel e o formato da resposta.
• messages: a conversa, com papéis user e assistant.
• inferenceConfig: maxTokens, temperature, topP e stopSequences.
• toolConfig: ferramentas que o modelo pode pedir (aula 19).
• guardrailConfig: o guardrail aplicado (aula 25).

O InvokeModel também chama modelos, mas o corpo da requisição segue o formato próprio de cada um. Use-o quando precisar de algo que a Converse não oferece.

```typescript
import { BedrockRuntimeClient, ConverseCommand } from "@aws-sdk/client-bedrock-runtime";

const bedrock = new BedrockRuntimeClient({});

export async function resumir(texto: string): Promise<string> {
  const resposta = await bedrock.send(new ConverseCommand({
    modelId: process.env.MODEL_ID!,
    system: [{ text: "Resuma o texto em até três frases, em português." }],
    messages: [{ role: "user", content: [{ text: texto }] }],
    inferenceConfig: { maxTokens: 300, temperature: 0.2 },
  }));

  if (resposta.stopReason === "max_tokens") {
    throw new Error("Resposta cortada: aumente maxTokens");
  }
  console.log(JSON.stringify({ uso: resposta.usage }));
  return resposta.output?.message?.content?.map((b) => b.text ?? "").join("") ?? "";
}
```

## A conversa não fica guardada
A Converse não guarda o histórico entre chamadas. Para o modelo lembrar o que foi dito, a aplicação envia as mensagens anteriores de novo, na ordem.

Consequências práticas:

• guarde o histórico em um banco, como o DynamoDB, com o id da sessão na chave e TTL para expirar;
• conversas longas consomem mais tokens de entrada, custam mais e podem passar do limite de contexto do modelo;
• resuma ou descarte mensagens antigas quando a conversa crescer;
• nunca misture o histórico de usuários diferentes.

## Ler a resposta
Campos que o código deve verificar:

• output.message: a mensagem gerada, com uma lista de blocos de conteúdo.
• stopReason: por que a geração terminou.
• usage: inputTokens, outputTokens e totalTokens.
• metrics.latencyMs: o tempo da chamada.

Valores comuns de stopReason:

• end_turn: o modelo terminou normalmente.
• max_tokens: a resposta foi cortada pelo limite configurado.
• stop_sequence: o modelo gerou uma sequência de parada.
• tool_use: o modelo pede que a aplicação execute uma ferramenta.
• guardrail_intervened: um guardrail bloqueou ou alterou o conteúdo.
• content_filtered: o conteúdo foi filtrado.

Uma chamada com HTTP 200 pode ter resposta incompleta. Confira sempre o stopReason.

## Streaming com ConverseStream
Em um chat, esperar a resposta inteira deixa a tela parada. A ConverseStream envia o texto em partes, assim que elas são geradas. O tempo total é parecido, mas a pessoa vê o começo da resposta muito antes.

O texto chega em eventos contentBlockDelta. O evento messageStop traz o stopReason, e o metadata traz o uso de tokens.

Permissões do IAM:

• Converse e InvokeModel usam bedrock:InvokeModel.
• ConverseStream e InvokeModelWithResponseStream usam bedrock:InvokeModelWithResponseStream.

Se a Converse funciona e a ConverseStream recebe AccessDenied, a segunda permissão provavelmente está faltando.

```typescript
import { BedrockRuntimeClient, ConverseStreamCommand } from "@aws-sdk/client-bedrock-runtime";

const bedrock = new BedrockRuntimeClient({});

export async function responder(pergunta: string, enviar: (parte: string) => void) {
  const { stream } = await bedrock.send(new ConverseStreamCommand({
    modelId: process.env.MODEL_ID!,
    messages: [{ role: "user", content: [{ text: pergunta }] }],
  }));

  for await (const evento of stream ?? []) {
    const texto = evento.contentBlockDelta?.delta?.text;
    if (texto) enviar(texto);
    if (evento.messageStop) console.log("parada:", evento.messageStop.stopReason);
  }
}
```

## Escolher a forma de inferência
• Sob demanda: chamada imediata, paga por uso. É o ponto de partida.
• Em lote (batch): você coloca um arquivo no S3, cria um job e recebe os resultados no S3. Atende grandes volumes sem pressa, com custo menor do que o sob demanda nos modelos compatíveis.
• Capacidade contratada: atende cargas constantes que precisam de vazão garantida.

Perfis de inferência entre Regiões distribuem as chamadas por várias Regiões e ajudam a absorver picos. O perfil geográfico mantém o tráfego em uma geografia. O perfil global pode usar Regiões do mundo todo. Se há exigência sobre o local de processamento, escolha o perfil com cuidado.

Cache de prompt: quando muitas chamadas repetem um trecho longo no início, como um manual, o cache reduz custo e latência dessa parte. O trecho precisa ser igual e atingir o tamanho mínimo do modelo.

## Erros, retries e timeouts
• ThrottlingException (429): a cota da conta foi atingida. Use backoff exponencial com jitter, reduza a concorrência ou peça aumento de cota.
• ServiceUnavailableException (503): falta temporária de capacidade. Repita com espera e considere um perfil entre Regiões.
• ModelTimeoutException (408): o processamento passou do tempo do modelo. Reduza a entrada ou a saída.
• AccessDeniedException (403): falta permissão ou o acesso ao modelo não foi concluído (aula 25).
• ValidationException (400): a requisição está errada. Repetir não resolve.

Modelos podem levar muitos segundos. Ajuste o timeout do cliente HTTP do SDK e o da Lambda. Se a API estiver no API Gateway, lembre-se do limite de integração (aula 08): use streaming ou processamento assíncrono para respostas longas.

Uma fila SQS entre a requisição e o modelo ajuda a respeitar a cota: a concorrência máxima do consumidor limita as chamadas.

## Pegadinhas frequentes
• O histórico não fica no serviço: a aplicação precisa reenviá-lo.
• HTTP 200 com stopReason max_tokens significa resposta cortada.
• ConverseStream tem permissão própria no IAM.
• temperature menor deixa a resposta mais previsível, mas não garante que esteja correta.
• Aumentar maxTokens não aumenta a cota nem resolve throttling.
• O cliente de administração (client-bedrock) não chama modelos.

## Resumo para revisão
• Bedrock: modelos de base por API, sem servidores.
• Converse: formato único; campos modelId, system, messages e inferenceConfig.
• stopReason: end_turn, max_tokens, tool_use, guardrail_intervened.
• ConverseStream: partes do texto conforme são geradas; InvokeModelWithResponseStream no IAM.
• Lote: grande volume sem pressa, com entrada e saída no S3.
• Perfil entre Regiões: absorve picos; confira a exigência de localização.
• 429: backoff e cota. 400: corrija a requisição.

## Questões

Q: Um chat usa a Converse do Amazon Bedrock. Na segunda pergunta, o modelo não se lembra do que o usuário disse na primeira. Qual é a correção?
- Aumentar o maxTokens da segunda chamada, para o modelo recuperar a conversa anterior.
+ Enviar as mensagens anteriores, na ordem, no campo messages de cada chamada.
- Repetir a chamada com o mesmo requestId da primeira pergunta.
- Reduzir a temperature para zero, para o modelo manter a memória.
E: A Converse não guarda estado entre chamadas. A aplicação armazena o histórico e o reenvia. maxTokens limita o tamanho da saída, e temperature muda a variação das respostas.

Q: Uma função que usa Converse passou a devolver resumos que terminam no meio da frase. Não há exceções, e o stopReason é max_tokens. O que deve ser feito?
- Adicionar backoff exponencial, porque a chamada sofreu throttling.
- Aumentar o timeout da função Lambda, que interrompeu o modelo antes do fim da resposta.
- Conceder a permissão bedrock:InvokeModelWithResponseStream à role.
+ Aumentar maxTokens ou pedir um resumo menor, e tratar esse stopReason no código.
E: max_tokens indica que a geração parou no limite configurado. Throttling geraria erro 429, um timeout da função interromperia a execução, e a permissão de streaming não tem relação com o tamanho da resposta.

Q: Uma role permite bedrock:InvokeModel, e as chamadas à Converse funcionam. Ao mudar para ConverseStream, a aplicação recebe AccessDeniedException. Qual é a causa mais provável?
+ Falta a ação bedrock:InvokeModelWithResponseStream na policy da role.
- O streaming exige que a função esteja fora de uma VPC.
- A ConverseStream só aceita chamadas de usuários do IAM, e não de roles de execução.
- O modelo precisa ser copiado para um bucket da conta.
E: As operações com streaming usam uma ação própria do IAM. Roles de execução podem chamar a operação, uma VPC pode ser usada com o caminho de rede correto, e modelos do Bedrock não precisam ser copiados para o S3.

Q: Uma empresa quer comparar três modelos do Amazon Bedrock no mesmo recurso de atendimento, mudando o mínimo de código. Qual abordagem é a mais adequada?
- InvokeModel, com um corpo de requisição igual para todos os modelos.
- Um cluster próprio, com uma cópia de cada modelo em instâncias EC2.
+ Converse, com o modelId em uma configuração externa ao código.
- Uma função Lambda diferente para cada modelo, com clientes HTTP próprios.
E: A Converse padroniza mensagens e parâmetros para os modelos compatíveis. No InvokeModel, o corpo segue o formato de cada modelo. Servidores e clientes próprios acrescentam trabalho sem necessidade.

Q: Uma aplicação recebe ThrottlingException do Amazon Bedrock nos picos. As requisições podem esperar alguns minutos. Qual desenho lida melhor com o problema?
- Repetir a chamada imediatamente, em um laço, até funcionar.
+ Colocar os pedidos em uma fila SQS e limitar a concorrência do consumidor, com backoff.
- Aumentar o maxTokens de cada chamada, para enviar menos requisições e aproveitar melhor a cota.
- Tratar o erro como ValidationException e descartar a requisição.
E: A fila absorve o pico, e a concorrência limitada respeita a cota. Repetir sem espera aumenta o throttling. Aumentar maxTokens pode consumir mais tokens, e o erro 429 é transitório.

Q: Uma tela de chat fica vazia por 12 segundos até a resposta completa aparecer. A equipe quer que o usuário veja o texto logo que ele começar a ser gerado. O que usar?
- Inferência em lote, com os resultados gravados em um bucket.
- Converse com temperature igual a zero.
- Um cache de respostas no API Gateway com TTL de uma hora.
+ ConverseStream, com as partes repassadas ao navegador conforme chegam.
E: O streaming reduz o tempo até o primeiro texto visível. O lote é assíncrono e demorado, temperature não muda a forma de entrega, e um cache só ajudaria em perguntas idênticas.

Q: Uma equipe precisa gerar descrições para 2 milhões de produtos. O resultado pode levar um dia, e o custo é o critério principal. Qual opção é a mais adequada?
+ Inferência em lote, com os arquivos de entrada e saída no Amazon S3.
- ConverseStream em paralelo, com a maior concorrência possível.
- Uma chamada da Converse com todos os produtos em um único prompt.
- Um perfil global de inferência com chamadas síncronas uma a uma.
E: O lote foi feito para grandes volumes sem necessidade de resposta imediata e tem preço menor nos modelos compatíveis. Um único prompt passaria do limite de contexto, e chamadas síncronas exigiriam controlar cotas e falhas.

Q: Uma aplicação envia o mesmo manual de 30 páginas no início de todas as chamadas e muda somente a pergunta. Os custos e a latência estão altos. Qual recurso do Amazon Bedrock ajuda diretamente?
- Aumento da concorrência reservada da Lambda.
- Um guardrail com filtro de conteúdo.
+ Cache de prompt para o trecho repetido.
- Model invocation logging com destino no S3.
E: O cache de prompt reaproveita o processamento do trecho inicial idêntico. Concorrência não reduz tokens, guardrails filtram conteúdo, e os logs apenas registram as chamadas.

Q: Uma chamada à Converse falha com ValidationException porque um parâmetro não é aceito pelo modelo. Como o código deve tratar esse erro?
- Repetir com backoff exponencial até a chamada ser aceita.
+ Corrigir a requisição; repetir a mesma chamada não resolve.
- Trocar as credenciais, porque a sessão expirou.
- Pedir aumento da cota de requisições por minuto.
E: O erro 400 indica uma requisição inválida. Retries servem para erros transitórios, como 429 e 503. Credenciais expiradas e falta de cota geram outros erros.

Q: Uma empresa deve processar os dados apenas dentro de uma geografia, mas quer distribuir as chamadas ao Amazon Bedrock para suportar picos. O que deve usar?
- Um perfil global de inferência, que escolhe a Região comercial com mais capacidade.
- Uma única Região, sem perfil, com retries ilimitados.
- Uma VPC com peering para todas as Regiões do mundo.
+ Um perfil de inferência geográfico, com as Regiões da geografia exigida.
E: O perfil geográfico mantém o processamento na geografia escolhida e distribui a carga. O perfil global pode enviar a requisição para fora dela. Peering não faz roteamento de inferência.

## Flashcards

F: O que a API Converse do Amazon Bedrock oferece?
V: Um formato único de mensagens para vários modelos. Para trocar de modelo, em geral basta mudar o modelId.

F: Converse vs. InvokeModel
V: Converse: requisição padronizada, com mensagens e ferramentas. InvokeModel: corpo no formato próprio de cada modelo.

F: A Converse guarda o histórico da conversa?
V: Não. A aplicação armazena o histórico e o reenvia em messages a cada chamada.

F: O que significa stopReason igual a max_tokens?
V: A resposta foi cortada pelo limite de saída. Aumente maxTokens ou peça uma resposta menor.

F: Qual permissão a ConverseStream exige?
V: bedrock:InvokeModelWithResponseStream. A Converse usa bedrock:InvokeModel.

F: Quando usar inferência em lote no Bedrock?
V: Grandes volumes, sem pressa e com foco em custo. A entrada e a saída ficam no Amazon S3.

F: Para que servem os perfis de inferência entre Regiões?
V: Distribuem chamadas e absorvem picos. O geográfico mantém os dados em uma geografia; o global pode usar Regiões do mundo todo.

F: Como tratar ThrottlingException no Bedrock?
V: Backoff exponencial com jitter, menos concorrência, fila SQS e, se necessário, aumento de cota.

F: O que o cache de prompt reaproveita?
V: Um trecho longo e idêntico no início das requisições. Reduz custo e latência dessa parte.

F: Qual cliente do SDK v3 chama modelos do Bedrock?
V: BedrockRuntimeClient, do pacote @aws-sdk/client-bedrock-runtime. O client-bedrock serve para administração.
