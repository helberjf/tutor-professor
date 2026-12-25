# 36. Kiro e IA no desenvolvimento: specs, revisão de código e testes

## Mapa da aula
A DVA-C03 cobra o uso de ferramentas de IA para escrever, revisar e testar código. Nesta aula:

• o que a IA faz bem e o que continua com você;
• Kiro: conversa, specs, steering, hooks e MCP;
• modos de permissão e segurança;
• revisão automática e varredura de segurança;
• geração de testes úteis;
• cobertura e testes de regressão.

A aula 40 trata de IA no pipeline, no diagnóstico e na otimização.

## O papel da IA no desenvolvimento
Usos comuns:

• completar código e gerar um esboço;
• explicar um trecho desconhecido;
• sugerir refatorações;
• gerar testes e documentação;
• revisar mudanças e procurar vulnerabilidades.

O resultado precisa das mesmas verificações de um código escrito por uma pessoa: leitura, testes, análise de segurança e aprovação. O modelo pode inventar uma opção do SDK, ignorar uma regra de negócio ou usar uma biblioteca inadequada.

Na prova, desconfie de alternativas que publicam código gerado sem revisão, ou que enviam segredos e dados de clientes para uma ferramenta.

## Kiro
O Kiro é a ferramenta de desenvolvimento com IA da AWS. Ele pode ser usado em uma IDE e no terminal, com a Kiro CLI. O agente lê o projeto, propõe um plano, edita arquivos e executa comandos, de acordo com as permissões.

A CLI também tem um modo sem interface (headless), que permite o uso em scripts e pipelines.

Contexto é o que mais melhora o resultado: arquivos relevantes, regras do projeto, exemplos e critérios de aceite. Um pedido vago tende a gerar uma solução genérica.

## Specs: do requisito ao código
Uma spec organiza uma funcionalidade maior antes da escrita do código. Ela produz três arquivos:

• requirements.md: o que o sistema deve fazer, com critérios de aceite. Para correção de defeitos, o arquivo pode ser bugfix.md.
• design.md: como a solução será construída.
• tasks.md: a lista de tarefas de implementação.

Vantagens: as regras são discutidas antes do código, as decisões ficam registradas e cada tarefa pode ser conferida contra um requisito.

Para uma mudança pequena, uma conversa pode bastar. Para uma funcionalidade com várias regras, use uma spec e revise os três arquivos.

## Steering: regras permanentes do projeto
Arquivos de steering guardam orientações que o Kiro deve seguir: arquitetura, bibliotecas, nomes e padrões de teste.

• No projeto: .kiro/steering/, versionado com o código e compartilhado com a equipe.
• Global: ~/.kiro/steering/, para preferências pessoais em todos os projetos.
• Se houver conflito, vale a orientação do projeto.

A inclusão pode ser sempre, conforme o tipo de arquivo, manual ou automática. Use regras por tipo de arquivo para não encher o contexto com informações sem relação.

Steering orienta o modelo, mas não garante o cumprimento. Regras obrigatórias também precisam de lint, testes e políticas no pipeline.

```markdown
---
inclusion: fileMatch
fileMatchPattern: "src/handlers/**/*.ts"
---

# Handlers Lambda

- Use AWS SDK for JavaScript v3 e importe só o cliente necessário.
- Crie clientes fora do handler e mantenha dados do usuário dentro dele.
- Use o Logger do Powertools e nunca registre o evento completo.
- Valide a entrada antes de chamar qualquer serviço.
- Escreva testes com Jest para sucesso, entrada inválida e falha do serviço.
```

## Hooks: ações automáticas
Um hook executa um comando ou um pedido ao agente quando algo acontece. Exemplos de eventos: arquivo criado ou salvo pelo agente, antes ou depois do uso de uma ferramenta e fim de uma tarefa.

Usos:

• executar lint e testes depois de uma mudança;
• verificar se um handler novo tem testes;
• bloquear um comando perigoso antes da execução.

Um hook anterior ao uso da ferramenta pode impedir a ação. Um hook posterior apenas reage, porque a ação já ocorreu.

Os hooks de arquivo respondem às mudanças feitas pelo agente, e não a cada salvamento manual. Para verificar o trabalho de todos, use também o pipeline.

## MCP: ferramentas e documentação atual
Um servidor MCP liga o assistente a uma fonte ou ferramenta: documentação interna, sistema de tarefas ou consulta a um serviço. Isso ajuda quando o modelo não conhece a API ou usa uma versão antiga.

Cuidados:

• instale apenas servidores confiáveis;
• conceda permissões mínimas, de preferência só leitura;
• não coloque tokens no repositório;
• trate o conteúdo devolvido como não confiável, porque ele pode trazer prompt injection.

## Permissões do agente
O Kiro oferece modos com níveis diferentes de autonomia. No modo supervisionado, as edições são apresentadas para aprovação. Outros modos aceitam mudanças de arquivos automaticamente ou avaliam ações por regras.

Quanto maior o risco, maior deve ser a supervisão:

• trabalhe em uma branch, com o estado anterior salvo;
• use credenciais temporárias de um ambiente de desenvolvimento;
• não dê ao agente acesso de escrita à produção;
• revise comandos que apagam dados, mudam permissões ou acessam a rede.

## Revisão e segurança do código
Combine ferramentas, porque cada uma encontra problemas diferentes:

• revisão com IA: aponta erros de lógica, clareza e possíveis casos esquecidos;
• lint e verificação de tipos: aplicam regras fixas;
• Amazon Inspector: procura vulnerabilidades em código e dependências;
• varredura de segredos: evita que chaves cheguem ao repositório;
• revisão humana: confirma a regra de negócio e o risco.

O Amazon CodeGuru Reviewer ainda pode aparecer em materiais, mas não aceita novas associações de repositórios desde novembro de 2025.

Um achado de IA pode ser falso, e a ausência de achados não prova que o código é seguro.

## Gerar testes que encontram erros
Um teste gerado a partir do código tende a repetir o que o código já faz, inclusive o erro. Peça testes a partir dos requisitos.

Um bom pedido inclui:

• as regras e os exemplos esperados, com valores calculados por uma pessoa;
• limites: zero, vazio, máximo e valores inválidos;
• falhas de dependências, como throttling e timeout;
• repetição do mesmo evento, para verificar idempotência.

Confira se o teste falha quando a regra é quebrada. Um teste que continua passando não protege nada.

```typescript
import { calcularDesconto } from "../src/desconto";

// Regra: 10% a partir de R$ 200,00, com desconto máximo de R$ 50,00. Valores em centavos.
describe("calcularDesconto", () => {
  test.each([
    [19_999, 0],
    [20_000, 2_000],
    [50_000, 5_000],
    [90_000, 5_000],
  ])("pedido de %i centavos recebe %i de desconto", (total, esperado) => {
    expect(calcularDesconto(total)).toBe(esperado);
  });

  test("recusa total negativo", () => {
    expect(() => calcularDesconto(-1)).toThrow("Total inválido");
  });
});
```

## Cobertura e regressão
Cobertura mostra quais linhas foram executadas pelos testes. Ela não mostra se o resultado foi conferido corretamente. Um teste sem uma boa verificação pode aumentar a cobertura sem encontrar erros.

Quando um defeito aparecer:

1. Escreva um teste que reproduza o defeito e falhe.
2. Corrija o código.
3. Confirme que o teste passa.
4. Mantenha-o no pipeline, para evitar que o defeito volte.

A IA pode sugerir a reprodução e analisar os relatórios do CodeBuild. A execução automática no pipeline é o que garante que os testes rodem em toda mudança.

## Pegadinhas frequentes
• Steering orienta; testes e políticas garantem.
• Specs servem para funcionalidades maiores, e seus arquivos precisam de revisão.
• Um hook posterior não desfaz a ação.
• Cobertura alta não significa ausência de erros.
• Testes criados a partir de código errado podem confirmar o erro.
• Nunca envie segredos ou dados reais de clientes no pedido.

## Resumo para revisão
• Kiro: IDE e CLI com agente de desenvolvimento.
• Spec: requirements.md, design.md e tasks.md.
• Steering: .kiro/steering/ no projeto e ~/.kiro/steering/ global.
• Hook: ação automática em um evento.
• MCP: acesso a ferramentas e documentação.
• Testes: parta dos requisitos, inclua limites e falhas e confira se detectam erros.
• Código gerado passa por revisão, testes e varredura de segurança.

## Questões

Q: Uma equipe definiu em um arquivo de steering que nenhum bucket pode ser público. Mesmo assim, um template gerado criou um bucket público. Como garantir a regra?
- Repetir a mesma frase três vezes no arquivo de steering.
- Pedir ao modelo que confirme a regra no fim de cada resposta e bloquear apenas as respostas sem confirmação.
+ Manter o steering e acrescentar uma verificação obrigatória no pipeline e controles na conta.
- Apagar o steering, porque ele impede outras verificações.
E: Steering influencia a geração, mas não impõe o resultado. Uma verificação automática e o Block Public Access aplicam a regra de forma determinística.

Q: Um desenvolvedor pede testes para uma função de cálculo de frete que tem um erro. A ferramenta lê o código e gera testes que passam. Por que o erro não foi encontrado?
+ Os testes foram baseados no comportamento atual, e não na regra de negócio.
- A cobertura precisa ser exatamente 100% para um teste falhar.
- Testes gerados por IA não podem ser executados no CodeBuild.
- Os testes só encontrariam o erro se fossem executados contra a função já implantada na AWS.
E: Se o resultado esperado é copiado do código, o teste confirma o erro. Os valores esperados devem vir dos requisitos e de exemplos conferidos.

Q: Onde uma equipe deve guardar as orientações do Kiro para que valham para todas as pessoas que trabalham no projeto?
- Em ~/.kiro/steering/, no computador de cada pessoa.
- Em uma variável de ambiente da função Lambda.
- No campo de descrição da task definition.
+ Em .kiro/steering/, versionado no repositório do projeto.
E: O diretório do projeto acompanha o código e é compartilhado. O diretório pessoal vale para um usuário, e as outras opções não são lidas como steering.

Q: Uma empresa quer impedir que o agente execute um comando de exclusão antes que ele ocorra. Qual tipo de hook é adequado?
- Um hook executado depois do uso da ferramenta.
+ Um hook executado antes do uso da ferramenta, capaz de bloquear a ação.
- Um hook executado ao fim da sessão.
- Um hook executado ao criar arquivos, que documenta os comandos permitidos.
E: O hook anterior avalia a ação antes de ela ocorrer. O posterior só pode reagir. As permissões do IAM devem limitar o dano mesmo se o hook falhar.

Q: Uma pessoa cola no assistente um log de produção com nomes, documentos e tokens para pedir ajuda com um erro. Qual é a prática correta?
- Enviar o log completo, porque o contexto melhora a resposta.
- Enviar o log em duas partes, para reduzir a exposição.
+ Remover dados pessoais e segredos e enviar só o trecho necessário.
- Traduzir o log para outro idioma antes do envio.
E: Reduza o conteúdo ao mínimo e siga a política da empresa. Dividir ou traduzir não elimina os dados sensíveis. Um token exposto deve ser revogado.

Q: Um assistente sugeriu um método do AWS SDK que não existe. O que reduz a chance de isso se repetir e detecta o problema antes da publicação?
- Aumentar a memória da função que usa o SDK.
- Pedir ao mesmo modelo que revise a própria resposta e aceitar o código quando ele confirmar o método.
- Desativar a verificação de tipos do TypeScript.
+ Dar acesso à documentação atual, por exemplo por MCP, e manter compilação e testes obrigatórios.
E: A documentação atual melhora o contexto, e a compilação detecta métodos inexistentes. O modelo pode confirmar o próprio erro. Desativar os tipos esconderia o erro.

Q: Uma equipe gerou testes e chegou a 98% de cobertura. Um revisor muda a regra de propósito, e nenhum teste falha. O que isso mostra?
+ Os testes executam o código, mas não verificam bem os resultados.
- A cobertura está errada e deveria ser menor que 50%.
- O CodeBuild não executou a compilação do projeto.
- A regra não precisa de testes, porque já está coberta.
E: Um teste útil falha quando o comportamento importante é quebrado. A cobertura mede linhas executadas, não a qualidade das verificações.

Q: Uma funcionalidade nova tem 12 regras e envolve três serviços. A equipe quer revisar a solução antes de gerar o código e acompanhar cada parte. O que usar no Kiro?
- Um único pedido curto, com aceitação automática de tudo.
- Um hook ao salvar arquivos, sem documentação dos requisitos.
+ Uma spec, com requisitos, desenho e tarefas revisados pela equipe.
- Um arquivo de steering global no computador de uma pessoa.
E: A spec permite discutir os requisitos e o desenho antes da implementação e divide o trabalho em tarefas. Steering traz regras gerais, não o plano de uma funcionalidade.

Q: Um defeito corrigido no mês passado voltou depois de uma refatoração feita com IA. Qual prática evita que isso se repita?
- Proibir qualquer refatoração no projeto.
+ Criar um teste que reproduza o defeito e executá-lo em toda mudança.
- Guardar a correção em um arquivo de steering e confiar que o agente a seguirá.
- Aumentar a retenção dos logs de produção.
E: O teste de regressão falha se o comportamento errado voltar. O steering orienta, mas não impede a mudança, e os logs só mostram o problema depois.

Q: Um desenvolvedor quer usar um servidor MCP público e desconhecido, que pede uma chave de acesso com permissão de administrador. O que deve fazer?
- Usar a chave do usuário root, para evitar erros de permissão.
- Gravar a chave no repositório, para a equipe toda usar.
- Criar uma chave de administrador que expire em um ano.
+ Recusar; usar um servidor confiável, com credenciais temporárias e acesso mínimo.
E: O servidor executa ações com as credenciais recebidas. Avalie a origem e limite o acesso. Chaves permanentes de administrador ampliam muito o risco.

## Flashcards

F: Quais arquivos uma spec do Kiro produz?
V: requirements.md (ou bugfix.md), design.md e tasks.md.

F: Para que serve o steering?
V: Guardar orientações permanentes, como arquitetura, bibliotecas e padrões de teste.

F: Onde fica o steering do projeto e o global?
V: Projeto: .kiro/steering/. Global: ~/.kiro/steering/. O do projeto vale em caso de conflito.

F: O que é um hook do Kiro?
V: Uma ação automática, com comando ou pedido ao agente, disparada por um evento.

F: Qual hook pode impedir uma ação?
V: O executado antes do uso da ferramenta. O posterior apenas reage.

F: Steering garante o cumprimento de uma regra?
V: Não. Use também lint, testes, políticas e permissões.

F: O que a cobertura de testes não mostra?
V: Se os resultados foram verificados corretamente. Ela mostra apenas as linhas executadas.

F: Como pedir bons testes a uma ferramenta de IA?
V: Informe requisitos, valores esperados, limites, falhas de dependências e casos inválidos.

F: Qual é o primeiro passo ao corrigir um defeito com teste de regressão?
V: Escrever um teste que reproduza o defeito e falhe antes da correção.

F: Quais cuidados tomar com servidores MCP?
V: Origem confiável, acesso mínimo, credenciais temporárias e conteúdo tratado como não confiável.
