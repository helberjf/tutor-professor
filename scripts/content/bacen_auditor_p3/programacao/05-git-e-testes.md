# 05. Git, documentação e testes
@ 2 Versionamento com Git: repositórios, commits, branches, merges, pull requests, code review e conflitos; documentação; testes unitários, de integração, de regressão e de qualidade de dados.

## Git
Caminho: pasta de trabalho, área de preparação (add), repositório local (commit), remoto (push).

• fetch baixa sem mudar o seu código. pull = fetch + merge.
• merge junta e preserva o histórico. rebase reaplica os commits e deixa o histórico em linha. Não faça rebase de branch já compartilhada.
• revert cria um commit que desfaz: seguro em branch pública. reset move o ponteiro: pode apagar trabalho.
• Conflito: a mesma parte mudou nos dois lados. Edite, add e commit.

## Testes
• Unitário: uma função isolada, rápido. Dublês (mocks) substituem o que é externo.
• Integração: partes juntas, como código e banco.
• Regressão: o que funcionava continua funcionando.
• Dados: chave única, sem nulos, faixa válida, total conferido.

TDD: vermelho (teste falha), verde (código mínimo), refatorar (melhorar sem mudar o comportamento). Cobertura alta não garante teste bom.

## Documentar e revisar
• README: o que é, como instalar e como executar.
• Docstring: o que a função faz, o que recebe e o que devolve.
• Commit pequeno, com mensagem que diz o porquê.
• Revisão de código: outra pessoa lê antes do merge. Procura erro, risco e falta de teste.

## Questões
Q: Um commit com erro já foi enviado à branch principal, usada por toda a equipe. A forma segura de desfazê-lo é
- git reset --hard, seguido de envio forçado para a branch. :: Reescreve o histórico dos colegas.
- git stash, que guarda as mudanças ainda não gravadas. :: Trata do trabalho local não gravado.
- git fetch, que baixa as novidades do repositório remoto. :: Não desfaz nada.
- git rebase, que reaplica os commits sobre outra base. :: Também reescreve o histórico.
+ git revert, que cria um novo commit com a mudança inversa. :: O histórico compartilhado não é reescrito.
E: Público: revert. Local e não enviado: reset.

Q: A diferença entre git fetch e git pull é que o pull
- cria uma cópia completa do repositório remoto. :: Quem cria é o clone.
- envia as mudanças locais ao repositório remoto. :: Quem envia é o push.
- apaga as mudanças locais que ainda não foram enviadas. :: O pull não tem essa função.
+ baixa as mudanças e já as integra à branch atual. :: É um fetch seguido de merge, ou de rebase.
- baixa as mudanças sem alterar a branch atual. :: Essa é a descrição do fetch.
E: fetch olha. pull traz para dentro.

Q: No ciclo do TDD, a fase de refatoração consiste em
- escrever um teste que falha, antes de existir o código. :: É a fase vermelha.
- escrever o mínimo de código para o teste passar. :: É a fase verde.
- remover os testes que ficaram lentos depois da mudança. :: Reduz a proteção.
+ melhorar a estrutura do código sem mudar o seu comportamento. :: Os testes garantem que tudo continua funcionando.
- acrescentar funções novas que os testes ainda não cobrem. :: Novo comportamento começa por novo teste.
E: Vermelho, verde, refatorar.

Q: Depois da correção de um cálculo de juros, outro relatório, que funcionava, passou a dar erro. O tipo de teste que deveria ter apontado o problema é o de
- carga, que mede a resposta com muitos usuários. :: Trata do desempenho.
- usabilidade, que observa o uso por pessoas reais. :: Trata da facilidade de uso.
+ regressão, que repete as verificações do que já funcionava. :: Detecta efeitos colaterais da mudança.
- invasão, que procura falhas de segurança. :: Trata da segurança.
- aceitação, que confirma o pedido novo do cliente. :: Foca no requisito novo.
E: Mudou aqui e quebrou ali: regressão.

Q: Duas pessoas alteraram a mesma linha de um arquivo em branches diferentes. No merge, o Git
+ aponta o conflito e pede que alguém escolha o conteúdo final. :: Ele não sabe qual versão é a correta.
- apaga a linha alterada nas duas branches do projeto. :: Nenhum conteúdo é apagado assim.
- mantém as duas alterações em arquivos separados. :: Ele marca os trechos no mesmo arquivo.
- mantém a alteração mais recente, pela data do commit. :: A data não decide conflitos.
- mantém a alteração da branch principal, por prioridade. :: Não há essa prioridade automática.
E: Linhas diferentes: junta sozinho. Mesma linha: conflito.

Q: Uma equipe quer testar, a cada carga, se a chave é única, se não há datas futuras e se o total confere com a origem. Esses são exemplos de testes de
- mutação, aplicados à força dos testes existentes. :: Avaliam a qualidade dos testes de código.
+ qualidade de dados, aplicados ao conteúdo da carga. :: Verificam unicidade, validade e reconciliação.
- estresse, aplicados ao limite de carga do servidor. :: Não se mede capacidade.
- unidade, aplicados a uma função isolada do código. :: O alvo aqui são os dados.
- interface, aplicados às telas usadas pelas pessoas. :: Não há telas envolvidas.
E: Código certo com dado errado ainda dá resultado errado.

Q: Uma função consulta uma API externa e calcula um índice. Para o teste unitário do cálculo ser rápido e estável, deve-se
- retirar o cálculo da função e deixar só a chamada. :: Elimina o que se quer testar.
- repetir o teste até que a API responda no prazo. :: Mantém o teste instável.
- chamar a API real em cada execução do teste. :: O teste depende da rede e do dado do dia.
- testar a função só depois da entrega em produção. :: Descobre o erro tarde.
+ substituir a API por um dublê com resposta fixa. :: Isola o cálculo da rede e do serviço.
E: Unitário testa a sua lógica, e não a rede.

Q: Sobre versionamento e testes, avalie as afirmativas a seguir.\nI. O pull request permite a revisão do código antes da integração.\nII. Cobertura de 100% garante a ausência de defeitos.\nIII. Arquivos com senhas devem ficar fora do repositório.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: Uma linha executada pode estar mal verificada.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: Revisão prévia e proteção de credenciais.
- II e III, apenas. :: A II é falsa.
E: Senha que entrou no histórico deve ser trocada.

## Flashcards
F: revert ou reset?
V: revert cria commit inverso. reset move o ponteiro e reescreve o histórico.
F: merge ou rebase?
V: merge preserva o histórico. rebase reaplica os commits em linha.
F: Fases do TDD?
V: Vermelho, verde, refatorar.
F: Teste unitário ou de integração?
V: Parte isolada; partes funcionando juntas.
