# 13. Noções de teoria de valores extremos
@ Noções de teoria de valores extremos: distribuições generalizadas de valores extremos e de Pareto, excessos acima de um limiar e escolha do limiar.

## Para que serve
Modelar a cauda: perdas raras e severas, em que a distribuição ajustada ao centro dos dados costuma errar. A normal subestima extremos em séries financeiras.

## Dois caminhos
1. Máximos por bloco: toma-se o maior valor de cada bloco, como o ano. Os máximos seguem, aproximadamente, a distribuição generalizada de valores extremos (GEV).
2. Excessos acima de um limiar (POT, peaks over threshold): usam-se todos os valores acima de u. Os excessos (x − u) seguem, aproximadamente, a distribuição generalizada de Pareto (GPD).

O segundo aproveita melhor os dados: um ano pode ter vários extremos, e o máximo por bloco guarda só um.

Regra: máximos → GEV. Excessos → GPD.

## O parâmetro de forma ξ
• ξ > 0: cauda pesada (Fréchet na GEV; tipo Pareto na GPD). Comum em perdas.
• ξ = 0: cauda leve (Gumbel na GEV; exponencial na GPD).
• ξ < 0: cauda com limite superior finito (Weibull invertida na GEV).

Na GPD com ξ > 0, a média só existe se ξ < 1, e a variância só se ξ < 1/2.

## Escolha do limiar
É um compromisso entre viés e variância:
• limiar baixo: muitos dados, mas alguns não são extremos, e a aproximação falha (viés);
• limiar alto: aproximação boa, mas poucos dados (variância).

Ferramentas:
• gráfico de vida residual média: excesso médio em função de u. Escolhe-se o menor u a partir do qual o gráfico fica aproximadamente linear;
• gráfico de estabilidade dos parâmetros: ξ estimado deve ficar estável acima de u.

Extremos em sequência (vários dias da mesma crise) violam a independência. Agrupam-se em episódios e usa-se o máximo de cada um.

## Nível e período de retorno
Nível de retorno de 100 anos: valor superado em um ano com probabilidade de 1%. Não significa "uma vez a cada 100 anos, com hora marcada". Em 10 anos independentes, a chance de ao menos uma superação é 1 − 0,99^10 ≈ 9,6%.

## Questões
Q: Uma equipe tem 15 anos de perdas operacionais diárias. O primeiro analista propõe ajustar um modelo à maior perda de cada ano. O segundo propõe usar todas as perdas acima de R$ 5 milhões e modelar quanto cada uma excede esse valor. As distribuições limite adequadas às propostas são, respectivamente,
- generalizada de Pareto e generalizada de valores extremos. :: Inverte as duas.
- normal e generalizada de Pareto. :: O teorema central do limite trata de médias, e não de máximos.
- generalizada de valores extremos e normal. :: Excessos acima de limiar alto não são simétricos.
+ generalizada de valores extremos e generalizada de Pareto. :: Máximos por bloco levam à GEV, e excessos levam à GPD.
- Poisson e exponencial, em qualquer caso. :: A exponencial é só o caso particular da GPD com ξ = 0.
E: Associe máximos de blocos a GEV e excessos sobre limiar a GPD.

Q: Ao modelar excessos de perda, a equipe precisa definir o limiar u. Com u baixo, há 900 excessos; com u alto, há 12. O gráfico de vida residual média torna-se aproximadamente linear a partir de um valor intermediário, com 140 excessos. A escolha adequada e sua justificativa são:
+ o valor intermediário, por equilibrar o viés do limiar baixo e a variância do limiar alto. :: É o menor limiar em que a aproximação parece razoável.
- o limiar baixo, pois mais dados reduzem viés e variância ao mesmo tempo. :: Incluir valores comuns aumenta o viés.
- o limiar alto, pois só os maiores valores importam, e a variância diminui com menos dados. :: Com 12 excessos, a variância aumenta.
- o limiar baixo, pois a linearidade do gráfico só é exigida nos máximos por bloco. :: O gráfico é ferramenta dos excessos sobre limiar.
- qualquer limiar, pois a distribuição generalizada de Pareto é exata para todo u. :: Ela é aproximação para u suficientemente alto.
E: O limiar é um compromisso. Verifique também se ξ fica estável para valores um pouco maiores de u.

Q: Dois riscos tiveram os excessos ajustados pela distribuição generalizada de Pareto. No risco R1, o parâmetro de forma estimado foi −0,2. No risco R2, foi 0,6. Supondo corretos os ajustes, é correto afirmar que
- R1 tem cauda mais pesada que R2, por ter parâmetro negativo. :: Valor negativo indica cauda limitada.
- R2 tem perda máxima finita, ao contrário de R1. :: Quem tem limite superior finito é R1.
- os dois têm média e variância finitas. :: Em R2 a variância é infinita, pois 0,6 supera 0,5.
- R2 tem média infinita, pois o parâmetro supera 0,5. :: A média só deixa de existir a partir de 1.
+ R1 tem limite superior finito, e R2 tem média finita, mas variância infinita. :: ξ < 0 limita a cauda. Com ξ entre 0,5 e 1, há média, mas não variância.
E: Quanto maior ξ, mais pesada a cauda e menos momentos existem. Desvio padrão amostral engana em casos como R2.

Q: Um relatório estima que certa perda diária máxima anual tem nível de retorno de 100 anos igual a R$ 80 milhões, com anos independentes. Um diretor afirma: “tivemos uma perda dessas no ano passado, então estamos protegidos por 99 anos”. A resposta correta é que
- o diretor está certo, pois o período de retorno é o intervalo fixo entre superações. :: É uma média de longo prazo, e não um intervalo fixo.
- a chance anual caiu para menos de 1%, mas não é nula. :: Com independência, a chance de cada ano não muda.
+ a chance continua em 1% ao ano, o que dá cerca de 9,6% em 10 anos. :: 1 − 0,99^10 ≈ 0,096.
- a chance continua em 1% ao ano, o que dá exatamente 10% em 10 anos. :: Somar probabilidades conta duas vezes os casos com mais de uma superação.
- a chance passou a 2% ao ano, pois houve ocorrência recente. :: O passado não altera a chance em anos independentes.
E: Período de retorno de 100 anos é outra forma de dizer probabilidade anual de 1%.

Q: As perdas acima do limiar de R$ 1 milhão ocorreram em grupos: cinco dias seguidos em uma crise, quatro em outra e poucos dias isolados. A equipe ajustou a distribuição generalizada de Pareto a todos os excessos como se fossem independentes. O problema e o tratamento usual são:
- os excessos têm média diferente de zero, e devem ser padronizados antes do ajuste. :: Excessos são positivos por definição, e isso não é falha.
+ há dependência entre extremos, e deve-se usar o máximo de cada episódio. :: O agrupamento em episódios aproxima as observações da independência.
- o limiar está alto demais, e deve ser reduzido até eliminar os grupos. :: Reduzir u inclui valores comuns e tende a aumentar os grupos.
- a distribuição correta seria a normal, por haver muitos dias seguidos. :: A sequência não altera a forma da cauda para normal.
- não há problema, pois o ajuste ignora a ordem dos dados. :: Ignorar a dependência subestima a incerteza das estimativas.
E: Dias seguidos da mesma crise repetem informação. Esse procedimento se chama declustering.

Q: Um modelo de risco supõe que as variações diárias de um ativo seguem distribuição normal, ajustada a dez anos de dados. O modelo descreve bem os dias comuns, mas as perdas acima de quatro desvios padrão ocorreram muito mais vezes do que o previsto. A leitura adequada e o caminho coerente com a teoria de valores extremos são:
- os dados extremos são erros, e devem ser removidos para melhorar o ajuste. :: São justamente os eventos de interesse.
- a média está mal estimada, e basta usar uma janela mais longa. :: O desvio está na cauda, e não na posição.
- a normal continua adequada, pois o ajuste no centro garante o da cauda. :: Bom ajuste central não informa sobre extremos.
+ a cauda é mais pesada que a da normal, e convém modelá-la separadamente. :: Excessos acima de limiar alto, com GPD, focam essa região.
- a distribuição é assimétrica, o que se corrige com o uso da mediana. :: Trocar a medida de posição não modela a cauda.
E: O centro tem muitos dados e domina o ajuste. A teoria de valores extremos deixa a cauda falar por si.

Q: As perdas operacionais diárias de um conjunto de instituições superam o limiar de R$ 5 milhões em 4% dos dias. Os excessos y acima do limiar, em R$ milhões, seguem uma distribuição generalizada de Pareto com P(Y > y) = (1 + ξ·y/β)^(−1/ξ), em que ξ = 0,5 e β = 2. A probabilidade de que a perda de um dia qualquer seja superior a R$ 9 milhões é
- 0,4%. :: Usa y = 9, e não o excesso de 4 acima do limiar.
+ 1,0%. :: O excesso é 4: (1 + 0,5·4/2)^(−2) = 0,25. Multiplicado por 4%, dá 1%.
- 2,0%. :: Usa expoente −1, em vez de −1/0,5 = −2.
- 4,0%. :: É a probabilidade de superar o limiar de 5, e não o valor de 9.
- 25,0%. :: É a probabilidade condicional, válida só para dias em que o limiar já foi superado.
E: A Pareto generalizada descreve o excesso, dado que o limiar foi ultrapassado. Para um dia qualquer, multiplica-se pela probabilidade de ultrapassar o limiar.

Q: Um grupo de trabalho estuda a modelagem de perdas extremas e resumiu, em três tópicos, os fundamentos que pretende adotar. Consideram-se anos independentes e com a mesma distribuição.\nAvalie as afirmativas a seguir e assinale (V) para a verdadeira e (F) para a falsa.\n( ) O método de máximos por bloco pode descartar perdas muito altas que não sejam a maior do seu bloco.\n( ) Um parâmetro de forma negativo indica cauda com limite superior finito.\n( ) O nível de retorno de 50 anos é superado, em cada ano, com probabilidade de 2%.\nAs afirmativas são, respectivamente,
+ V – V – V. :: As três são corretas: limite do método de blocos, sinal de ξ e definição do nível de retorno.
- V – V – F. :: A terceira é verdadeira: 1/50 = 2% ao ano.
- V – F – V. :: A segunda é verdadeira: ξ negativo impõe um máximo à distribuição.
- F – V – V. :: A primeira é verdadeira: guarda-se só o maior valor de cada bloco.
- F – F – V. :: Rejeita as duas primeiras, que são corretas.
E: O método de excessos aproveita todos os valores acima do limiar e contorna o descarte dos blocos. O período de retorno é o inverso da probabilidade anual de superação.

Q: O modelo ajustado às perdas anuais máximas de uma carteira indica nível de retorno de 20 anos igual a R$ 30 milhões. Para os excessos diários acima do limiar escolhido, o parâmetro de forma estimado foi 0,4. Supõem-se anos independentes, sem mudança na distribuição.\nAvalie as afirmativas a seguir.\nI. A probabilidade de haver ao menos um ano com perda máxima acima de R$ 30 milhões, em três anos, é de cerca de 14%.\nII. O nível de retorno de 50 anos é inferior a R$ 30 milhões, por se referir a um evento mais raro.\nIII. A distribuição dos excessos tem média e variância finitas, apesar da cauda pesada.\nEstá correto o que se afirma em
- I, apenas. :: Descarta a III, verdadeira: 0,4 é menor que 1 e menor que 1/2.
- III, apenas. :: Descarta a I, verdadeira: 1 − 0,95³ ≈ 14,3%.
- I e II, apenas. :: A II é falsa: evento mais raro corresponde a um valor maior, e não menor.
+ I e III, apenas. :: 1 − 0,95³ ≈ 14,3%, e com ξ = 0,4 existem média e variância.
- I, II e III. :: Inclui a II, que inverte a relação entre raridade e tamanho da perda.
E: Nível de retorno cresce com o período de retorno. Na Pareto generalizada, a média existe se ξ < 1, e a variância, se ξ < 1/2.

## Flashcards
F: Máximos por bloco e excessos: quais distribuições?
V: GEV para máximos. GPD para excessos acima do limiar.
F: ξ positivo, zero e negativo?
V: Cauda pesada, cauda leve e cauda com limite finito.
F: Limiar baixo ou alto: qual traz viés?
V: Baixo traz viés. Alto traz variância.
F: Na GPD com ξ > 0, quando existem média e variância?
V: Média se ξ < 1. Variância se ξ < 1/2.
F: Nível de retorno de 100 anos quer dizer?
V: Valor superado com probabilidade de 1% em cada ano.
