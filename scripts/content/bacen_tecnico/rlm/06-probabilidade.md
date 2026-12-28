# 06. Probabilidade
@ RLM 5. Probabilidade: espaços amostrais e cálculo de probabilidades.

## Definição
Espaço amostral é o conjunto de todos os resultados possíveis. Se todos são igualmente prováveis:
P(A) = casos favoráveis ÷ casos possíveis.

A probabilidade vai de 0 a 1. O evento complementar tem P(não A) = 1 − P(A).

## Regras do “e” e do “ou”
• P(A ou B) = P(A) + P(B) − P(A e B). Se não podem ocorrer juntos, a última parcela é zero.
• P(A e B) = P(A) × P(B), se forem independentes.
• P(A e B) = P(A) × P(B dado A), nos demais casos.

Sem reposição, o segundo sorteio muda: há um elemento a menos no total.

## Probabilidade condicional
P(A dado B) = P(A e B) ÷ P(B).
A informação reduz o espaço amostral. “Sabendo que o processo é urgente” manda contar só os urgentes.

Exemplo: de 40 processos, 10 são urgentes, e 4 dos urgentes estão atrasados. Sabendo que é urgente, a chance de estar atrasado é 4/10, e não 4/40.

## Questões
Q: Em uma gaveta há 5 canetas azuis e 3 pretas. Duas são retiradas ao acaso, sem reposição. A probabilidade de as duas serem azuis é
- 20/64 :: Tirou uma azul, mas não reduziu o total para 7.
- 5/8 :: É a chance de só a primeira ser azul.
+ 5/14 :: 5/8 × 4/7 = 20/56 = 5/14.
- 25/64 :: Considerou que a primeira caneta voltou à gaveta.
- 9/14 :: É a chance de haver ao menos uma preta.
E: Sem reposição, mudam os favoráveis e o total.

Q: Um alarme tem dois sensores independentes. Cada um falha com probabilidade 0,1. O alarme funciona se ao menos um sensor funcionar. A probabilidade de o alarme funcionar é
- 0,18 :: É a chance de exatamente um funcionar.
- 0,81 :: É a chance de os dois funcionarem.
- 0,80 :: Somou as falhas e subtraiu de 1.
- 0,90 :: É a chance de um sensor específico funcionar.
+ 0,99 :: Só não funciona se os dois falharem: 1 − 0,1 × 0,1.
E: Ao menos um funciona = 1 − todos falham.

Q: De 50 processos, 20 são urgentes e, desses, 8 estão atrasados. Entre os não urgentes, 6 estão atrasados. Sorteia-se um processo e verifica-se que está atrasado. A probabilidade de que ele seja urgente é
- 3/7 :: É a chance de não ser urgente sabendo que está atrasado.
- 4/25 :: É a chance de ser urgente e atrasado: 8/50.
- 2/5 :: É a chance de estar atrasado sabendo que é urgente: 8/20.
- 7/25 :: É a chance de estar atrasado: 14/50.
+ 4/7 :: São 14 atrasados, dos quais 8 urgentes: 8/14.
E: O que já se sabe vira o novo total.

Q: Lançam-se dois dados comuns. A probabilidade de a soma ser 9 é
- 1/12 :: Seria com 3 casos favoráveis.
- 1/18 :: Contou só dois pares e esqueceu a ordem.
- 5/36 :: É a chance de a soma ser 8.
+ 1/9 :: Os pares são (3,6), (4,5), (5,4) e (6,3): 4/36.
- 1/11 :: Tratou as 11 somas como igualmente prováveis.
E: O espaço amostral tem 36 pares ordenados.

Q: Em uma unidade, 60% dos servidores fizeram o curso de segurança, 50% fizeram o de atendimento e 30% fizeram os dois. Sorteado um servidor, a probabilidade de ele não ter feito nenhum dos dois é
- 30% :: É a chance de ter feito os dois.
- 50% :: É a chance de ter feito exatamente um.
+ 20% :: Fizeram ao menos um: 60 + 50 − 30 = 80%. Restam 20%.
- 80% :: É a chance de ter feito ao menos um.
- 0% :: Somou 60 e 50 sem descontar os 30.
E: Some e desconte a parte comum. Depois, use o complementar.

Q: Uma comissão de 2 pessoas será sorteada entre 4 homens e 3 mulheres. A probabilidade de ser formada por um homem e uma mulher é
- 1/2 :: Supôs que as composições são igualmente prováveis.
+ 4/7 :: 4 × 3 = 12 casos em 21 possíveis.
- 3/7 :: É a chance de as duas pessoas serem do mesmo sexo.
- 2/7 :: Considerou só a ordem homem e depois mulher.
- 12/49 :: Permitiu sortear a mesma pessoa duas vezes e fixou a ordem.
E: Conte as duplas mistas e divida pelas duplas possíveis.

Q: Sobre eventos A e B de um mesmo experimento, com probabilidades positivas, avalie se são verdadeiras (V) ou falsas (F).\n( ) Se são mutuamente exclusivos, são independentes.\n( ) Se são independentes, P(A e B) = P(A) × P(B).\n( ) A soma P(A) + P(não A) é igual a 1.\nAs afirmativas são, respectivamente,
- F, V e F. :: Um evento ou ocorre ou não: a soma é 1.
- V, F e V. :: O produto é a própria definição de independência.
- V, V e V. :: A primeira confunde exclusivos com independentes.
- F, F e V. :: A segunda está certa.
+ F, V e V. :: Exclusivos nunca ocorrem juntos, logo um informa sobre o outro. As demais são definições.
E: Exclusivos: se um ocorre, o outro não. Isso é dependência.

## Flashcards
F: P(A ou B)?
V: P(A) + P(B) − P(A e B).
F: P(A dado B)?
V: P(A e B) ÷ P(B).
F: O que muda sem reposição?
V: O total diminui, e a segunda probabilidade depende da primeira.
F: P(ao menos um)?
V: 1 − P(nenhum).
F: Eventos exclusivos são independentes?
V: Não, se tiverem probabilidade positiva.
