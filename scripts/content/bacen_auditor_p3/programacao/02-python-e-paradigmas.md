# 02. Python, funções e orientação a objetos
@ 2 Funções, módulos e pacotes; orientação a objetos e programação funcional; Python: exceções, depuração, arquivos, APIs e automação.

## Tipos e cópias
• Lista: mutável. Tupla: imutável. Conjunto: sem repetição e sem ordem. Dicionário: chave e valor.
• b = a não copia: os dois nomes apontam para a mesma lista. Use a.copy() ou copy.deepcopy(a).

Armadilha: valor padrão mutável, como def f(x, l=[]), é criado uma vez e reaproveitado.

## Funções e estilos
• Compreensão: [x*2 for x in l if x > 0].
• Gerador (yield): entrega um valor por vez e poupa memória.
• Funcional: map, filter, funções puras, sem efeito colateral.
• Objetos: encapsular, herdar, polimorfismo e abstração. Herança é “é um”. Composição é “tem um”.

## Erros, arquivos e APIs
try, except, else (sem erro) e finally (sempre). Capture o erro específico.

with fecha o arquivo mesmo com erro. Em APIs, envie o token no cabeçalho, defina timeout e confira o código HTTP.

## Questões
Q: Considere o código a seguir.\ndef f(x, itens=[]):\n    itens.append(x)\n    return itens\nf(1)\nprint(f(2))\nA saída é
- None :: A função devolve a lista.
- [2] :: Seria assim se a lista fosse criada a cada chamada.
- [1] :: A segunda chamada acrescenta o 2.
+ [1, 2] :: A lista padrão é criada uma vez e guarda o valor da primeira chamada.
- [2, 1] :: append coloca no fim.
E: Use itens=None e crie a lista dentro da função.

Q: Considere o código a seguir.\na = [1, 2, 3]\nb = a\nb.append(4)\nc = a[:]\nc.append(5)\nprint(len(a), len(b), len(c))\nA saída é
- 3 4 4 :: a também recebeu o 4, e c tem cinco itens.
- 5 5 5 :: O fatiamento criou uma nova lista.
+ 4 4 5 :: a e b são a mesma lista, e c é uma cópia com um item a mais.
- 4 4 4 :: c recebeu o 5.
- 3 4 5 :: b não é uma cópia de a.
E: Atribuir não copia.

Q: Um script consulta uma API com requests.get(url), sem outros parâmetros. Em um dia de falha do serviço, ele ficou parado por horas. Em outro, gravou uma página de erro como se fossem dados. As duas correções são, respectivamente,
- usar try sem indicar exceção e gravar a resposta duas vezes. :: Não limita a espera nem verifica a resposta.
- trocar GET por POST e conferir o tamanho do arquivo gravado. :: O verbo não resolve a espera, e o tamanho não revela o erro.
+ definir timeout e verificar o código HTTP da resposta. :: Limita a espera e impede o uso de uma resposta de erro.
- aumentar a memória do servidor e definir timeout na gravação. :: A espera é pela rede, e não por memória.
- pôr o token no endereço e repetir a chamada até funcionar. :: Expõe a credencial e pode repetir sem fim.
E: raise_for_status() transforma o código de erro em exceção.

Q: Considere o código a seguir.\ntry:\n    v = int("12a")\nexcept ValueError:\n    print("erro")\nelse:\n    print("certo")\nfinally:\n    print("fim")\nA saída tem, nesta ordem,
- certo e fim. :: else só roda sem exceção.
- somente erro. :: finally também é executado.
+ erro e fim. :: A conversão falha, e finally sempre roda.
- erro, certo e fim. :: else não roda depois de exceção.
- somente fim. :: O erro é tratado e imprime a mensagem.
E: else: deu certo. finally: sempre.

Q: Um arquivo de 40 GB precisa ser lido linha a linha em um computador com 8 GB de memória. A abordagem adequada é
+ percorrer o arquivo com um gerador, uma linha por vez. :: Só a linha atual fica na memória.
- carregar tudo com readlines() e percorrer a lista. :: A lista não cabe na memória.
- carregar tudo com read() e dividir por quebra de linha. :: Também exige o arquivo inteiro na memória.
- criar uma compreensão de lista com todas as linhas. :: A lista inteira ficaria na memória.
- copiar o conteúdo para uma tupla, por ser imutável. :: Imutável não significa menor.
E: Gerador produz sob demanda.

Q: Uma classe Relatorio tem o método exportar(). As classes RelatorioPDF e RelatorioCSV redefinem esse método, e o programa chama exportar() sem saber o tipo do objeto. O conceito é o de
- encapsulamento, pois os dados internos ficam protegidos. :: O enunciado não trata de proteção de dados.
- recursão, pois o método chama a si mesmo. :: Nenhum método chama a si mesmo.
- composição, pois um objeto é formado por outros objetos. :: Há herança e redefinição de método.
- sobrecarga, pois há métodos com parâmetros diferentes. :: Os parâmetros são os mesmos.
+ polimorfismo, pois a mesma chamada tem respostas diferentes. :: Cada classe responde à sua maneira.
E: Mesma mensagem, comportamentos diferentes.

Q: O resultado de [x ** 2 for x in range(6) if x % 2 == 0] é
- [0, 2, 4] :: Faltou elevar ao quadrado.
- [0, 4, 16, 36] :: range(6) não inclui o 6.
- [4, 16] :: O zero é par.
+ [0, 4, 16] :: Os pares de 0 a 5 são 0, 2 e 4.
- [1, 9, 25] :: São os quadrados dos ímpares.
E: range(n) vai de 0 a n - 1.

Q: Sobre Python, avalie as afirmativas a seguir.\nI. Tuplas podem ser chaves de dicionário, se seus elementos forem imutáveis.\nII. O bloco with garante o fechamento do arquivo mesmo em caso de exceção.\nIII. except Exception: pass é uma boa prática, pois evita que o programa pare.\nEstá correto o que se afirma em
- I, apenas. :: A II também é verdadeira.
- III, apenas. :: Esconde o erro e dificulta a correção.
+ I e II, apenas. :: Chave precisa ser imutável, e with cuida do fechamento.
- I e III, apenas. :: A III é falsa.
- II e III, apenas. :: A III é falsa.
E: Erro silencioso vira dado errado.

## Flashcards
F: b = a copia a lista?
V: Não. Os dois nomes apontam para o mesmo objeto.
F: Para que serve yield?
V: Criar um gerador, que entrega um valor por vez.
F: else e finally no try?
V: else: sem exceção. finally: sempre.
F: Herança ou composição?
V: “É um”; “tem um”.
