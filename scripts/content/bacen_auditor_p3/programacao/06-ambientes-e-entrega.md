# 06. Ambientes, reprodutibilidade, CI/CD e contêineres
@ 2 Ambientes virtuais, dependências, notebooks e scripts, reprodutibilidade; noções de CI/CD, Docker e Kubernetes.

## Reproduzir
Para repetir um resultado: código versionado, dados identificados, versões fixas das bibliotecas, semente aleatória e ambiente descrito.

• Ambiente virtual (venv, conda; renv no R): isola as bibliotecas de cada projeto.
• Notebook: bom para explorar. Risco: células fora de ordem e estado escondido. É um arquivo JSON.
• Script: bom para automatizar e testar.

## CI/CD
• Integração contínua: a cada envio, monta e testa.
• Entrega contínua: fica pronto para publicar, com aprovação manual.
• Implantação contínua: publica sozinho, se passar.

## Contêineres
• Imagem: modelo somente leitura. Contêiner: imagem em execução. Volume: guarda dados fora do contêiner.
• Contêiner divide o núcleo do sistema. Máquina virtual tem sistema completo.
• Docker Compose: vários contêineres em uma máquina. Kubernetes: orquestra em várias, repõe os que caem e ajusta a quantidade.
• Pod: menor unidade do Kubernetes. Deployment: mantém o número de cópias. Service: endereço estável.

## Questões
Q: Um estudo refeito seis meses depois, com o mesmo código e os mesmos dados, deu resultado diferente. As bibliotecas foram instaladas sem indicar versão. A prática que teria evitado o problema é
- executar o código em um computador mais rápido. :: Velocidade não muda as versões.
- trocar o script por um notebook com os gráficos. :: Não controla as versões.
- guardar apenas o resultado final em uma planilha. :: Impede verificar o processo.
- escrever comentários em todas as funções do código. :: Ajuda a leitura, e não a repetição do resultado.
+ fixar as versões em um arquivo de dependências. :: O ambiente seria recriado com os mesmos componentes.
E: Mesmo código com biblioteca diferente é outro programa.

Q: Em um notebook, o resultado só aparece correto se a célula 7 for executada antes da 3. O problema e a verificação recomendada são, respectivamente,
- falta de memória e aumento da quantidade de células. :: O sintoma é de ordem, e não de memória.
+ estado escondido e reinício com execução de todas em ordem. :: Mostra se o arquivo funciona do começo ao fim.
- erro de sintaxe e troca do nome das variáveis. :: O código roda, em outra ordem.
- vazamento de dados e exclusão da célula 7. :: A célula 7 cria algo necessário.
- conflito de merge e envio forçado do arquivo. :: Não há junção de branches.
E: Reinicie e execute tudo antes de entregar.

Q: Uma equipe quer que toda mudança aprovada nos testes automáticos vá para a produção sem ação humana. A prática é a
- documentação contínua. :: Trata do registro do sistema.
- entrega contínua. :: Deixa pronto, mas a publicação depende de aprovação.
- refatoração contínua. :: Trata da melhoria do código.
+ implantação contínua. :: A publicação é automática depois dos testes.
- integração contínua. :: Monta e testa, sem publicar.
E: A diferença entre entrega e implantação é o botão de aprovação.

Q: Em comparação com uma máquina virtual, um contêiner
- tem sistema operacional completo e isolamento mais forte. :: Descreve a máquina virtual.
- só pode executar aplicações escritas em uma linguagem. :: Pode executar aplicações variadas.
+ compartilha o núcleo do sistema hospedeiro e inicia mais rápido. :: Não carrega um sistema operacional completo.
- dispensa a existência de uma imagem para ser criado. :: O contêiner nasce de uma imagem.
- ocupa sempre mais espaço em disco e mais memória. :: Costuma ser mais leve.
E: Leveza de um lado, isolamento mais forte do outro.

Q: Uma equipe executa, no computador de cada programador, a aplicação, o banco e a fila. Em produção, precisa de reposição automática e de ajuste do número de cópias em vinte servidores. As ferramentas mais adequadas são, respectivamente,
- Kubernetes e Docker Compose. :: Os usos estão trocados.
- Docker Compose e Git. :: Git versiona código e não orquestra contêineres.
+ Docker Compose e Kubernetes. :: Um sobe o conjunto em uma máquina, e o outro orquestra várias.
- ambiente virtual e Docker Compose. :: O ambiente virtual isola bibliotecas, e não um banco e uma fila.
- Docker Compose e ambiente virtual. :: O ambiente virtual não repõe nem multiplica contêineres.
E: Desenvolvimento local: Compose. Produção distribuída: Kubernetes.

Q: Um banco de dados em contêiner perdeu todos os registros quando o contêiner foi recriado. O recurso que faltou foi
+ um volume, que guarda os dados fora do contêiner. :: O conteúdo interno some com o contêiner.
- uma porta pública, para acessar o banco de fora. :: Trata do acesso à rede.
- uma nova versão do sistema operacional da máquina. :: Não muda o ciclo de vida dos dados.
- uma réplica da aplicação que consulta o banco. :: Não guarda os dados do banco.
- uma imagem maior, com espaço para os registros. :: A imagem é somente leitura.
E: Contêiner é descartável. Dado importante fica em volume.

Q: No Kubernetes, um Deployment foi configurado com 3 réplicas. Um dos pods parou por falha. O comportamento esperado é
- a redução do número definido de 3 para 2 réplicas. :: A configuração não muda com a falha.
- a parada dos outros dois, para manter a consistência. :: Eles continuam atendendo.
- a troca da imagem usada pelos pods que restaram. :: A falha de um pod não altera a imagem.
+ a criação de outro pod, para voltar ao número definido. :: O sistema busca sempre o estado desejado.
- a espera por um operador, que cria o pod à mão. :: A reposição é automática.
E: Declare o estado desejado, e o orquestrador o mantém.

Q: Sobre ambientes e entrega, avalie as afirmativas a seguir.\nI. O ambiente virtual isola as dependências de cada projeto.\nII. Arquivos .ipynb são, internamente, documentos JSON.\nIII. Fixar a semente aleatória ajuda a repetir o resultado de um modelo.\nEstá correto o que se afirma em
- I, apenas. :: A II e a III também são verdadeiras.
- I e II, apenas. :: A III também é verdadeira.
- I e III, apenas. :: A II também é verdadeira.
- II e III, apenas. :: A I também é verdadeira.
+ I, II e III. :: Isolamento, formato do notebook e controle do acaso.
E: Reproduzir exige cuidar de código, dados, ambiente e acaso.

## Flashcards
F: Entrega ou implantação contínua?
V: Entrega: pronta, com aprovação. Implantação: publica sozinha.
F: Imagem ou contêiner?
V: Modelo somente leitura; execução desse modelo.
F: Para que serve um volume?
V: Guardar dados fora do contêiner.
F: Qual é a menor unidade do Kubernetes?
V: O pod.
