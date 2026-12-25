# 02. Benefícios da nuvem AWS

## Mapa da aula
A prova descreve uma situação e pergunta qual benefício da nuvem ela mostra. Nesta aula você aprenderá:
• as seis vantagens da nuvem segundo a AWS;
• elasticidade, escalabilidade e agilidade;
• alta disponibilidade, tolerância a falhas e recuperação de desastres;
• a diferença entre CapEx e OpEx.

O segredo é ligar cada termo a uma frase curta.

## As seis vantagens
1. Trocar despesa fixa por despesa variável: em vez de comprar servidores antes, você paga conforme usa.
2. Aproveitar a economia de escala: a AWS compra para muitos clientes e consegue preços menores.
3. Parar de adivinhar capacidade: você ajusta os recursos à demanda real.
4. Aumentar velocidade e agilidade: recursos ficam prontos em minutos.
5. Parar de gastar com data centers: a equipe foca nos clientes, e não em prédio, energia e refrigeração.
6. Ficar global em minutos: você publica a aplicação em outras partes do mundo com poucos passos.

## CapEx e OpEx
CapEx é a despesa de capital: um investimento grande feito antes, como comprar servidores. OpEx é a despesa operacional: o gasto do dia a dia, como a fatura mensal da nuvem.

A nuvem troca boa parte do CapEx por OpEx. Uma empresa que está começando não precisa prever três anos de uso para comprar equipamentos. Se o projeto não der certo, ela desliga os recursos e para de pagar.

Palavras que indicam CapEx: compra antecipada, investimento inicial, depreciação. Palavras que indicam OpEx: mensal, variável, conforme o uso.

## Escalabilidade e elasticidade
Escalabilidade é a capacidade de crescer para atender mais demanda. Há duas formas:
• vertical: trocar por uma máquina maior;
• horizontal: colocar mais máquinas.

Elasticidade é ajustar os recursos automaticamente, para cima e para baixo, conforme a demanda muda.

Exemplo: uma loja usa 2 servidores em dias normais e 20 na Black Friday. Com elasticidade, volta para 2 no dia seguinte e não paga por servidores parados.

A palavra-chave da elasticidade é "diminuir também".

## Agilidade
Agilidade é a rapidez para testar ideias e entregar valor. No data center tradicional, pedir um servidor pode levar semanas. Na nuvem, leva minutos.

Isso muda o comportamento da equipe: o custo de experimentar cai. Se o teste falhar, basta apagar os recursos.

Quando a questão falar em "inovar mais rápido", "testar com frequência" ou "reduzir o tempo de lançamento", a resposta costuma ser agilidade.

## Alta disponibilidade e tolerância a falhas
Alta disponibilidade é manter o sistema acessível quase o tempo todo, com recuperação rápida quando algo falha. Na AWS, isso normalmente significa usar mais de uma zona de disponibilidade.

Tolerância a falhas vai além: o sistema continua funcionando sem interrupção perceptível mesmo com um componente quebrado. Exige mais redundância e custa mais.

Um exemplo: dois servidores em zonas diferentes, atrás de um balanceador de carga. Se uma zona falhar, a outra atende os usuários.

## Recuperação de desastres e durabilidade
Recuperação de desastres é o plano para voltar a funcionar depois de um problema grande, como a perda de uma Região inteira. Dois números guiam o plano:
• RTO: em quanto tempo o sistema precisa voltar;
• RPO: quanto dado pode ser perdido, medido em tempo.

Durabilidade é a chance de o dado não se perder. O Amazon S3 foi projetado para 99,999999999% de durabilidade, os "onze noves".

Compare: disponibilidade é conseguir acessar agora; durabilidade é o dado continuar existindo.

## Alcance global
A AWS tem Regiões espalhadas pelo mundo. Publicar perto dos usuários reduz a latência, que é o tempo de resposta da rede.

Uma empresa brasileira pode atender clientes no Japão usando uma Região em Tóquio, sem abrir escritório nem alugar data center lá.

Outros motivos para escolher uma Região são as leis sobre dados, o preço e os serviços disponíveis. A aula 13 detalha essa escolha.

## Como identificar o benefício na questão
• "Paga só pelo que usa": despesa variável.
• "Preços menores porque há muitos clientes": economia de escala.
• "Ajusta sozinho em picos e quedas": elasticidade.
• "Servidores prontos em minutos": agilidade.
• "Continua no ar se um data center falhar": alta disponibilidade.
• "Atende clientes em outros países": alcance global.
• "A equipe deixa de trocar discos": parar de gastar com data centers.

## Questões
Q: Uma loja virtual aumenta o número de servidores nas promoções e reduz sozinha quando o movimento cai. Qual benefício da nuvem isso mostra?
- Durabilidade
- Economia de escala
+ Elasticidade
- Tolerância a falhas
E: Elasticidade é ajustar os recursos nos dois sentidos conforme a demanda. Economia de escala trata do preço menor obtido pelo volume de clientes da AWS.
Q: Uma startup prefere pagar uma fatura mensal a comprar servidores antecipadamente. Que troca ela está fazendo?
+ Despesa de capital por despesa operacional
- Despesa operacional por despesa de capital
- Custo variável por custo fixo
- Alta disponibilidade por durabilidade
E: Comprar equipamentos é despesa de capital (CapEx). Pagar pelo uso é despesa operacional (OpEx), variável.
Q: Por que a AWS consegue oferecer preços menores do que muitas empresas conseguiriam sozinhas?
- Porque os clientes assinam contratos obrigatórios de três anos
- Porque os servidores ficam em uma única Região
+ Porque o uso somado de muitos clientes gera economia de escala
- Porque o suporte técnico não faz parte do serviço
E: O volume total permite comprar e operar com custo menor. Contratos de longo prazo são opcionais.
Q: Uma equipe levava seis semanas para receber um servidor e agora cria um em minutos para testar ideias. Qual vantagem ela ganhou?
- Durabilidade
+ Agilidade
- Conformidade
- Tolerância a falhas
E: Agilidade é reduzir o tempo entre a ideia e o teste.
Q: Um sistema roda em duas zonas de disponibilidade para continuar acessível se uma delas falhar. Qual conceito está sendo aplicado?
- Escalabilidade vertical
- Economia de escala
- Despesa variável
+ Alta disponibilidade
E: Usar mais de uma zona elimina o ponto único de falha e mantém o serviço acessível.
Q: Uma empresa troca seu servidor por outro com mais memória e mais CPU. Que tipo de mudança é essa?
+ Escalabilidade vertical
- Escalabilidade horizontal
- Elasticidade automática
- Recuperação de desastres
E: Aumentar o tamanho da mesma máquina é escalar na vertical. Acrescentar máquinas é escalar na horizontal.
Q: Uma empresa comprava servidores para o pico do ano e os deixava ociosos no resto do tempo. Qual vantagem da nuvem resolve esse problema?
- Ficar global em minutos
+ Parar de adivinhar a capacidade
- Deixar de aplicar atualizações
- Eliminar a necessidade de backup
E: Na nuvem, a capacidade acompanha a demanda real, sem sobra nem falta.
Q: Um plano define que o sistema precisa voltar em até 2 horas após um desastre. Como se chama essa meta?
- RPO
- Durabilidade
+ RTO
- Latência
E: RTO é o tempo máximo para voltar. RPO é a quantidade de dados, em tempo, que pode ser perdida.
Q: Uma empresa brasileira quer atender usuários na Alemanha com resposta rápida e sem construir nada lá. Qual vantagem da AWS ajuda?
- Economia de escala
- Despesa de capital
- Escalabilidade vertical
+ Alcance global em minutos
E: Basta publicar em uma Região próxima dos usuários para reduzir a latência.
Q: Qual afirmação descreve a durabilidade de um serviço de armazenamento?
- O serviço responde rapidamente em qualquer país
+ Os dados têm chance muito baixa de se perder
- O serviço pode ser acessado a qualquer momento
- O espaço aumenta sozinho quando necessário
E: Durabilidade trata de o dado continuar existindo. Poder acessá-lo a qualquer momento é disponibilidade.

## Flashcards
F: Quais são as seis vantagens da nuvem?
V: Despesa variável, economia de escala, capacidade sem adivinhação, velocidade e agilidade, fim do gasto com data centers e alcance global em minutos.
F: O que é CapEx?
V: Investimento feito antes, como a compra de servidores.
F: O que é OpEx?
V: Gasto do dia a dia, como a fatura mensal da nuvem.
F: Qual é a diferença entre escalabilidade e elasticidade?
V: Escalabilidade é poder crescer. Elasticidade é aumentar e diminuir automaticamente conforme a demanda.
F: O que é escalar na horizontal?
V: Acrescentar mais máquinas.
F: O que é escalar na vertical?
V: Trocar por uma máquina maior.
F: O que é alta disponibilidade?
V: Manter o sistema acessível quase o tempo todo, em geral com mais de uma zona de disponibilidade.
F: O que é RTO?
V: O tempo máximo aceitável para o sistema voltar após uma falha.
F: O que é RPO?
V: A quantidade máxima de dados que pode ser perdida, medida em tempo.
F: O que é economia de escala na AWS?
V: O volume somado de muitos clientes reduz o custo, e isso aparece em preços menores.
