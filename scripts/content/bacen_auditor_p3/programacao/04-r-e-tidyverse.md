# 04. R e tidyverse
@ 2 R: tidyverse (dplyr, tidyr, readr, purrr), data.table, ggplot2, Shiny, caret, tidymodels, forecast, survival e mlr3.

## dplyr e tidyr
• filter: linhas. select: colunas. mutate: cria coluna. arrange: ordena. summarise com group_by: resume.
• left_join, inner_join, anti_join (sem par).
• pivot_longer: largo para longo. pivot_wider: longo para largo.

```r
op |>
  filter(ano == 2026) |>
  group_by(inst) |>
  summarise(total = sum(valor, na.rm = TRUE))
```

## Particularidades do R
• O índice começa em 1.
• NA se espalha: sum(c(1, NA)) dá NA. Use na.rm = TRUE.
• <- atribui. == compara. %in% testa se pertence.
• c(1, "a") vira texto.

data.table usa DT[i, j, by]: linhas, cálculo, grupo.

## Pacotes por tarefa
• readr: ler. purrr: aplicar função a listas. ggplot2: gráficos em camadas. Shiny: aplicação web.
• caret, tidymodels e mlr3: aprendizado de máquina.
• forecast: séries temporais. survival: tempo até o evento.

## Questões
Q: Considere o código em R a seguir.\nx <- c(10, NA, 30)\nmean(x)\nPara obter 20, deve-se usar
- mean(is.na(x)) :: Dá a proporção de ausentes.
- mean(x == NA) :: Comparar com NA dá NA.
+ mean(x, na.rm = TRUE) :: Remove o ausente antes do cálculo.
- mean(x[2]) :: Usa só o valor ausente.
- mean(x, na.rm = FALSE) :: É o padrão, e o resultado é NA.
E: NA contamina a conta, a menos que seja removido.

Q: Para calcular, com dplyr, o valor total por instituição, só de 2026, a sequência correta é
- group_by, select e arrange. :: Não filtra o ano nem soma.
+ filter, group_by e summarise. :: Escolhe as linhas, agrupa e resume.
- select, arrange e mutate. :: Escolhe colunas, ordena e cria coluna.
- mutate, filter e select. :: Não resume por grupo.
- summarise, group_by e filter. :: Resumir antes perde o ano e a instituição.
E: Filtre cedo, agrupe, resuma.

Q: Em ggplot2, a função aes() serve para
- gravar o gráfico em um arquivo de imagem. :: Isso é papel de ggsave().
- dividir o gráfico em painéis por categoria. :: Isso é papel das funções facet.
- definir a fonte e o fundo do gráfico. :: Isso é papel de theme().
+ ligar variáveis dos dados a elementos visuais. :: Define eixo, cor, tamanho e forma.
- escolher o tipo de gráfico, como barras ou linhas. :: Isso é papel das funções geom.
E: Dados, estética, geometria: as três partes básicas.

Q: Uma equipe quer estimar o tempo até o primeiro atraso de um cliente, com clientes que ainda não atrasaram ao fim do estudo. O pacote do R voltado para isso é o
- forecast, que ajusta modelos de séries temporais. :: Prevê valores de uma série, e não tempo até evento.
- purrr, que aplica funções a listas. :: É apoio à programação funcional.
- readr, que importa arquivos de texto. :: Serve à leitura de dados.
- shiny, que cria aplicações web interativas. :: Serve à apresentação.
+ survival, que trata observações censuradas. :: Quem não teve o evento entra como censurado.
E: Tempo até o evento com censura: análise de sobrevivência.

Q: Em data.table, a expressão DT[ano == 2026, sum(valor), by = inst] realiza, respectivamente,
- junção, soma e exclusão de colunas. :: Não há junção nem exclusão.
- agrupamento, filtro de linhas e soma. :: O agrupamento fica no terceiro lugar.
+ filtro de linhas, soma e agrupamento. :: Segue a forma DT[i, j, by].
- soma, agrupamento e filtro de linhas. :: A soma fica no segundo lugar.
- seleção de colunas, filtro e ordenação. :: O primeiro lugar trata das linhas.
E: Quais linhas, o que calcular, por qual grupo.

Q: Considere o código em R a seguir.\nv <- c(5, 8, 12)\nv[1]\nO resultado e a diferença em relação ao Python são
+ 5, pois em R o primeiro elemento tem índice 1. :: Em Python, v[1] seria 8.
- 5, pois em R o índice 1 indica a última posição. :: O índice 1 é o primeiro elemento.
- 12, pois em R a contagem começa pelo fim. :: A contagem começa pelo início.
- 8, pois em R o primeiro elemento tem índice 0. :: R conta a partir de 1.
- um erro, pois em R vetores não aceitam índices. :: Vetores aceitam índices.
E: R começa em 1. Python começa em 0.

Q: A tabela todos tem todos os clientes, e a tabela resp, os que responderam à pesquisa. Para listar os clientes que não responderam, usa-se
- left_join(todos, resp, by = "id") :: Mantém todos os clientes.
+ anti_join(todos, resp, by = "id") :: Mantém as linhas de todos sem par em resp.
- full_join(todos, resp, by = "id") :: Mantém todas as linhas das duas tabelas.
- inner_join(todos, resp, by = "id") :: Mantém só os que responderam.
- semi_join(todos, resp, by = "id") :: Mantém as linhas de todos com par em resp.
E: anti: sem par. semi: com par, sem trazer as colunas da outra tabela.

Q: Sobre R e Python, avalie as afirmativas a seguir.\nI. O R foi criado com foco em estatística, e o Python, como linguagem de uso geral.\nII. O Shiny permite criar aplicações web interativas com R.\nIII. O pacote readr é voltado ao treinamento de modelos preditivos.\nEstá correto o que se afirma em
- I, apenas. :: A II também é verdadeira.
- III, apenas. :: readr lê arquivos de texto.
+ I e II, apenas. :: Origem das linguagens e uso do Shiny.
- I e III, apenas. :: A III é falsa.
- II e III, apenas. :: A III é falsa.
E: Para modelos em R: caret, tidymodels e mlr3.

## Flashcards
F: filter ou select?
V: filter escolhe linhas. select escolhe colunas.
F: Como ignorar NA em uma soma?
V: na.rm = TRUE.
F: Forma do data.table?
V: DT[i, j, by]: linhas, cálculo, grupo.
F: anti_join faz o quê?
V: Devolve as linhas da esquerda sem par na direita.
