# 08. Projetos, processos e planejamento estratégico
@ 8 Métodos, Técnicas e Ferramentas de Gestão de Projetos e Gerenciamento de Processos; Planejamento Estratégico e Monitoramento de Indicadores.

## Projetos
Projeto é temporário e gera algo único. Processo é contínuo e repetitivo.

• EAP: divide o escopo em entregas menores.
• Caminho crítico: a sequência mais longa de atividades. Define a duração mínima. Atraso nele atrasa o projeto. A folga é zero.
• Valor agregado: compare VP (planejado), VA (agregado) e CR (custo real). IDC = VA / CR. IDP = VA / VP. Abaixo de 1 é ruim.
• Preditivo: escopo estável. Ágil: entregas curtas e ajuste frequente. Híbrido: combina os dois.

Scrum: Product Owner ordena o backlog. Scrum Master cuida do método. Desenvolvedores entregam o incremento. Kanban limita o trabalho em andamento.

## Processos (BPM)
Ciclo: planejar, analisar (as-is), desenhar (to-be), implantar, monitorar e refinar.

BPMN:
• círculo: evento;
• retângulo de cantos arredondados: tarefa;
• losango: decisão (gateway).

Gateway exclusivo (XOR): um só caminho. Paralelo (AND): todos. Inclusivo (OR): um ou mais.

## Estratégia
• Missão: por que existimos. Visão: aonde queremos chegar. Valores: como agimos.
• SWOT: forças e fraquezas são internas. Oportunidades e ameaças são externas.
• BSC: perspectivas financeira, clientes, processos internos, aprendizado e crescimento. No setor público, a sociedade costuma vir no topo.
• OKR: objetivo qualitativo com resultados-chave mensuráveis.
• PDCA: planejar, fazer, verificar e agir.

Indicador de tendência (leading) antecipa. Indicador de resultado (lagging) confirma depois.

## Questões
Q: Um projeto tem as atividades: A (4 dias); B (6 dias), depois de A; C (3 dias), depois de A; D (5 dias), depois de C; E (2 dias), depois de B e de D. A duração do projeto e a folga da atividade B são, respectivamente,
- 14 dias e zero. :: B não está no caminho crítico.
- 12 dias e zero. :: 12 é a duração do caminho mais curto.
- 20 dias e 2 dias. :: 20 é a soma de todas as atividades, sem considerar o paralelismo.
- 12 dias e 2 dias. :: A duração é a do caminho mais longo.
+ 14 dias e 2 dias. :: A-C-D-E soma 14, e A-B-E soma 12. B pode atrasar 2 dias.
E: Some cada caminho. O mais longo é o crítico, e a diferença dá a folga.

Q: Na metade de um projeto, apurou-se: valor planejado de R$ 100 mil, valor agregado de R$ 80 mil e custo real de R$ 100 mil. A situação do projeto é
- no prazo, mas com custo abaixo do previsto para a entrega. :: Os dois índices estão abaixo de 1.
+ atraso e custo acima do previsto para o que foi entregue. :: IDP = 0,8 e IDC = 0,8, ambos abaixo de 1.
- atraso, mas com custo dentro do previsto para a entrega. :: Gastaram-se 100 para entregar o equivalente a 80.
- no prazo e no custo, pois o gasto é igual ao planejado. :: Compara o custo real com o planejado e ignora o que foi entregue.
- adiantado, mas com custo acima do previsto para a entrega. :: O valor agregado é menor que o planejado.
E: O valor agregado vem primeiro nas duas contas. Abaixo de 1, há problema.

Q: Em um fluxo BPMN, depois do cálculo da pontuação, o pedido segue para “aprovar” ou para “analisar manualmente”, nunca para os dois. Em outro ponto, o sistema deve registrar o contrato e avisar o cliente ao mesmo tempo. Os elementos adequados são, respectivamente, gateway
+ exclusivo e gateway paralelo. :: Um só caminho no primeiro. Todos os caminhos no segundo.
- exclusivo e gateway inclusivo. :: O inclusivo poderia ativar apenas um dos dois ramos.
- inclusivo e gateway paralelo. :: O inclusivo permitiria seguir os dois caminhos.
- paralelo e gateway paralelo. :: O primeiro ponto exige escolha.
- paralelo e gateway exclusivo. :: Os elementos estão trocados.
E: XOR escolhe um. AND segue todos. OR segue um ou mais.

Q: Na análise SWOT de uma autarquia, “equipe com alta qualificação em dados” e “avanço de golpes digitais no país” são, respectivamente,
- fraqueza e ameaça. :: Qualificação alta é favorável.
- oportunidade e fraqueza. :: Equipe é fator interno, e golpes são fator externo.
+ força e ameaça. :: A equipe é interna e favorável. Os golpes são externos e desfavoráveis.
- oportunidade e ameaça. :: A equipe é interna, portanto não é oportunidade.
- força e fraqueza. :: O avanço dos golpes não é característica da autarquia.
E: Pergunte se é interno ou externo. Depois, se ajuda ou atrapalha.

Q: O enunciado “Ser reconhecida, até 2030, como referência internacional em supervisão orientada a dados”, no planejamento de uma instituição, representa a sua
- política. :: A política orienta a conduta e as decisões.
- missão. :: A missão explica a razão de existir, sem prazo.
- cadeia de valor. :: Ela mostra os processos que geram valor.
- meta operacional. :: Faltam indicador e valor mensurável.
+ visão. :: Descreve o futuro desejado, com horizonte de tempo.
E: Missão é presente e permanente. Visão é futuro.

Q: Uma equipe Scrum tem muitas tarefas iniciadas e poucas concluídas. O gerente pede que todos iniciem ainda mais itens. A prática que trata diretamente o problema é
- aumentar o tamanho das sprints até que todas as tarefas terminem. :: Adia o retorno e mantém o excesso de itens abertos.
- transferir ao Scrum Master a ordenação do backlog do produto. :: Essa responsabilidade é do Product Owner.
- distribuir a cada pessoa o dobro de tarefas simultâneas. :: Agrava o problema.
+ limitar o trabalho em andamento e concluir o que foi iniciado. :: Reduz filas e trocas de contexto, ideia central do Kanban.
- eliminar as reuniões de revisão para sobrar tempo de execução. :: Retira a oportunidade de ajuste.
E: Pare de começar e comece a terminar.

Q: Para reduzir a inadimplência no próximo semestre, um gestor acompanha a taxa de inadimplência do mês e o percentual de clientes que já usam mais de 80% do limite. Quanto à função, esses indicadores são, respectivamente, de
- resultado e de resultado. :: O uso alto do limite sinaliza o problema antes que ocorra.
+ resultado e de tendência. :: O primeiro confirma o que ocorreu. O segundo antecipa.
- tendência e de resultado. :: Os conceitos estão trocados.
- processo e de insumo. :: Os indicadores não medem etapas internas nem recursos.
- eficiência e de economicidade. :: Nenhum relaciona produto e recurso ou custo de aquisição.
E: Leading avisa antes. Lagging conta o que já aconteceu.

Q: Sobre gestão de projetos, processos e estratégia, avalie as afirmativas a seguir.\nI. O projeto é temporário e produz resultado único, enquanto o processo é contínuo e repetitivo.\nII. Os resultados-chave de um OKR devem ser descritos sem números, para não limitar a equipe.\nIII. No desenho to-be, registra-se o processo como ele funciona hoje.\nEstá correto o que se afirma em
+ I, apenas. :: É a distinção clássica entre os dois conceitos.
- II, apenas. :: Resultados-chave são mensuráveis.
- I e II, apenas. :: A II é falsa.
- I e III, apenas. :: O processo atual é o as-is.
- II e III, apenas. :: As duas são falsas.
E: As-is: como é. To-be: como será.

## Flashcards
F: O que é o caminho crítico?
V: A sequência mais longa de atividades. Define a duração, e a folga é zero.
F: IDC e IDP?
V: IDC = VA / CR (custo). IDP = VA / VP (prazo). Abaixo de 1 é ruim.
F: Gateways XOR, AND e OR?
V: Um caminho; todos; um ou mais.
F: O que é interno na SWOT?
V: Forças e fraquezas.
F: Leading ou lagging?
V: Antecipa; confirma depois.
