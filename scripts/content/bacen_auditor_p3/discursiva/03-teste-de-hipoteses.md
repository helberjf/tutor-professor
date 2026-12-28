# 03. Proposta 2: experimento e teste de hipóteses
@ 4 e 8 Inferência, testes de hipóteses e avaliação de intervenções.

## Proposta
Escreva até 30 linhas, à mão, antes de abrir a resposta.

Para reduzir golpes, um banco testou uma mensagem de alerta antes de transferências a novos destinatários. Por sorteio, 4.000 clientes receberam o alerta, e 4.000 não receberam. Em três meses, houve golpe em 150 clientes do primeiro grupo e em 200 do segundo. O erro-padrão da diferença, sob a hipótese nula, é de 0,46 ponto percentual.

a) Formule as hipóteses, calcule a estatística do teste e decida, a 5%, em teste bilateral (valor crítico de 1,96). (8 pontos)

b) Diferencie significância estatística e relevância prática, com os números do caso. (6 pontos)

c) Explique o papel do sorteio e cite uma limitação para estender o resultado a todo o país. (6 pontos)

## Resposta modelo
a) Sejam p1 a proporção de vítimas com alerta e p2 a proporção sem alerta. As hipóteses são H0: p1 = p2 e H1: p1 diferente de p2. As proporções da amostra são 150 / 4.000 = 3,75% e 200 / 4.000 = 5,00%, com diferença de -1,25 ponto percentual. A estatística é z = -1,25 / 0,46 = -2,72. Como o módulo de z supera 1,96, rejeita-se H0 a 5%. Há evidência de que o alerta reduziu a proporção de golpes.

b) A significância estatística indica que a diferença dificilmente seria explicada só pelo acaso, se não houvesse efeito. Não mede o tamanho do efeito. A relevância prática avalia se o efeito compensa o custo e o incômodo. No caso, a redução foi de 1,25 ponto, ou 25% em termos relativos (1,25 / 5,00). Isso equivale a evitar cerca de 1 golpe a cada 80 clientes alertados (1 / 0,0125). Para decidir, o banco deve comparar o valor desses golpes com o custo da medida.

c) O sorteio tende a equilibrar os grupos em características observadas e não observadas, como idade e experiência digital. Assim, a diferença pode ser atribuída ao alerta, e não ao perfil dos clientes. Isso é a validade interna. A extensão a todo o país depende da validade externa. Se os clientes desse banco forem, por exemplo, mais jovens ou mais urbanos que a população, o efeito pode ser diferente. Além disso, três meses não mostram se o cliente passa a ignorar o alerta com o tempo. Recomenda-se repetir o teste em outros públicos e acompanhar por prazo maior.

## Grade de correção
Sugestão de grade, feita para estudo. A banca publica a sua própria.

• a) Hipóteses (2). Proporções e diferença (2). z próximo de -2,7 (2). Decisão ligada ao caso (2).
• b) Conceito de significância (2). Conceito de relevância (2). Uso dos números (2).
• c) Papel do sorteio (3). Limitação concreta (3).

Erros que custam pontos: escrever “aceita-se H1 com 95% de certeza”, dizer que o p-valor é a chance de H0 ser verdadeira e citar limitação genérica, como “a amostra é pequena”.

## Questões
Q: Com os dados do caso, a redução relativa e a redução absoluta de golpes são, respectivamente,
- 1,25% e 25 pontos percentuais. :: As medidas estão trocadas.
+ 25% e 1,25 ponto percentual. :: 1,25 / 5,00 = 25%, e 5,00 - 3,75 = 1,25.
- 33% e 1,25 ponto percentual. :: 33% resulta de dividir por 3,75.
- 25% e 50 pontos percentuais. :: 50 é a diferença no número de casos.
- 75% e 3,75 pontos percentuais. :: 75% é a razão entre as proporções.
E: Relativa: sobre a base. Absoluta: diferença simples.

Q: Entre as frases a seguir, a que interpreta corretamente a rejeição de H0 a 5% é
- “há 95% de chance de o alerta funcionar com os clientes”. :: O teste não dá essa probabilidade.
- “há 5% de chance de H0 ser verdadeira”. :: Confunde o nível com a probabilidade de H0.
- “está provado que o alerta sempre reduz golpes”. :: Teste não é prova absoluta.
+ “a diferença seria rara se o alerta não tivesse efeito”. :: Descreve o raciocínio do teste.
- “o efeito do alerta é grande, pois foi significativo”. :: Significância não mede tamanho.
E: O teste supõe H0 e pergunta se os dados seriam estranhos.

Q: Se o banco tivesse oferecido o alerta só a quem o pediu, o problema para a conclusão seria
+ o viés de seleção, pois quem pede pode ser mais cuidadoso. :: A diferença poderia vir do perfil.
- a falta de estatística para comparar proporções. :: O cálculo continuaria possível.
- o excesso de sorteios feitos entre todos os clientes do banco. :: Não haveria sorteio.
- a perda do nível de significância escolhido. :: O nível é definido pelo analista.
- a impossibilidade de contar os golpes ocorridos. :: A contagem não depende da escolha.
E: Quem escolhe participar pode já ser diferente.

Q: O número de clientes que precisam receber o alerta para evitar um golpe, no caso, é de cerca de
- 4. :: Usou 1 / 0,25, a redução relativa.
- 20. :: Usou 1 / 0,05, a taxa sem alerta.
- 27. :: Usou 1 / 0,0375, a taxa com alerta.
- 50. :: É a diferença no número de casos.
+ 80. :: 1 / 0,0125 = 80.
E: Um dividido pela redução absoluta.

Q: Um candidato escreveu, no item c): “a limitação é que a amostra é pequena”. Com 8.000 clientes e resultado significativo, a crítica é que essa limitação
- é a principal, pois amostras devem ter 1 milhão. :: Não há esse mínimo.
- é correta, pois a decisão foi de não rejeitar H0. :: H0 foi rejeitada.
+ é fraca, pois o ponto relevante é a representatividade. :: O tamanho bastou, mas o público pode ser diferente.
- é correta, pois o sorteio exige amostras maiores. :: O sorteio não impõe esse tamanho.
- é irrelevante, pois todo teste vale para o país. :: A extensão depende do público estudado.
E: Limitação boa é específica do caso.

Q: Uma nova análise testou o efeito em 20 subgrupos e achou um com p-valor de 0,04. A leitura adequada é que
- o efeito está provado nesse subgrupo do estudo. :: Com muitos testes, algum dá significativo por acaso.
- os outros 19 subgrupos devem ser retirados do relatório. :: Omitir esconde o problema.
- o nível de 5% vale para o conjunto dos 20 testes. :: O risco do conjunto é bem maior.
+ é preciso corrigir por testes múltiplos ou confirmar. :: O esperado é 1 falso em 20, em média.
- o p-valor deve ser multiplicado pelo tamanho da amostra. :: Não existe essa correção.
E: Bonferroni: 0,05 / 20 = 0,0025.

## Flashcards
F: Validade interna ou externa?
V: Interna: a causa é o tratamento. Externa: vale para outros públicos.
F: Para que serve o sorteio?
V: Equilibrar os grupos, inclusive no que não se observa.
F: Número necessário para evitar um caso?
V: 1 dividido pela redução absoluta.
F: Significância ou relevância?
V: Improvável por acaso; grande o bastante para importar.
