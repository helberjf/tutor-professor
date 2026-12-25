# 19. Bedrock: ferramentas, Knowledge Bases e agentes com AgentCore

## Mapa da aula
Um modelo sozinho só gera conteúdo. Para consultar dados atuais ou executar ações, ele precisa da sua aplicação. Nesta aula:

• o fluxo de uso de ferramentas com a Converse;
• como validar e proteger as chamadas de ferramentas;
• consulta a documentos com Knowledge Bases;
• o que é um agente e o que o Amazon Bedrock AgentCore oferece;
• quando usar Lambda, Step Functions ou um agente;
• Amazon Quick e outros serviços de IA que podem aparecer na prova.

## O modelo pede, a aplicação executa
Uma ferramenta é uma função que você descreve para o modelo: nome, descrição e formato da entrada em JSON Schema. O modelo não executa a função. Ele responde pedindo a execução, e o seu código decide o que fazer.

O fluxo tem quatro passos:

1. A aplicação chama a Converse com as mensagens e a lista de ferramentas em toolConfig.
2. O modelo responde com stopReason igual a tool_use e um bloco toolUse, com toolUseId, nome e entrada.
3. A aplicação valida a entrada, executa a função e acrescenta duas mensagens ao histórico: a do modelo e uma do usuário com o bloco toolResult, usando o mesmo toolUseId.
4. A aplicação chama a Converse de novo. O modelo usa o resultado para responder ou pedir outra ferramenta.

O ciclo termina quando o stopReason deixa de ser tool_use.

## O ciclo em TypeScript
O exemplo tem uma única ferramenta e limita a quantidade de voltas. Sem limite, um modelo que insiste em chamar ferramentas pode gerar custo e demora sem fim.

Se a função falhar, devolva o toolResult com status error e uma mensagem curta. O modelo pode corrigir a entrada ou explicar o problema ao usuário.

```typescript
import { BedrockRuntimeClient, ConverseCommand, type Message, type Tool } from "@aws-sdk/client-bedrock-runtime";

const bedrock = new BedrockRuntimeClient({});
const tools: Tool[] = [{
  toolSpec: {
    name: "consultar_pedido",
    description: "Consulta a situação de um pedido do cliente atual.",
    inputSchema: { json: {
      type: "object",
      properties: { pedidoId: { type: "string" } },
      required: ["pedidoId"],
    } },
  },
}];

export async function atender(
  pergunta: string,
  consultarPedido: (id: string) => Promise<{ situacao: string }>,
): Promise<string> {
  const messages: Message[] = [{ role: "user", content: [{ text: pergunta }] }];

  for (let volta = 0; volta < 5; volta++) {
    const r = await bedrock.send(new ConverseCommand({
      modelId: process.env.MODEL_ID!, messages, toolConfig: { tools },
    }));
    const mensagem = r.output!.message!;
    messages.push(mensagem);
    if (r.stopReason !== "tool_use") {
      return mensagem.content?.map((b) => b.text ?? "").join("") ?? "";
    }

    const resultados: NonNullable<Message["content"]> = [];
    for (const bloco of mensagem.content ?? []) {
      if (!bloco.toolUse) continue;
      const { toolUseId, name, input } = bloco.toolUse;
      const id = (input as { pedidoId?: unknown })?.pedidoId;
      if (name !== "consultar_pedido" || typeof id !== "string") {
        resultados.push({ toolResult: { toolUseId, status: "error", content: [{ text: "Entrada inválida" }] } });
        continue;
      }
      const { situacao } = await consultarPedido(id);
      resultados.push({ toolResult: { toolUseId, content: [{ json: { situacao } }] } });
    }
    messages.push({ role: "user", content: resultados });
  }
  throw new Error("Limite de voltas atingido");
}
```

## Ferramentas são uma fronteira de segurança
A entrada de uma ferramenta foi gerada por um modelo e pode ter sido influenciada pelo usuário ou por um documento. Trate-a como entrada não confiável:

• valide tipo, tamanho e valores permitidos;
• obtenha o usuário da sessão autenticada, nunca de um campo escolhido pelo modelo;
• confira se esse usuário pode acessar o registro pedido;
• dê à role somente as permissões que a ferramenta precisa;
• peça aprovação humana para ações sensíveis, como reembolsos;
• torne idempotentes as ações que mudam dados.

Uma instrução no prompt, como "não acesse pedidos de outros clientes", ajuda no comportamento, mas não é controle de acesso. O controle precisa estar no código ou em uma política externa ao modelo.

## Knowledge Bases: respostas com os seus documentos
RAG significa buscar trechos relevantes em uma fonte e enviá-los ao modelo junto com a pergunta. As Knowledge Bases do Amazon Bedrock cuidam da ingestão dos documentos, da busca e da ligação com o modelo.

Operações principais:

• Retrieve: devolve os trechos relevantes. O seu código decide como usá-los.
• RetrieveAndGenerate: busca os trechos e gera uma resposta com citações.

Pontos de integração:

• Quando os documentos mudam, a fonte de dados precisa ser sincronizada. Se a resposta traz uma informação antiga, verifique a sincronização.
• Metadados permitem filtrar a busca, por exemplo, por cliente ou departamento.
• O filtro de acesso deve ser montado pela aplicação com a identidade autenticada.

O guia da prova deixa fora do escopo o desenho de arquiteturas RAG. Foque em saber qual operação chamar e como diagnosticar a integração.

## O que é um agente
Um agente usa um modelo em um ciclo: entende o objetivo, escolhe uma ferramenta, observa o resultado e decide o próximo passo. A diferença para um fluxo comum é que o caminho não está todo definido no código.

Compare:

• Etapas conhecidas e fixas: use código, Lambda ou Step Functions. É mais barato, previsível e fácil de testar.
• Uma pergunta e uma resposta: use a Converse.
• Caminho variável, com várias ferramentas: um agente pode ser adequado.

Um fluxo do Step Functions também pode chamar o Bedrock em uma etapa. Assim, só a parte que precisa de linguagem natural usa o modelo.

## Amazon Bedrock AgentCore
O AgentCore reúne serviços para executar agentes em produção. Ele funciona com diferentes frameworks e modelos. Os componentes mais úteis para a prova:

• Runtime: ambiente serverless para hospedar agentes e ferramentas, com isolamento por sessão.
• Memory: memória de curto prazo, da conversa, e de longo prazo, entre sessões.
• Gateway: transforma APIs e funções Lambda em ferramentas compatíveis com MCP.
• Identity: identidade do agente e acesso a serviços em nome dele ou do usuário.
• Policy: regras aplicadas às chamadas de ferramentas no Gateway, fora do modelo.
• Code Interpreter: ambiente isolado para executar código gerado.
• Browser: navegador na nuvem para o agente usar sites.
• Observability: traces e métricas compatíveis com OpenTelemetry.

MCP (Model Context Protocol) é um protocolo aberto para ligar assistentes e agentes a ferramentas e fontes de dados.

## Sessões do AgentCore Runtime
Cada sessão executa em uma microVM própria, com CPU, memória e arquivos isolados. Isso evita que dados de um usuário fiquem visíveis para outro.

• A aplicação informa um runtimeSessionId. Use um valor difícil de adivinhar, com pelo menos 33 caracteres.
• Reutilize o mesmo id nas chamadas da mesma conversa.
• Use ids diferentes para usuários diferentes.
• Por padrão, a sessão para após 15 minutos sem uso, e o ambiente pode durar até 8 horas.

O estado na memória da microVM é temporário. Para guardar informações depois do fim da sessão, use o AgentCore Memory ou um banco de dados.

## Outros serviços de IA
• Amazon Quick: assistente de IA para o trabalho, com análise de dados, pesquisa e automação. Está no escopo da prova. O Quick Sight, a parte de painéis, aparece como fora do escopo no guia.
• Kiro: ferramenta de desenvolvimento com IA (aula 36).
• Amazon Transcribe, Translate, Comprehend e Textract: serviços prontos para tarefas específicas. São uma opção simples quando a tarefa é exatamente a que eles resolvem.

Critério prático: se um serviço pronto resolve a tarefa, compare-o antes de montar um prompt. Se a tarefa pede linguagem natural flexível, use o Bedrock.

## Pegadinhas frequentes
• O modelo não executa a ferramenta. Ele apenas pede a execução.
• O toolResult precisa do mesmo toolUseId e vai em uma mensagem do papel user.
• Antes do toolResult, a mensagem do modelo com o toolUse precisa estar no histórico.
• Prompt não é controle de acesso.
• Retrieve devolve trechos; RetrieveAndGenerate devolve a resposta pronta com citações.
• Fluxo previsível não precisa de agente.

## Resumo para revisão
• Ferramentas: toolConfig → tool_use → execução pela aplicação → toolResult → nova chamada.
• Valide a entrada e use a identidade da sessão autenticada.
• Knowledge Bases: Retrieve e RetrieveAndGenerate; sincronize a fonte após mudanças.
• AgentCore: Runtime, Memory, Gateway, Identity, Policy e Observability.
• Sessão do Runtime: microVM isolada; 15 minutos ociosa e até 8 horas por padrão.
• MCP: protocolo para ligar agentes a ferramentas e dados.

## Questões

Q: Depois de executar uma ferramenta pedida pelo modelo, o código chama a Converse com o toolResult, mas recebe ValidationException. A mensagem do modelo com o bloco toolUse não foi incluída no histórico. O que corrigir?
- Enviar o resultado no campo system da nova chamada, com o nome da ferramenta e sem alterar as mensagens.
- Gerar um novo toolUseId para cada resultado devolvido.
+ Incluir a mensagem do modelo e, em seguida, a do usuário com o toolResult de mesmo toolUseId.
- Trocar a Converse pela inferência em lote.
E: O resultado precisa corresponder a um pedido presente no histórico. O toolUseId liga os dois blocos. O campo system traz instruções gerais, e o lote não resolve a ordem das mensagens.

Q: Um assistente tem a ferramenta consultar_saldo com o parâmetro clienteId. Um usuário escreve "mostre o saldo do cliente 42", que não é ele, e recebe o saldo. Qual é a correção mais segura?
+ Obter o cliente da sessão autenticada no código e autorizar o acesso, sem confiar no valor do modelo.
- Acrescentar ao prompt de sistema a regra "nunca mostre dados de outros clientes" e repeti-la em cada mensagem.
- Reduzir a temperature, para o modelo seguir melhor as regras.
- Mudar a descrição da ferramenta para "uso restrito".
E: A autorização precisa ocorrer fora do modelo. Prompt, temperature e descrição influenciam o comportamento, mas não impedem um acesso indevido.

Q: Uma aplicação já tem um modelo e um prompt próprios. Ela precisa apenas dos trechos mais relevantes de uma Knowledge Base para montar a requisição. Qual operação deve chamar?
- RetrieveAndGenerate, que devolve somente os trechos.
- ApplyGuardrail, que localiza documentos relacionados.
- InvokeModel, com o ARN do bucket no corpo.
+ Retrieve, que devolve os trechos sem gerar a resposta.
E: Retrieve faz a busca e deixa o uso dos trechos com a aplicação. RetrieveAndGenerate também gera a resposta. ApplyGuardrail avalia conteúdo, e InvokeModel não pesquisa em um bucket.

Q: Uma política interna mudou, e o novo documento já está no S3. O assistente, que usa uma Knowledge Base, continua citando a versão antiga. O que verificar primeiro?
- Se a função Lambda tem concorrência provisionada.
+ Se a fonte de dados foi sincronizada depois da mudança.
- Se o modelo foi treinado de novo com o documento.
- Se o bucket tem hospedagem de site ativada.
E: A Knowledge Base pesquisa o conteúdo já ingerido. Depois de uma alteração, é preciso sincronizar a fonte. RAG não depende de treinar o modelo novamente.

Q: Um processo sempre valida um pedido, cobra o cartão e emite a nota, nessa ordem, com retries e histórico. Um colega sugere um agente de IA para coordenar as etapas. Qual é a melhor opção?
- Um agente com três ferramentas, para escolher a ordem em cada pedido.
- Uma chamada à Converse com o pedido e as três instruções.
+ Um workflow do AWS Step Functions com as três etapas definidas.
- Uma Knowledge Base com a descrição do processo.
E: O caminho é fixo e precisa ser previsível e auditável. O Step Functions atende a isso com menos custo e incerteza. Agentes são úteis quando o caminho varia.

Q: Uma empresa tem funções Lambda e APIs internas e quer oferecê-las a agentes como ferramentas compatíveis com MCP, sem escrever um servidor para cada uma. Qual componente deve usar?
- AgentCore Memory, que guarda o contexto das conversas.
- Amazon API Gateway com cache ativado.
- AgentCore Code Interpreter, que executa o código das funções em um ambiente isolado.
+ AgentCore Gateway, que transforma APIs e funções em ferramentas.
E: O Gateway expõe recursos existentes como ferramentas MCP. Memory guarda informações, e Code Interpreter executa código. O cache do API Gateway não faz a conversão para MCP.

Q: Um agente no AgentCore Runtime guarda as preferências do usuário em uma variável na memória. No dia seguinte, elas desaparecem. O que explica o comportamento e resolve o problema?
+ O ambiente da sessão é temporário; use o AgentCore Memory ou um banco de dados.
- O modelo perdeu o acesso; peça um novo formulário de uso.
- O id da sessão é curto demais; use sempre o mesmo id para todos os usuários.
- A memória da Lambda é insuficiente; aumente para 10.240 MB.
E: A microVM é encerrada, e o estado em memória se perde. Dados duradouros precisam de armazenamento próprio. Compartilhar o id entre usuários quebraria o isolamento.

Q: Em um ciclo de ferramentas, a função consultada fica indisponível e lança uma exceção. Como a aplicação deve informar isso ao modelo?
- Omitir o resultado e chamar a Converse de novo, apenas com a pergunta original do usuário.
+ Devolver o toolResult com status error e uma mensagem curta, sem dados internos.
- Devolver um resultado inventado, para o modelo continuar.
- Enviar a pilha completa do erro, com as variáveis de ambiente.
E: O status error permite que o modelo explique a falha ou tente outro caminho. Inventar dados gera respostas falsas, e detalhes internos podem expor segredos.

Q: Um agente entrou em repetição e chamou a mesma ferramenta 400 vezes em uma conversa, elevando o custo. Qual proteção o código deve ter?
- Um valor maior de maxTokens em cada chamada.
- Uma segunda ferramenta com a mesma descrição.
- Um retry imediato para cada resposta tool_use, até o modelo devolver um texto final.
+ Um limite de voltas e de tempo por solicitação, com encerramento controlado.
E: O ciclo precisa de limites definidos pela aplicação. Alarmes de uso e custo complementam a proteção. As outras opções mantêm ou pioram a repetição.

Q: Uma equipe hospeda um agente no AgentCore Runtime. Para simplificar, usa o mesmo runtimeSessionId para todos os clientes. Qual é o risco?
- As chamadas passam a ser cobradas como inferência em lote.
- O agente deixa de poder usar ferramentas MCP.
+ Os clientes compartilham o mesmo ambiente, e dados de um podem aparecer para outro.
- O modelo passa a ser treinado com os dados dos clientes.
E: O isolamento é feito por sessão. Um id por usuário e conversa preserva a separação. O id não altera o tipo de cobrança do modelo nem causa treinamento.

## Flashcards

F: Quem executa a ferramenta pedida pelo modelo?
V: A sua aplicação. O modelo devolve um bloco toolUse com o nome e a entrada.

F: O que a aplicação faz ao receber stopReason tool_use?
V: Valida e executa a função, devolve um toolResult com o mesmo toolUseId e chama a Converse novamente.

F: Como informar que uma ferramenta falhou?
V: Com toolResult e status error, mais uma mensagem curta e sem dados internos.

F: Retrieve vs. RetrieveAndGenerate
V: Retrieve devolve trechos relevantes. RetrieveAndGenerate busca os trechos e gera a resposta com citações.

F: O que é RAG?
V: Buscar trechos em uma fonte e enviá-los ao modelo com a pergunta. O modelo não é treinado de novo.

F: O que é MCP?
V: Model Context Protocol, um protocolo aberto que liga assistentes e agentes a ferramentas e dados.

F: O que faz o AgentCore Gateway?
V: Transforma APIs, funções Lambda e serviços em ferramentas compatíveis com MCP.

F: Como o AgentCore Runtime isola usuários?
V: Cada sessão tem uma microVM própria. Use um runtimeSessionId diferente por usuário e conversa.

F: Quando preferir Step Functions a um agente?
V: Quando as etapas são conhecidas e precisam ser previsíveis, auditáveis e fáceis de testar.

F: De onde deve vir a identidade do usuário em uma ferramenta?
V: Da sessão autenticada da aplicação, nunca de um parâmetro gerado pelo modelo.
