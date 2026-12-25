# 01. A prova CLF-C02 e o que é computação em nuvem

## Mapa da aula
Este curso leva você do zero até a prova AWS Certified Cloud Practitioner. Você não precisa saber programar.

Nesta aula você verá:
• como a prova funciona e o que ela cobra;
• o que é computação em nuvem;
• a diferença entre IaaS, PaaS e SaaS;
• os modelos de implantação: nuvem, híbrido e local;
• como estudar e como responder às questões.

Cada aula traz leitura curta, 10 questões e 10 flashcards. Leia, responda e revise os cards nos dias seguintes.

## Formato da prova
• Código atual: CLF-C02.
• 65 questões em 90 minutos. Dessas, 50 valem nota e 15 são experimentais, sem identificação.
• A nota vai de 100 a 1000, e a aprovação exige 700.
• O preço de tabela é de 100 dólares, mais impostos quando houver.
• A certificação vale por 3 anos.
• Há versão em português.

Existem dois tipos de questão. Na múltipla escolha, uma alternativa entre quatro está certa. Na múltipla resposta, duas ou mais entre cinco ou mais estão certas, e o enunciado diz quantas marcar.

Erro não desconta ponto. Responda todas, mesmo quando precisar chutar.

## Os quatro domínios
• Conceitos de nuvem: 24%. Aulas 01 a 05.
• Segurança e conformidade: 30%. Aulas 06 a 11.
• Tecnologia e serviços de nuvem: 34%. Aulas 12 a 23.
• Cobrança, preços e suporte: 12%. Aulas 24 a 27.

A aula 28 é a revisão final.

Tecnologia e segurança somam 64% da prova. A pontuação é compensatória: você precisa passar no total, sem mínimo por domínio.

## O que a prova espera de você
O perfil indicado é de até 6 meses de contato com a AWS. A prova cobra reconhecer: qual serviço resolve o problema, quem é responsável por quê e qual modelo de preço combina com o caso.

Ela não pede para escrever código, desenhar arquiteturas detalhadas, resolver falhas nem fazer testes de carga.

Por isso, para cada serviço, guarde uma frase: "Amazon S3 guarda objetos", "AWS CloudTrail registra quem fez o quê". Essa frase acerta a maioria das questões.

## O que é computação em nuvem
Computação em nuvem é a entrega de recursos de TI pela internet, sob demanda, com pagamento pelo uso.

Compare com a energia elétrica. Você não constrói uma usina para acender a luz: liga o interruptor e paga pelo consumo. Na nuvem, você pede um servidor, um banco ou espaço de armazenamento, usa em minutos e paga pelo que usou.

As características principais são:
• autoatendimento: você cria recursos sem falar com um vendedor;
• acesso pela rede;
• recursos compartilhados entre clientes, com isolamento;
• elasticidade: aumenta e diminui conforme a necessidade;
• uso medido: a cobrança segue o consumo.

## IaaS, PaaS e SaaS
Os três modelos mudam quanto você administra.

• IaaS (infraestrutura como serviço): você recebe servidor, rede e disco, e cuida do sistema operacional e da aplicação. Exemplo: Amazon EC2.
• PaaS (plataforma como serviço): você entrega o código, e o provedor cuida dos servidores. Exemplo: AWS Elastic Beanstalk.
• SaaS (software como serviço): você só usa o programa pronto. Exemplos: um e-mail na web e o Amazon Connect.

Quanto mais perto do SaaS, menos trabalho e menos controle. Quanto mais perto do IaaS, mais controle e mais trabalho.

## Modelos de implantação
• Nuvem: toda a aplicação roda na nuvem.
• Local (on-premises): os recursos ficam no data center da empresa. Quando usa virtualização e autoatendimento, também é chamado de nuvem privada.
• Híbrido: parte fica na nuvem e parte no data center, com conexão entre os dois.

O modelo híbrido é comum quando uma lei exige dados no local, quando há sistemas antigos ou durante uma migração. Alguns serviços ajudam nele: AWS Outposts, AWS Storage Gateway, AWS Direct Connect e VPN.

Multicloud significa usar mais de um provedor de nuvem.

## Como responder às questões
1. Leia primeiro a última frase, que traz a pergunta.
2. Sublinhe mentalmente as palavras que decidem: "menor custo", "sem gerenciar servidores", "auditoria", "conexão dedicada".
3. Elimine serviços de outra categoria. Se a pergunta é sobre banco de dados, um serviço de mensagens não serve.
4. Entre duas opções possíveis, prefira a que atende exatamente ao que foi pedido, sem trabalho a mais.
5. Marque as difíceis para rever e siga em frente. São menos de 90 segundos por questão.

## Questões
Q: Uma empresa quer obter servidores em minutos e pagar apenas pelo que usar, sem comprar equipamentos. Qual conceito descreve essa forma de consumo?
- Virtualização local em data center próprio
+ Computação em nuvem
- Contrato de colocation com um provedor
- Licenciamento perpétuo de software
E: A computação em nuvem entrega recursos de TI pela internet, sob demanda e com pagamento pelo uso. No colocation, a empresa ainda compra e instala os próprios equipamentos.
Q: Uma equipe precisa controlar o sistema operacional dos servidores, mas não quer comprar hardware. Qual modelo de serviço é o mais adequado?
+ Infraestrutura como serviço (IaaS)
- Software como serviço (SaaS)
- Plataforma como serviço (PaaS)
- Nuvem privada no próprio data center
E: No IaaS, o provedor cuida do hardware, e o cliente administra o sistema operacional. O Amazon EC2 é o exemplo clássico.
Q: Uma desenvolvedora quer apenas enviar o código e deixar a plataforma cuidar de servidores, balanceamento e escala. Qual serviço da AWS se encaixa nesse modelo PaaS?
- Amazon EC2
- Amazon EBS
- AWS Direct Connect
+ AWS Elastic Beanstalk
E: O Elastic Beanstalk recebe o código e cria os recursos necessários. No EC2, a equipe administraria o servidor.
Q: Um banco mantém os dados de clientes no próprio data center e executa o site na AWS, com os dois ambientes conectados. Que modelo de implantação é esse?
- Nuvem pública
- Local (on-premises)
+ Híbrido
- Software como serviço
E: O modelo híbrido une recursos locais e recursos na nuvem.
Q: Qual característica da nuvem permite que um cliente crie um banco de dados às 3h da manhã sem falar com ninguém do provedor?
- Uso medido
+ Autoatendimento sob demanda
- Alta disponibilidade
- Compartilhamento de recursos
E: No autoatendimento, o cliente provisiona recursos sozinho, quando precisa. Uso medido é a característica que permite cobrar pelo consumo.
Q: Uma pessoa usa um serviço de e-mail pelo navegador, sem instalar nem atualizar nada. Qual modelo de serviço é esse?
- IaaS
- PaaS
+ SaaS
- Implantação híbrida
E: No SaaS, o provedor entrega o programa pronto e cuida de toda a operação.
Q: Durante a prova CLF-C02, um candidato não sabe a resposta de uma questão. O que ele deve fazer?
- Deixar em branco, porque o erro desconta pontos
- Encerrar a prova e pedir outra versão
- Responder apenas se tiver certeza do domínio
+ Escolher a melhor opção, porque não há desconto por erro
E: Questão em branco conta como errada, e o erro não tira pontos. Marque uma resposta e use a revisão no final, se sobrar tempo.
Q: Qual domínio tem o maior peso na prova CLF-C02?
- Conceitos de nuvem
- Segurança e conformidade
+ Tecnologia e serviços de nuvem
- Cobrança, preços e suporte
E: Tecnologia e serviços vale 34%. Em seguida vêm segurança, com 30%, conceitos, com 24%, e cobrança, com 12%.
Q: Ao passar do IaaS para o SaaS, o que acontece com a administração feita pelo cliente?
+ Diminui, porque o provedor assume mais tarefas
- Aumenta, porque há mais recursos para configurar
- Permanece igual nos dois modelos
- Passa a incluir a manutenção do hardware
E: No SaaS, o cliente cuida basicamente dos próprios dados e de quem tem acesso. Em troca de menos trabalho, tem menos controle.
Q: Uma fábrica precisa manter um sistema no local por causa da baixa latência com as máquinas e quer usar a AWS para relatórios. Qual abordagem atende ao caso?
- Migrar tudo para a nuvem de uma vez
+ Adotar um modelo híbrido
- Permanecer só no data center próprio
- Contratar apenas soluções SaaS
E: O modelo híbrido mantém o sistema perto das máquinas e aproveita a nuvem para o restante.

## Flashcards
F: O que é computação em nuvem?
V: Entrega de recursos de TI pela internet, sob demanda, com pagamento pelo uso.
F: Quantas questões tem a CLF-C02 e qual é o tempo?
V: 65 questões em 90 minutos. 50 valem nota e 15 são experimentais.
F: Qual é a nota mínima da CLF-C02?
V: 700, em uma escala de 100 a 1000.
F: Quais são os pesos dos quatro domínios?
V: Conceitos 24%, segurança 30%, tecnologia 34%, cobrança e suporte 12%.
F: O que o cliente administra no IaaS?
V: Sistema operacional, aplicação e dados. O provedor cuida do hardware. Exemplo: Amazon EC2.
F: O que o cliente administra no PaaS?
V: O código e os dados. O provedor cuida de servidores e sistema. Exemplo: Elastic Beanstalk.
F: O que é SaaS?
V: Software pronto, usado pela internet e operado pelo provedor.
F: O que é um modelo híbrido?
V: Recursos no data center da empresa conectados a recursos na nuvem.
F: O que é uso medido?
V: O consumo é registrado, e a cobrança segue esse consumo.
F: Errar uma questão tira pontos na prova?
V: Não. Por isso, responda todas.
