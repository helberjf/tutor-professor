# 01. Lógica proposicional: conectivos e tabela-verdade
@ RLM 1. Lógica proposicional: proposições simples e compostas, conectivos lógicos, tabelas-verdade, tautologia, contradição e contingência.

## O que é proposição
Proposição é uma frase declarativa que só pode ser verdadeira (V) ou falsa (F).
• “O expediente termina às 18h” é proposição.
• “Que horas são?”, “Feche a porta” e “Que dia lindo!” não são: pergunta, ordem e exclamação não têm valor lógico.
• “x + 3 = 10” também não é: sem o valor de x, não se sabe se é V ou F. É uma sentença aberta.

A proposição simples traz uma única afirmação. A composta liga duas ou mais por conectivos.

## Os cinco conectivos
• p e q (conjunção): V só se as duas forem V.
• p ou q (disjunção): F só se as duas forem F.
• ou p ou q (disjunção exclusiva): V se exatamente uma for V.
• se p, então q (condicional): F só com p V e q F.
• p se e somente se q (bicondicional): V se as duas tiverem o mesmo valor.

Para decorar a condicional: a promessa só é quebrada quando a condição acontece e o prometido, não.

## Tabela-verdade e classificação
Com n proposições simples, a tabela tem 2 elevado a n linhas. Com 3, são 8 linhas.
• Tautologia: sempre V. Exemplo: “chove ou não chove”.
• Contradição: sempre F. Exemplo: “chove e não chove”.
• Contingência: V em algumas linhas e F em outras.

O número de linhas depende só das proposições simples diferentes. Repetir p não aumenta a tabela.

## Como a FGV cobra
A banca dá compostas com valor conhecido e pede o valor das simples. Comece pela que só tem um jeito de acontecer: conjunção verdadeira, disjunção falsa ou condicional falsa. A armadilha mais comum é tratar a condicional com antecedente falso como falsa. Ela é verdadeira.

## Questões
Q: Um técnico separou cinco frases de um manual interno para um exercício de lógica. A única que é uma proposição lógica é
+ O setor de protocolo funciona aos domingos. :: É declarativa e pode ser julgada verdadeira ou falsa, mesmo que seja falsa.
- O número x de processos é maior que 10. :: É sentença aberta: sem o valor de x, não se pode julgar.
- Quem recebeu o malote desta manhã? :: É uma pergunta, que não se julga verdadeira ou falsa.
- Que atendimento excelente o deste setor! :: É uma exclamação, sem valor lógico.
- Registre a entrada do documento no sistema. :: É uma ordem, e ordem não tem valor lógico.
E: Proposição não precisa ser verdadeira. Precisa poder ser julgada.

Q: Sobre um pagamento, sabe-se que é FALSA a afirmação “Se a nota foi atestada, então o pagamento foi feito”. É correto concluir que
- a nota foi atestada e o pagamento foi feito. :: Nesse caso, a promessa foi cumprida, e a condicional é verdadeira.
- o pagamento não foi feito, mas nada se sabe da nota. :: A falsidade da condicional define os dois valores.
- a nota não foi atestada e o pagamento não foi feito. :: Também aqui a condicional seria verdadeira.
- a nota não foi atestada e o pagamento foi feito. :: Com o antecedente falso, a condicional seria verdadeira.
+ a nota foi atestada e o pagamento não foi feito. :: É o único caso em que a condicional é falsa.
E: A condicional só é falsa com a primeira parte verdadeira e a segunda falsa.

Q: Sejam p, q e r proposições simples. A composta “(p e não q) ou r” é FALSA, e p é VERDADEIRA. Os valores lógicos de q e r são, respectivamente,
- falso e verdadeiro. :: As duas partes do “ou” seriam verdadeiras.
- falso e falso. :: Com q falsa, “p e não q” seria verdadeira.
- verdadeiro e indeterminado. :: O “ou” falso obriga r a ser falsa.
+ verdadeiro e falso. :: Para o “ou” ser falso, r é falsa e “p e não q” é falsa. Com p verdadeira, “não q” é falsa, e q é verdadeira.
- verdadeiro e verdadeiro. :: Com r verdadeira, o “ou” seria verdadeiro.
E: Disjunção falsa tem um só caminho: as duas partes falsas.

Q: Considere as afirmativas sobre a tabela-verdade da proposição “Se p e q, então p ou r”, em que p, q e r são simples.\nI. A tabela tem 8 linhas.\nII. A proposição é uma tautologia.\nIII. Há uma linha em que a proposição é falsa.\nEstá correto o que se afirma em
+ I e II, apenas. :: São 3 simples, logo 8 linhas. Para ser falsa, “p e q” seria V, o que faz p V e torna “p ou r” V. Nunca é falsa.
- II, apenas. :: A afirmativa I também está certa: 2 elevado a 3 é 8.
- III, apenas. :: Não existe linha falsa.
- I e III, apenas. :: Se “p e q” é verdadeira, p é verdadeira, e “p ou r” não pode ser falsa.
- I, apenas. :: A afirmativa II também está certa: nenhuma linha dá falso.
E: Para testar tautologia, tente tornar a proposição falsa. Se não der, é tautologia.

Q: O chefe de uma unidade afirmou: “Ou Marta assume o plantão, ou Nilo assume o plantão”. A afirmação, com sentido exclusivo, foi verdadeira. Logo,
- pelo menos um dos dois assumiu o plantão. :: É verdade, mas permitiria os dois, o que o exclusivo proíbe.
+ exatamente um dos dois assumiu o plantão. :: É a definição da disjunção exclusiva.
- os dois podem ter assumido o plantão. :: Isso vale para o “ou” comum, que é inclusivo.
- nenhum dos dois assumiu o plantão. :: Com as duas partes falsas, a afirmação seria falsa.
- Marta assumiu, e Nilo, não. :: É um caso possível, mas o contrário também é.
E: “Ou p ou q” exige valores diferentes.

Q: Sabe-se que é VERDADEIRA a proposição “O cofre foi aberto se, e somente se, os dois gerentes estavam presentes”. Em certo dia, um dos gerentes faltou. Nesse dia,
+ o cofre não foi aberto. :: Os dois lados da bicondicional têm o mesmo valor: um falso obriga o outro a ser falso.
- o outro gerente também faltou. :: Nada se afirma sobre o outro gerente.
- o cofre pode ter sido aberto ou não. :: Isso ocorreria em uma condicional simples, não na bicondicional.
- a proposição passou a ser falsa. :: O enunciado garante que ela é verdadeira.
- o cofre foi aberto por um só gerente. :: Contraria a bicondicional, que é verdadeira.
E: Na bicondicional, os dois lados andam juntos.

Q: Assinale a opção que apresenta uma contradição.
- Se o malote chegou, então o malote não chegou. :: É contingência: é verdadeira quando o malote não chegou.
+ O malote chegou e o malote não chegou. :: As duas partes nunca são verdadeiras juntas: a conjunção é sempre falsa.
- O malote chegou e o lacre estava rompido. :: É contingência: depende dos fatos.
- O malote chegou ou o malote não chegou. :: É tautologia: uma das partes é sempre verdadeira.
- Se o malote chegou, então o malote chegou. :: É tautologia: antecedente e consequente têm o mesmo valor.
E: Contradição é falsa em todas as linhas da tabela.

## Flashcards
F: Quando a condicional “se p, então q” é falsa?
V: Só quando p é verdadeira e q é falsa.
F: Quando a disjunção “p ou q” é falsa?
V: Só quando as duas são falsas.
F: Quantas linhas tem a tabela-verdade com n proposições simples?
V: 2 elevado a n.
F: O que é tautologia, contradição e contingência?
V: Sempre verdadeira; sempre falsa; às vezes verdadeira e às vezes falsa.
F: Pergunta, ordem e exclamação são proposições?
V: Não. Não podem ser julgadas verdadeiras ou falsas.
