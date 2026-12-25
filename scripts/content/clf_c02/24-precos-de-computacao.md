# 24. Modelos de preço de computação

## Mapa da aula
Escolher o modelo de compra é um tema certo na prova. Você verá:
• sob demanda;
• Savings Plans;
• instâncias reservadas;
• instâncias spot;
• opções dedicadas e reserva de capacidade;
• como decidir pelo enunciado.

## Como a AWS cobra
Três ideias explicam a maior parte dos preços:
• pague pelo que usar, sem contrato longo;
• pague menos quando assume um compromisso;
• pague menos por unidade quando usa mais, em alguns serviços.

Em computação, você paga pelo tempo e pelo tamanho. Muitas instâncias são cobradas por segundo, com mínimo de 60 segundos.

## Sob demanda (On-Demand)
Você paga pelo uso, sem compromisso.

Use quando:
• a carga é curta ou imprevisível;
• o sistema não pode ser interrompido;
• você está testando.

É a opção mais flexível e, em geral, a de maior preço por hora.

## Savings Plans
Você se compromete a gastar um valor por hora durante 1 ou 3 anos e recebe desconto.

Tipos principais:
• Compute Savings Plans: até 66% de desconto. Valem para EC2, Fargate e Lambda, em qualquer Região, família e tamanho.
• EC2 Instance Savings Plans: até 72%. Valem para uma família de instância em uma Região.
• Também há planos para SageMaker AI e para bancos de dados.

Palavras-chave: "compromisso de gasto por hora", "flexibilidade", "inclui Lambda e Fargate".

## Instâncias reservadas
Você se compromete com uma configuração por 1 ou 3 anos.

• Standard: até 72% de desconto. Pode ser vendida no Reserved Instance Marketplace.
• Convertible: até 66%. Pode ser trocada por outra configuração.

Formas de pagamento: tudo adiantado, parte adiantada ou nada adiantado. Quanto mais se paga antes, maior o desconto.

Outros serviços também têm reservas, como Amazon RDS, Amazon Redshift e Amazon ElastiCache.

## Instâncias spot
Usam capacidade ociosa da AWS, com até 90% de desconto. A AWS pode retomar a instância, com aviso de 2 minutos.

Use em trabalhos que aceitam interrupção: processamento em lote, análise de dados, testes.

Não use em bancos de dados nem em sistemas que não podem parar.

Palavras-chave: "pode ser interrompido", "tolerante a falhas", "menor preço".

## Opções dedicadas
• Dedicated Instances: instâncias em hardware usado só por um cliente.
• Dedicated Hosts: um servidor físico inteiro, com visão de soquetes e núcleos. Atende licenças por servidor e exigências de conformidade.

Por padrão, as instâncias usam hardware compartilhado, com isolamento entre clientes.

## Reserva de capacidade
On-Demand Capacity Reservations garantem que haverá capacidade em uma zona, pelo tempo que você quiser. A cobrança é a mesma de sob demanda, com ou sem uso.

O objetivo é garantir disponibilidade, e não obter desconto.

Compare: Savings Plans dão desconto, mas não reservam capacidade.

## Como decidir
1. Pode ser interrompido? Spot.
2. É constante por 1 ou 3 anos? Savings Plans ou reservada.
3. É curto, imprevisível e não pode parar? Sob demanda.
4. Tem licença por núcleo físico? Dedicated Host.
5. Precisa garantir capacidade em uma zona? Capacity Reservation.

É comum combinar: a base constante com Savings Plans, os picos sob demanda e os lotes em spot.

## Questões
Q: Um trabalho de análise pode ser interrompido e retomado. Qual opção tem o menor custo?
- Sob demanda
+ Instâncias spot
- Dedicated Hosts
- Capacity Reservations
E: O spot tem desconto de até 90% e combina com trabalhos que aceitam interrupção.
Q: Uma aplicação crítica nova, com uso imprevisível, ficará no ar por dois meses e não pode parar. Qual modelo usar?
+ Sob demanda
- Instância reservada de 3 anos
- Instâncias spot
- Savings Plans de 3 anos
E: Prazo curto e uso imprevisível pedem flexibilidade, sem compromisso.
Q: Uma empresa usa EC2, Fargate e Lambda de forma constante e quer desconto com flexibilidade para mudar de Região. Qual opção é a melhor?
- Instância reservada Standard
- EC2 Instance Savings Plans
- Instâncias spot
+ Compute Savings Plans
E: O Compute Savings Plans cobre os três serviços em qualquer Região.
Q: Uma licença de software é cobrada por soquete do servidor físico. Qual opção atende?
- Dedicated Instances
- Instâncias spot
+ Dedicated Hosts
- AWS Lambda
E: Somente o Dedicated Host mostra soquetes e núcleos do servidor físico.
Q: Um banco de dados ficará ligado o tempo todo por três anos, sem mudança de configuração. Qual opção oferece grande desconto?
- Sob demanda
+ Instância reservada de 3 anos
- Capacity Reservation
- Instância spot
E: Uso constante e previsível combina com reserva ou Savings Plans. O spot poderia ser interrompido.
Q: Quanto tempo de aviso uma instância spot recebe antes de ser interrompida pela AWS?
- 24 horas
- 30 minutos
- Nenhum aviso é possível
+ 2 minutos
E: O aviso de 2 minutos permite salvar o trabalho e encerrar com cuidado.
Q: Qual forma de pagamento de uma instância reservada costuma dar o maior desconto?
+ Tudo adiantado
- Nada adiantado
- Pagamento por requisição
- Pagamento após 3 anos
E: Quanto maior o pagamento inicial, maior o desconto, no mesmo prazo.
Q: Uma empresa precisa garantir que terá capacidade em uma zona durante um evento, sem compromisso de um ano. O que usar?
- Compute Savings Plans
- Instâncias spot
+ On-Demand Capacity Reservations
- Instância reservada Convertible
E: A reserva de capacidade garante o espaço pelo tempo desejado, sem desconto próprio.
Q: Qual é a diferença entre instâncias reservadas Standard e Convertible?
- A Standard só funciona com Lambda
+ A Convertible pode ser trocada por outra configuração
- A Convertible não tem prazo
- A Standard não oferece desconto
E: A Convertible dá mais flexibilidade, com desconto menor.
Q: Uma empresa tem carga constante, picos de surpresa e lotes noturnos que aceitam interrupção. Qual combinação reduz mais o custo com segurança?
- Tudo em spot
- Tudo sob demanda
- Tudo em Dedicated Hosts
+ Savings Plans na base, sob demanda nos picos e spot nos lotes
E: Cada parte da carga usa o modelo que combina com ela.

## Flashcards
F: Quando usar sob demanda?
V: Cargas curtas ou imprevisíveis que não podem parar.
F: Quando usar spot?
V: Trabalhos que aceitam interrupção. Desconto de até 90%.
F: O que são Savings Plans?
V: Compromisso de gasto por hora, por 1 ou 3 anos, em troca de desconto.
F: O que o Compute Savings Plans cobre?
V: EC2, Fargate e Lambda, em qualquer Região.
F: O que é uma instância reservada?
V: Compromisso com uma configuração por 1 ou 3 anos, com desconto.
F: Qual reserva pode ser trocada por outra configuração?
V: A Convertible.
F: Qual reserva pode ser vendida no Marketplace de reservas?
V: A Standard.
F: Para que serve o Dedicated Host?
V: Servidor físico dedicado, com visão de soquetes e núcleos para licenças.
F: Para que serve a Capacity Reservation?
V: Garantir capacidade em uma zona, sem desconto próprio.
F: Qual é o aviso de interrupção do spot?
V: 2 minutos.
