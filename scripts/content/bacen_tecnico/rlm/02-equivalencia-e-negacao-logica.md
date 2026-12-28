# 02. Equivalência e negação lógica
@ RLM 2. Equivalência e negação lógica: Leis de De Morgan, condicional, bicondicional e negação de quantificadores.

## Equivalências da condicional
“Se p, então q” equivale a:
• se não q, então não p (contrapositiva);
• não p ou q.

Não equivale a “se q, então p” (recíproca) nem a “se não p, então não q” (inversa).

Exemplo: “Se o crachá venceu, então a catraca trava” equivale a “Se a catraca não trava, então o crachá não venceu”.

## Negações com “e” e “ou”
Leis de De Morgan:
• não (p e q) = não p ou não q;
• não (p ou q) = não p e não q.

Negue cada parte e troque o conectivo. Negar só uma parte ou manter o conectivo são os erros que a banca oferece.

## Negação da condicional e da bicondicional
• não (se p, então q) = p e não q. A primeira parte se mantém, e a segunda é negada. A negação não é outra condicional.
• não (p se e somente se q) = ou p ou q: uma acontece sem a outra.

## Negação de quantificadores
• “Todo A é B” se nega com “algum A não é B”.
• “Nenhum A é B” se nega com “algum A é B”.
• “Algum A é B” se nega com “nenhum A é B”.
• “Algum A não é B” se nega com “todo A é B”.

“Todo” não se nega com “nenhum”: as duas frases podem ser falsas ao mesmo tempo.

## Questões
Q: Um aviso no setor de tesouraria diz: “Se o alarme dispara, então a porta trava”. Uma frase logicamente equivalente ao aviso é
- Se a porta trava, então o alarme dispara. :: É a recíproca. A porta pode travar por outro motivo.
- Se o alarme não dispara, então a porta não trava. :: É a inversa, que também não equivale.
- O alarme dispara ou a porta não trava. :: A forma com “ou” seria “o alarme não dispara ou a porta trava”.
+ Se a porta não trava, então o alarme não dispara. :: É a contrapositiva: inverte a ordem e nega as duas partes.
- O alarme dispara e a porta não trava. :: É a negação do aviso.
E: Contrapositiva: troque a ordem e negue as duas partes.

Q: Em uma reunião, alguém afirmou: “O relatório está pronto e a planilha está correta”. A negação lógica dessa afirmação é
- O relatório está pronto ou a planilha está correta. :: Trocou o conectivo, mas não negou as partes.
+ O relatório não está pronto ou a planilha não está correta. :: Nega cada parte e troca “e” por “ou”.
- Se o relatório está pronto, então a planilha está correta. :: Condicional entre as partes não nega a conjunção.
- O relatório não está pronto e a planilha não está correta. :: Manteve o “e”. Basta uma parte falhar para a frase ser falsa.
- O relatório não está pronto, mas a planilha está correta. :: “Mas” tem valor de “e”, e só uma parte foi negada.
E: Lei de De Morgan: negue as partes e troque o conectivo.

Q: A negação de “Todos os servidores do setor fizeram o curso” é
- Nenhum servidor do setor fez o curso. :: Vai além: a frase original seria falsa mesmo com um só faltante.
- Apenas um servidor do setor não fez o curso. :: Exige exatamente um, mas podem ser vários.
+ Ao menos um servidor do setor não fez o curso. :: Um único caso contrário já derruba o “todos”.
- Alguns servidores do setor fizeram o curso. :: Pode ser verdade junto com a frase original.
- Todos os servidores do setor não fizeram o curso. :: Diz o mesmo que “nenhum fez”.
E: “Todo” se nega com “algum não”.

Q: Um gestor declarou: “Se o orçamento for liberado, contratarei a empresa”. Um colega disse que a declaração era falsa. Para o colega ter razão, é preciso que
- o orçamento não seja liberado e o gestor contrate a empresa. :: Com o antecedente falso, a declaração é verdadeira.
+ o orçamento seja liberado e o gestor não contrate a empresa. :: É a negação da condicional: mantém a primeira e nega a segunda.
- se o orçamento não for liberado, o gestor não contrate a empresa. :: A negação de uma condicional não é outra condicional.
- o orçamento não seja liberado e o gestor não contrate a empresa. :: A declaração continuaria verdadeira.
- o orçamento não seja liberado ou o gestor contrate a empresa. :: É equivalente à declaração, e não a negação dela.
E: Negação de “se p, então q”: p e não q.

Q: Sobre a afirmação “Nenhum documento sigiloso saiu do arquivo”, considere:\nI. Sua negação é “Algum documento sigiloso saiu do arquivo”.\nII. Ela equivale a “Todo documento sigiloso não saiu do arquivo”, isto é, todos permaneceram.\nIII. Sua negação é “Todos os documentos sigilosos saíram do arquivo”.\nEstá correto o que se afirma em
- III, apenas. :: Todos saírem não é a negação de nenhum sair.
+ I e II, apenas. :: “Nenhum” se nega com “algum” e equivale a dizer que todos deixaram de sair.
- II e III, apenas. :: A III exagera: basta um documento ter saído.
- I, II e III. :: A III está errada, pois há casos intermediários.
- I, apenas. :: A II também está certa: nenhum saiu é o mesmo que todos ficaram.
E: Entre “nenhum” e “todos” há casos intermediários. Por isso um não nega o outro.

Q: “O sistema bloqueia o usuário se, e somente se, ele erra a senha três vezes.” Se essa afirmação é FALSA, pode-se concluir que
- não houve bloqueio nem três erros de senha. :: Com os dois lados falsos, ela também seria verdadeira.
- houve bloqueio e houve três erros de senha. :: Com os dois lados verdadeiros, ela seria verdadeira.
- houve três erros de senha sem bloqueio, necessariamente. :: É um dos dois casos possíveis, e não o único.
- o sistema nunca bloqueia o usuário. :: A falsidade não permite essa generalização.
+ houve bloqueio sem três erros ou três erros sem bloqueio. :: A bicondicional é falsa quando um lado ocorre sem o outro.
E: Negar a bicondicional é afirmar que os lados têm valores diferentes.

Q: Uma servidora disse: “Vou ao arquivo ou não vou ao protocolo”. Uma frase equivalente ao que ela disse é
- Não vou ao arquivo e vou ao protocolo. :: É a negação do que ela disse.
- Se não vou ao protocolo, então vou ao arquivo. :: Equivale a “vou ao protocolo ou vou ao arquivo”.
+ Se vou ao protocolo, então vou ao arquivo. :: “Não p ou q” equivale a “se p, então q”, com p = ir ao protocolo.
- Se vou ao arquivo, então não vou ao protocolo. :: Equivale a “não vou a um ou não vou ao outro”.
- Se vou ao arquivo, então vou ao protocolo. :: Equivale a “não vou ao arquivo ou vou ao protocolo”.
E: Para passar do “ou” ao “se… então”, negue uma parte e mantenha a outra.

## Flashcards
F: Contrapositiva de “se p, então q”?
V: Se não q, então não p. É equivalente.
F: Negação de “se p, então q”?
V: p e não q.
F: Negação de “p ou q”?
V: Não p e não q.
F: Negação de “todo A é B”?
V: Algum A não é B.
F: “Se p, então q” com o conectivo “ou”?
V: Não p ou q.
