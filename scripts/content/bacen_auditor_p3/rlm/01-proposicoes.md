# 01. Proposições, conectivos e equivalências
@ RLM Lógica: proposições, conectivos, equivalências lógicas.

## Tabela-verdade em uma linha cada
Proposição é frase declarativa que pode ser verdadeira ou falsa. Pergunta e ordem não são.
• p e q: verdadeira só se as duas forem.
• p ou q: falsa só se as duas forem falsas.
• ou p ou q: verdadeira se só uma for.
• se p, então q: falsa só com p verdadeira e q falsa.
• p se e somente se q: verdadeira se as duas têm o mesmo valor.

## Equivalências
Se p, então q equivale a:
• se não q, então não p (contrapositiva);
• não p ou q.

Não equivale a “se q, então p” (recíproca) nem a “se não p, então não q” (inversa).

## Negações
• não (p e q): não p ou não q.
• não (p ou q): não p e não q.
• não (se p, então q): p e não q.

Em “se p, então q”, p é condição suficiente para q, e q é condição necessária para p.

## Questões
Q: Considere a afirmação: “Se o relatório foi aprovado, então o auditor assinou o laudo”. A afirmação logicamente equivalente é
- Se o relatório não foi aprovado, então o auditor não assinou o laudo. :: É a inversa, que não é equivalente.
- O relatório foi aprovado ou o auditor não assinou o laudo. :: O correto seria “não foi aprovado ou assinou”.
+ Se o auditor não assinou o laudo, então o relatório não foi aprovado. :: É a contrapositiva: inverte e nega.
- O relatório foi aprovado e o auditor não assinou o laudo. :: É a negação da afirmação.
- Se o auditor assinou o laudo, então o relatório foi aprovado. :: É a recíproca, que não é equivalente.
E: Troque a ordem e negue as duas partes.

Q: A negação lógica de “O sistema caiu e o envio atrasou” é
- Se o sistema caiu, então o envio atrasou. :: Condicional não é a negação da conjunção.
+ O sistema não caiu ou o envio não atrasou. :: Nega-se cada parte e troca-se “e” por “ou”.
- O sistema não caiu e o envio não atrasou. :: Basta uma das partes ser falsa, e não as duas.
- O envio atrasou, embora o sistema não tenha caído. :: Também descreve um único caso.
- O sistema não caiu, mas o envio atrasou. :: Descreve só um dos casos que tornam a frase falsa.
E: Para um “e” ser falso, basta uma parte falsa.

Q: Sejam p, q e r proposições simples. Sabe-se que são FALSAS as compostas: p ou não q; q e não r. Os valores lógicos de p, q e r são, respectivamente,
- verdadeiro, falso, falso. :: A primeira composta seria verdadeira.
- verdadeiro, verdadeiro, verdadeiro. :: Com p verdadeira, a primeira seria verdadeira.
- falso, verdadeiro, falso. :: Com r falsa, “q e não r” seria verdadeira.
+ falso, verdadeiro, verdadeiro. :: A primeira exige p falsa e q verdadeira. A segunda, com q verdadeira, exige r verdadeira.
- falso, falso, verdadeiro. :: Com q falsa, “p ou não q” seria verdadeira.
E: Comece pela composta que só tem um jeito de ser falsa.

Q: Um chefe disse: “Se houver falha, então a equipe será avisada”. Ele mentiu. Logo, é verdade que
+ houve falha e a equipe não foi avisada. :: A condicional só é falsa nesse caso.
- houve falha e a equipe foi avisada. :: Nesse caso, a promessa teria sido cumprida.
- não houve falha e a equipe foi avisada. :: Nesse caso, a condicional seria verdadeira.
- não houve falha e a equipe não foi avisada. :: Nesse caso, a condicional seria verdadeira.
- se não houver falha, a equipe não será avisada. :: A negação da condicional não é outra condicional.
E: Promessa quebrada: a condição ocorreu, e o prometido, não.

Q: Sabe-se que as três afirmações a seguir são verdadeiras: “Se Ana viajou, então Bia trabalhou”; “Se Bia trabalhou, então Caio não faltou”; “Caio faltou”. É correto concluir que
- Ana viajou e Bia trabalhou. :: Contraria a falta de Caio.
- nada se pode afirmar sobre a viagem de Ana. :: A cadeia de contrapositivas define o fato.
- Ana viajou e Bia não trabalhou. :: Se Ana tivesse viajado, Bia teria trabalhado.
- Ana não viajou e Bia trabalhou. :: Se Bia tivesse trabalhado, Caio não teria faltado.
+ Ana não viajou e Bia não trabalhou. :: Caio faltou, então Bia não trabalhou. Logo, Ana não viajou.
E: Comece pela proposição simples e volte pela contrapositiva.

Q: Afirma-se: “Ter certificado é condição necessária para operar o sistema”. Em forma de condicional, a afirmação é
+ Se opera o sistema, então tem certificado. :: O que é necessário fica depois do “então”.
- Se não opera o sistema, então não tem certificado. :: Equivale à forma anterior, com a condição suficiente.
- Tem certificado se e somente se opera o sistema. :: Exigiria que fosse necessária e suficiente.
- Se tem certificado, então opera o sistema. :: Trata o certificado como condição suficiente.
- Se não opera o sistema, então tem certificado. :: Não decorre da afirmação.
E: Suficiente vem antes do “então”. Necessária vem depois.

Q: A afirmação “O pedido é urgente ou aguarda na fila” é equivalente a
- Se o pedido aguarda na fila, então não é urgente. :: O “ou” comum permite que as duas partes sejam verdadeiras.
- Se o pedido é urgente, então aguarda na fila. :: Equivale a “não é urgente ou aguarda”.
- O pedido não é urgente e não aguarda na fila. :: É a negação da afirmação.
- Se o pedido é urgente, então não aguarda na fila. :: Valeria para o “ou” exclusivo.
+ Se o pedido não é urgente, então aguarda na fila. :: “p ou q” equivale a “se não p, então q”.
E: Negue a primeira parte e troque o “ou” por “se..., então”.

Q: Considere as proposições p: “2 + 3 = 5” e q: “7 é par”. Avalie as afirmativas a seguir.\nI. “Se q, então p” é verdadeira.\nII. “p se e somente se q” é verdadeira.\nIII. “ou p ou q” é verdadeira.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: Os valores são diferentes, logo a bicondicional é falsa.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: Com q falsa, a condicional é verdadeira, e só uma das partes é verdadeira.
- II e III, apenas. :: A II é falsa.
E: Condicional com antecedente falso é sempre verdadeira.

## Flashcards
F: Equivalências de “se p, então q”?
V: “Se não q, então não p” e “não p ou q”.
F: Negação de “se p, então q”?
V: p e não q.
F: Quando a condicional é falsa?
V: Só com a primeira parte verdadeira e a segunda falsa.
F: Suficiente ou necessária?
V: Em “se p, então q”, p é suficiente e q é necessária.
