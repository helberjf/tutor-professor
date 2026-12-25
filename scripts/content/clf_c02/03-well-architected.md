# 03. AWS Well-Architected Framework

## Mapa da aula
O AWS Well-Architected Framework reúne boas práticas para criar sistemas na nuvem. A prova cobra os seis pilares: o que cada um significa e qual deles aparece em uma situação.

Ao terminar, você saberá:
• citar os seis pilares;
• reconhecer cada um por suas palavras-chave;
• explicar princípios gerais de projeto;
• dizer para que serve o AWS Well-Architected Tool.

## Os seis pilares
1. Excelência operacional
2. Segurança
3. Confiabilidade
4. Eficiência de performance
5. Otimização de custos
6. Sustentabilidade

Os pilares se equilibram. Melhorar a confiabilidade, por exemplo, pode aumentar o custo. A empresa decide o que priorizar em cada sistema.

## Excelência operacional
Trata de operar bem e melhorar sempre. Práticas:
• descrever a infraestrutura e as operações como código;
• fazer mudanças pequenas, frequentes e reversíveis;
• prever falhas e treinar a resposta;
• aprender com os incidentes.

Palavras-chave: automação de operações, monitoramento, procedimentos, melhoria contínua, mudanças pequenas.

Exemplo: a equipe usa o AWS CloudFormation para criar ambientes iguais e revisa cada incidente para evitar repetição.

## Segurança
Trata de proteger dados, sistemas e identidades. Práticas:
• aplicar o menor privilégio;
• registrar e acompanhar ações;
• proteger todas as camadas;
• criptografar dados em trânsito e em repouso;
• preparar a resposta a incidentes.

Palavras-chave: permissões, criptografia, auditoria, detecção.

Exemplo: cada pessoa recebe só o acesso necessário, e o AWS CloudTrail registra as ações.

## Confiabilidade
Trata de o sistema funcionar corretamente e se recuperar de falhas. Práticas:
• recuperar automaticamente;
• testar os procedimentos de recuperação;
• escalar na horizontal;
• usar mais de uma zona de disponibilidade;
• fazer backup e testar a restauração.

Palavras-chave: recuperação, tolerância, backup, várias zonas, cotas.

Exemplo: um Auto Scaling group substitui sozinho um servidor que parou.

## Eficiência de performance
Trata de usar os recursos certos para obter bom desempenho e mantê-lo quando a demanda ou a tecnologia muda. Práticas:
• escolher o tipo e o tamanho adequados;
• usar serviços serverless;
• experimentar com frequência;
• ficar global em minutos para reduzir a latência.

Palavras-chave: tipo de instância adequado, latência, novas tecnologias, desempenho.

Exemplo: a equipe troca um banco relacional por um de chave e valor porque o acesso é sempre por ID.

## Otimização de custos
Trata de entregar valor pelo menor preço. Práticas:
• pagar apenas pelo que usa;
• desligar o que está parado;
• escolher o modelo de compra adequado;
• medir e atribuir os gastos a cada equipe.

Palavras-chave: recursos ociosos, Savings Plans, tamanho correto, orçamento.

Exemplo: ambientes de teste são desligados à noite e nos fins de semana.

## Sustentabilidade
Trata de reduzir o impacto ambiental do sistema. Práticas:
• entender o impacto e definir metas;
• aumentar o uso dos recursos ligados;
• adotar hardware mais eficiente;
• usar serviços gerenciados;
• reduzir dados e processamento sem necessidade.

Palavras-chave: emissão de carbono, consumo de energia, impacto ambiental.

É fácil misturar com custos, porque desligar recursos ajuda nos dois. Procure o objetivo citado na questão: dinheiro ou ambiente.

## Princípios gerais e o Well-Architected Tool
Alguns princípios aparecem com frequência:
• projetar para falhas: suponha que qualquer componente pode quebrar;
• desacoplar componentes, para que a falha de um não derrube os outros;
• usar elasticidade em vez de capacidade fixa;
• automatizar o que for repetitivo.

O AWS Well-Architected Tool é um serviço gratuito no console. Você responde a perguntas sobre um sistema, compara com as boas práticas e recebe uma lista de riscos e melhorias.

## Questões
Q: Uma equipe concede a cada pessoa apenas o acesso necessário e criptografa os dados. Qual pilar do Well-Architected ela está aplicando?
- Confiabilidade
+ Segurança
- Excelência operacional
- Eficiência de performance
E: Menor privilégio e criptografia são práticas do pilar de segurança.
Q: Um sistema substitui automaticamente servidores que falham e roda em várias zonas de disponibilidade. Qual pilar isso representa?
- Otimização de custos
- Sustentabilidade
- Excelência operacional
+ Confiabilidade
E: Confiabilidade é funcionar corretamente e se recuperar de falhas.
Q: Uma empresa desliga ambientes de teste à noite para gastar menos. Qual pilar está em foco?
+ Otimização de custos
- Segurança
- Confiabilidade
- Eficiência de performance
E: O objetivo citado é gastar menos. Se o objetivo fosse reduzir o impacto ambiental, o pilar seria sustentabilidade.
Q: Uma equipe faz mudanças pequenas e reversíveis, descreve a operação como código e aprende com cada incidente. Qual pilar descreve essas práticas?
- Confiabilidade
- Segurança
+ Excelência operacional
- Sustentabilidade
E: Operar bem e melhorar de forma contínua é o centro da excelência operacional.
Q: Uma empresa quer medir e reduzir as emissões de carbono de seus sistemas na AWS. Qual pilar orienta esse trabalho?
- Otimização de custos
+ Sustentabilidade
- Eficiência de performance
- Excelência operacional
E: Sustentabilidade trata do impacto ambiental, como energia e emissões.
Q: Uma equipe testa vários tipos de instância até achar o mais adequado ao processamento de vídeo. Qual pilar está sendo aplicado?
- Segurança
- Confiabilidade
- Sustentabilidade
+ Eficiência de performance
E: Escolher o recurso adequado ao trabalho é parte da eficiência de performance.
Q: Qual recurso permite responder a perguntas sobre um sistema e receber uma lista de riscos em relação às boas práticas da AWS?
+ AWS Well-Architected Tool
- AWS Artifact
- Amazon Inspector
- AWS Budgets
E: O Well-Architected Tool compara o sistema com o framework. O AWS Artifact entrega relatórios de conformidade.
Q: O que significa projetar para falhas?
- Aceitar que o sistema ficará fora do ar com frequência
- Usar um único servidor muito potente
+ Supor que componentes vão quebrar e preparar a recuperação
- Adiar os testes até a entrada em produção
E: Ao supor que algo vai falhar, a equipe cria redundância e recuperação automática.
Q: Um sistema de pedidos coloca mensagens em uma fila para continuar recebendo pedidos mesmo se o módulo de entrega parar. Qual princípio está sendo usado?
- Escalabilidade vertical
+ Baixo acoplamento
- Capacidade fixa
- Despesa de capital
E: A fila separa os módulos, e a falha de um não derruba o outro.
Q: Quantos pilares tem o AWS Well-Architected Framework?
- Quatro
- Cinco
+ Seis
- Sete
E: São excelência operacional, segurança, confiabilidade, eficiência de performance, otimização de custos e sustentabilidade, este último acrescentado depois dos demais.

## Flashcards
F: Quais são os seis pilares do Well-Architected?
V: Excelência operacional, segurança, confiabilidade, eficiência de performance, otimização de custos e sustentabilidade.
F: Palavras-chave da excelência operacional?
V: Operações como código, mudanças pequenas e reversíveis, melhoria contínua.
F: Palavras-chave do pilar de segurança?
V: Menor privilégio, criptografia, auditoria e resposta a incidentes.
F: Palavras-chave da confiabilidade?
V: Recuperação automática, várias zonas, backup testado.
F: Palavras-chave da eficiência de performance?
V: Recurso adequado ao trabalho, baixa latência, serverless, experimentação.
F: Palavras-chave da otimização de custos?
V: Tamanho correto, recursos ociosos desligados, modelo de compra adequado.
F: Palavras-chave da sustentabilidade?
V: Energia, emissões de carbono e impacto ambiental.
F: Para que serve o AWS Well-Architected Tool?
V: Avaliar um sistema em relação às boas práticas e listar riscos e melhorias.
F: O que é baixo acoplamento?
V: Componentes independentes, em que a falha de um não derruba os outros. Filas ajudam nisso.
F: Como separar custos de sustentabilidade em uma questão?
V: Veja o objetivo citado: gastar menos é custo; reduzir impacto ambiental é sustentabilidade.
