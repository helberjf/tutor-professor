# 05. Testes de hipóteses paramétricos e não paramétricos
@ Testes de hipóteses paramétricos e não paramétricos; p-valor, erros tipos I e II, significância e poder.

## A lógica do teste
H0 é a hipótese de referência e contém a igualdade ("não há efeito"). H1 é o que se quer evidenciar. O teste mede o quanto os dados são incompatíveis com H0.

• Rejeitar H0: há evidência a favor de H1, ao nível adotado.
• Não rejeitar H0: faltou evidência. Não prova que H0 é verdadeira.

Teste bilateral: H1 com "diferente". Unilateral: H1 com "maior" ou "menor". O sentido é definido antes de ver os dados.

## p-valor
É a probabilidade, supondo H0 verdadeira, de obter um resultado tão ou mais extremo que o observado. Rejeita-se H0 quando p-valor ≤ α.

O p-valor não é:
• a probabilidade de H0 ser verdadeira;
• a probabilidade de o resultado ser obra do acaso;
• o tamanho do efeito.

Ligação com o intervalo: no teste bilateral a 5%, rejeita-se H0: μ = μ0 quando μ0 está fora do intervalo de 95%.

## Erros e poder
• Erro tipo I: rejeitar H0 verdadeira (falso alarme). Probabilidade α.
• Erro tipo II: não rejeitar H0 falsa (deixar passar). Probabilidade β.
• Poder: 1 − β, a chance de detectar um efeito que existe.

Com n fixo, reduzir α aumenta β. O poder cresce com n, com o tamanho do efeito, com α maior e com menor variabilidade.

## Como calcular o erro tipo II
1. Ache o ponto de corte da média amostral usando μ de H0 e α.
2. Troque μ pelo valor verdadeiro informado.
3. Calcule a probabilidade de a média cair na região de não rejeição.

Exemplo: H0: μ = 50, H1: μ > 50, erro padrão 2 e corte em 53,3. Se μ = 54, β = P(Z < (53,3 − 54)/2) = P(Z < −0,35) ≈ 0,36. O poder é 0,64.

## Qual teste usar
• Uma média, σ conhecido: z = (x̄ − μ0)/(σ/√n). σ desconhecido: t com n − 1 graus.
• Duas médias independentes: t para amostras independentes (Welch, se as variâncias diferem). Não paramétrico: Mann-Whitney.
• Antes e depois nos mesmos indivíduos: t pareado. Não paramétrico: Wilcoxon de postos sinalizados.
• Três ou mais médias: ANOVA (estatística F). Não paramétrico: Kruskal-Wallis.
• Duas variáveis categóricas: qui-quadrado de independência, com (linhas − 1)(colunas − 1) graus.
• Antes e depois com resposta sim ou não nos mesmos indivíduos: McNemar.
• Aderência a uma distribuição: qui-quadrado ou Kolmogorov-Smirnov. Normalidade: Shapiro-Wilk.

Testes não paramétricos não exigem normalidade, mas exigem independência. Quando a normalidade vale, costumam ter um pouco menos de poder.

## Qui-quadrado passo a passo
1. Esperado de cada célula = total da linha × total da coluna / total geral.
2. Some (observado − esperado)² / esperado em todas as células.
3. Compare com o valor crítico. A regra prática pede esperados de pelo menos 5.

## Dois cuidados
Significância não é relevância. Com amostra enorme, uma diferença irrisória tem p-valor minúsculo. Relate o tamanho do efeito e o intervalo.

Muitos testes geram falsos positivos. Com 20 testes independentes a 5% e todas as H0 verdadeiras, a chance de ao menos um falso alarme é 1 − 0,95^20 ≈ 64%. Bonferroni usa α/m em cada teste.

## Questões
Q: Um estudo testou se uma nova regra de comunicação reduziu o tempo médio de resposta das instituições. O teste resultou em p-valor de 0,03, com nível de significância de 5% fixado antes da coleta. Na minuta do relatório, cinco frases foram sugeridas para explicar esse valor. A única correta é:
- a probabilidade de a regra não ter efeito é de 3%. :: Atribui probabilidade a H0, o que o p-valor não faz.
- a probabilidade de a regra ter funcionado é de 97%. :: É o complemento da leitura errada anterior.
- a regra reduziu o tempo médio de resposta em 3%. :: Confunde p-valor com tamanho do efeito.
+ se a regra não tivesse efeito, um resultado ao menos tão extremo ocorreria em 3% das amostras. :: É a definição: probabilidade dos dados, supondo H0.
- se o estudo for repetido, há 3% de chance de não rejeitar a hipótese nula. :: Essa chance depende do poder, e não do p-valor.
E: O p-valor parte de H0 verdadeira e fala dos dados. Nunca fala da probabilidade de H0.

Q: Um sistema testa, para cada instituição, a hipótese nula “a instituição opera em conformidade” contra a alternativa “há irregularidade”. Rejeitar a hipótese nula abre uma inspeção. A direção pede para reduzir as inspeções abertas em instituições conformes, sem alterar o tamanho das amostras. O ajuste e sua consequência são:
+ reduzir o nível de significância, com aumento da chance de deixar irregularidades passarem. :: Inspecionar instituição conforme é erro tipo I. Com n fixo, reduzir α aumenta β.
- reduzir o nível de significância, com redução simultânea dos dois tipos de erro. :: Os dois só caem juntos com mais dados ou menor variabilidade.
- aumentar o nível de significância, com aumento da chance de deixar irregularidades passarem. :: Aumentar α abre mais inspeções indevidas e reduz β.
- aumentar o poder do teste, com redução do erro tipo I. :: Poder trata das irregularidades detectadas, e não das conformes.
- reduzir o poder do teste, com aumento do nível de significância. :: Com n fixo, um α maior aumenta o poder.
E: Primeiro traduza os erros para o contexto. Tipo I é o falso alarme e tipo II é a irregularidade que passou.

Q: O tempo médio histórico de um processo é de 30 dias, com desvio padrão conhecido de 6 dias. Após uma mudança, uma amostra aleatória de 64 processos teve média de 31,5 dias. Testa-se H0: μ = 30 contra H1: μ ≠ 30. São dados os quantis bilaterais 1,96 (5%) e 2,576 (1%). A conclusão correta é
- não rejeitar H0 nem a 5% nem a 1%, pois z = 0,25. :: Divide 1,5 por σ = 6, sem usar o erro padrão.
- rejeitar H0 a 5% e a 1%, pois z = 16. :: Multiplicou 1,5/6 por 64, e não por √64.
- rejeitar H0 a 1%, mas não a 5%. :: Impossível: quem rejeita a 1% rejeita também a 5%.
- rejeitar H0 a 5% e concluir que a média atual é 31,5 dias. :: A rejeição mostra diferença de 30, mas 31,5 é só a estimativa.
+ rejeitar H0 a 5%, mas não a 1%, pois z = 2. :: Erro padrão 6/8 = 0,75 e z = 1,5/0,75 = 2.
E: Compare |z| com cada quantil: 2 está entre 1,96 e 2,576.

Q: Um órgão mediu o tempo de análise de 12 servidores antes e depois de um treinamento. As diferenças individuais são assimétricas e há dois valores muito extremos, o que torna inadequada a suposição de normalidade em amostra tão pequena. O teste mais apropriado para avaliar mudança na posição central é o de
- Mann-Whitney, por comparar dois conjuntos de medidas sem supor normalidade. :: Exige amostras independentes, e aqui são os mesmos servidores.
- t de Student para amostras independentes. :: Ignora o pareamento e depende de normalidade em amostra pequena.
+ Wilcoxon de postos sinalizados. :: É a alternativa não paramétrica para medidas pareadas.
- Kruskal-Wallis, por não supor normalidade. :: Compara três ou mais grupos independentes.
- qui-quadrado de independência. :: Aplica-se a contagens de variáveis categóricas.
E: Duas perguntas decidem: as medidas são dos mesmos indivíduos? A normalidade é razoável?

Q: Em uma pesquisa com 200 clientes, avaliou-se se o uso de um canal digital depende da faixa etária. Entre 100 clientes jovens, 30 não usam e 70 usam. Entre 100 clientes idosos, 50 não usam e 50 usam. O valor crítico da qui-quadrado com 1 grau de liberdade, a 5%, é 3,84. A estatística do teste e a conclusão são:
- 4,17, com rejeição da independência. :: Somou só metade das células.
- 8,33, sem rejeição da independência. :: O valor está certo, mas supera 3,84 e leva à rejeição.
- 10,00, com rejeição da independência. :: Usou 40 como esperado nas quatro células.
+ 8,33, com rejeição da independência. :: Esperados 40 e 60 em cada linha: 100/40 + 100/60 + 100/40 + 100/60.
- 20,00, com rejeição da independência. :: É a diferença entre os percentuais, e não a estatística.
E: Sob independência, os dois grupos teriam a mesma proporção geral: 80/200 = 40% de não usuários.

Q: Com 3 milhões de registros, uma equipe comparou o valor médio das transações em dois aplicativos e obteve R$ 100,00 e R$ 100,04, com p-valor de 0,0001. O gerente quer anunciar que “a diferença entre os aplicativos é extremamente importante, como comprova o p-valor”. A avaliação adequada é que
- o anúncio está correto, pois quanto menor o p-valor, maior o efeito. :: O p-valor mistura efeito e tamanho da amostra.
- a diferença não é estatisticamente significativa, por ser de apenas R$ 0,04. :: O p-valor mostra que é significativa. O que falta é relevância.
- o teste é inválido, pois não se usam testes com mais de 30 observações. :: 30 é regra prática para aproximação normal, e não limite.
- o p-valor deveria ser multiplicado pelo número de registros. :: A correção múltipla usa o número de testes, e não o de registros.
+ a diferença é detectável, mas sua relevância deve ser julgada pelo tamanho do efeito. :: Amostras enormes detectam diferenças irrisórias.
E: Significância responde “existe diferença?”. Relevância responde “ela importa?”.

Q: Uma equipe testou 20 indicadores, de forma independente, para verificar se cada um difere entre dois grupos, com 5% de significância em cada teste. Um deles foi significativo, e o relatório destacou esse achado. Supondo que não exista diferença em nenhum indicador, a chance de ao menos um resultado significativo e a correção de Bonferroni para manter o nível global em até 5% são, respectivamente,
- 5% e nível de 0,05 por teste. :: 5% é a chance em um único teste.
- 100% e nível de 0,0025 por teste. :: Soma 20 × 5%, conta que não vale para probabilidade da união.
+ cerca de 64% e nível de 0,0025 por teste. :: 1 − 0,95^20 ≈ 0,64 e 0,05/20 = 0,0025.
- cerca de 64% e nível de 1,00 por teste. :: Multiplicou α por 20 em vez de dividir.
- cerca de 36% e nível de 0,0025 por teste. :: 36% é a chance de nenhum falso positivo.
E: Quanto mais hipóteses testadas, mais provável um falso achado. Informe quantos testes foram feitos.

Q: Um teste A/B para uma mudança de tela terminou com p-valor de 0,20 e poder de 25% para detectar o efeito mínimo considerado relevante. A equipe concluiu: “ficou provado que a mudança não tem efeito”. A crítica correta é que
- o p-valor alto prova a hipótese nula, mas só quando supera 0,50. :: Nenhum p-valor prova a hipótese nula.
+ com poder baixo, a não rejeição é inconclusiva sobre a ausência de efeito. :: Havendo o efeito relevante, o teste falharia em 75% das vezes.
- o poder de 25% indica 25% de chance de a hipótese nula ser falsa. :: Poder supõe que o efeito existe. Não mede a chance de ele existir.
- o erro cometido, se houver, é do tipo I. :: Quem não rejeita só pode cometer erro tipo II.
- bastaria elevar o nível de confiança para 99% para obter conclusão. :: Isso reduziria ainda mais o poder.
E: Ausência de evidência não é evidência de ausência. O caminho é aumentar a amostra ou relatar o intervalo do efeito.

Q: O tempo médio de atendimento de um serviço é de 100 segundos, com desvio padrão conhecido de 20 segundos. Suspeita-se de que uma mudança no sistema tenha elevado essa média. Serão observados 100 atendimentos para testar H0: μ = 100 contra H1: μ > 100, com rejeição quando a média amostral superar 103,28 segundos, o que corresponde a 5% de significância.\nSe necessário, use P(Z > 0,36) = 0,36, P(Z > 1,64) = 0,05 e P(Z > 2) = 0,02.\nSe a média verdadeira tiver passado a 104 segundos, a probabilidade de o teste não detectar a mudança é, aproximadamente,
- 0,02. :: Mede a distância entre 104 e 100 em erros padrão e ignora o ponto de corte.
- 0,05. :: É a probabilidade do erro tipo I, calculada com média 100.
+ 0,36. :: O erro padrão é 2. P(média < 103,28) com μ = 104 é P(Z < −0,36).
- 0,64. :: É o poder do teste, a probabilidade de detectar a mudança.
- 0,95. :: É 1 − α, a probabilidade de não rejeitar H0 quando ela é verdadeira.
E: Erro tipo II é não rejeitar H0 falsa. Calcula-se a probabilidade da região de não rejeição usando a média verdadeira, e não a de H0. O poder é o complemento.

Q: Uma unidade adotou novo fluxo de trabalho e quer evidência de que o tempo médio de análise caiu abaixo dos 50 dias históricos. Uma amostra aleatória de 16 processos, de população normal com variância desconhecida, apresentou média de 46,6 dias e desvio padrão de 8 dias.\nValores de t com 5% em uma cauda: 1,753 (15 graus) e 1,746 (16 graus). Com 2,5% em uma cauda: 2,131 (15 graus). Na normal padrão, 1,645 deixa 5% em uma cauda.\nA estatística de teste, o valor crítico ao nível de 5% e a decisão são, respectivamente,
- −1,70; −1,645; rejeitar H0. :: Usa a normal com variância desconhecida e amostra pequena, o que inverte a decisão.
- −1,70; −2,131; não rejeitar H0. :: Usa o valor crítico de um teste bilateral, mas H1 aponta só para queda.
- −1,70; −1,746; não rejeitar H0. :: Usa 16 graus de liberdade, quando são n − 1 = 15.
+ −1,70; −1,753; não rejeitar H0. :: (46,6 − 50)/(8/4) = −1,70, que não ultrapassa −1,753.
- −6,80; −1,753; rejeitar H0. :: Divide o desvio padrão por n, e não por √n.
E: São três escolhas em sequência: distribuição (t, pois σ é desconhecido), graus de liberdade (n − 1) e lado da região crítica (dado por H1). Um erro em qualquer uma pode trocar a decisão.

Q: Para verificar se os incidentes operacionais se distribuem igualmente pelos cinco dias úteis, uma equipe classificou 250 ocorrências: 60 na segunda, 50 na terça, 40 na quarta, 45 na quinta e 55 na sexta. Aplicou-se o teste qui-quadrado de aderência, com 5% de significância. O valor crítico é 9,49 para 4 graus de liberdade e 11,07 para 5 graus.\nAvalie as afirmativas a seguir.\nI. A não rejeição de H0 comprova que os incidentes se distribuem igualmente na semana.\nII. A estatística do teste é 5,0, com 4 graus de liberdade, e não se rejeita H0.\nIII. Se as mesmas proporções fossem observadas em 2.500 ocorrências, a estatística seria 50,0.\nEstá correto o que se afirma em
- II, apenas. :: Descarta a III, verdadeira: com proporções fixas, a estatística cresce na proporção de n.
- I e II, apenas. :: A I é falsa: não rejeitar indica falta de evidência, e não prova de igualdade.
- I e III, apenas. :: Aceita a I, falsa, e rejeita a II, cujo cálculo está certo.
+ II e III, apenas. :: (100 + 0 + 100 + 25 + 25)/50 = 5,0, menor que 9,49, e dez vezes mais dados dão 50,0.
- I, II e III. :: Inclui a I, que trata não rejeição como prova de H0.
E: Na aderência com k categorias e sem parâmetros estimados, são k − 1 graus de liberdade. A mesma diferença proporcional pode não ser detectada em uma amostra pequena e ser em uma grande.

## Flashcards
F: Definição de p-valor em uma frase?
V: Probabilidade de um resultado tão ou mais extremo que o observado, supondo H0 verdadeira.
F: Erro tipo I e erro tipo II?
V: Tipo I: rejeitar H0 verdadeira (α). Tipo II: não rejeitar H0 falsa (β).
F: O que aumenta o poder?
V: Mais amostra, efeito maior, α maior e menor variabilidade.
F: Alternativa não paramétrica ao t pareado? E ao t independente?
V: Wilcoxon de postos sinalizados. Mann-Whitney.
F: Graus de liberdade do qui-quadrado de independência?
V: (linhas − 1) × (colunas − 1).
F: Correção de Bonferroni?
V: Usar α/m em cada um dos m testes.
