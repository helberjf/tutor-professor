# 01. Dados, informação e ciclo de vida
@ 1 Dado, informação, conhecimento, evidência e inteligência; tipos de dados; ciclo de vida; fontes; dados abertos, públicos e restritos.

## Do dado à inteligência
• Dado: registro bruto (3,8).
• Informação: dado com contexto (inadimplência de 3,8% em maio).
• Conhecimento: entendimento de padrões e causas.
• Evidência: informação confiável que sustenta uma conclusão.
• Inteligência: conhecimento aplicado a uma decisão.

## Tipos
• Estruturado: esquema fixo, em tabela. Semiestruturado: marcas próprias, como JSON e XML. Não estruturado: texto livre, imagem, áudio.
• Mestre: entidades centrais (instituição). Referência: listas de valores (UF, moeda). Transacional: eventos (Pix).
• Analítico: preparado para análise. Geoespacial: posição. Temporal: valor no tempo.

## Acesso
• Público: não sujeito a sigilo.
• Aberto: público, em formato aberto, legível por máquina e com licença que permite reúso.
• Restrito: acesso limitado por lei.

Todo dado aberto é público. Nem todo dado público está aberto: um PDF escaneado é público, mas não é aberto.

Ciclo de vida: planejar, coletar, armazenar, usar, compartilhar, arquivar e descartar.

## Questões
Q: Um órgão publica em seu portal, sem senha, um relatório de despesas em PDF formado por imagens digitalizadas, sem licença de uso informada. Esse conteúdo é
- restrito, pois a licença de uso não foi informada. :: Falta de licença não cria sigilo.
- restrito, pois dados de despesa exigem sigilo legal. :: Despesa pública deve ser transparente.
+ público, mas não é aberto, pois não é legível por máquina. :: O acesso é livre, mas o formato impede o reúso automático.
- aberto, pois PDF é um formato adotado no mundo inteiro. :: A imagem dentro do PDF não é estruturada.
- aberto, pois qualquer pessoa pode acessá-lo sem senha ou cadastro. :: Acesso livre é só uma das condições.
E: Pergunte: uma máquina consegue ler, e o reúso é permitido?

Q: Em um sistema de supervisão há: (1) a lista de códigos de moeda; (2) o cadastro único de instituições; (3) os registros de cada transferência. Eles são, respectivamente, dados
- de referência, transacionais e mestres. :: O cadastro é mestre, e a transferência, transação.
+ de referência, mestres e transacionais. :: Lista de valores, entidade central e evento.
- mestres, de referência e transacionais. :: A lista de códigos é que é a referência.
- mestres, analíticos e de referência. :: Nenhum item foi preparado só para análise.
- transacionais, mestres e analíticos. :: Lista de moedas não é evento.
E: Referência classifica. Mestre identifica. Transação acontece.

Q: Uma API devolve mensagens JSON em que alguns registros têm o campo “complemento” e outros não. Esses dados são classificados como
- de referência, pois as chaves formam uma lista de valores. :: Chaves são nomes de campos.
- mestres, pois descrevem as entidades centrais do negócio. :: O enunciado trata da estrutura, e não do papel.
- estruturados, pois as chaves tornam todos os registros iguais. :: Os registros podem ter campos diferentes.
+ semiestruturados, pois trazem marcas próprias e esquema flexível. :: As chaves descrevem os dados, e os campos podem variar.
- não estruturados, pois faltam campos em parte dos registros. :: Há organização por chaves.
E: JSON e XML carregam a própria estrutura.

Q: Um painel mostra: “A inadimplência das microempresas subiu de 3% para 5% depois do corte do programa de garantia, em todas as regiões”. A diretoria usa esse entendimento para propor a volta do programa. O uso na proposta caracteriza
+ inteligência, pois o conhecimento orienta uma decisão. :: Há aplicação a um objetivo concreto.
- metadado, pois descreve a origem dos valores do painel. :: Não descreve características do dado.
- dado, pois 3% e 5% são os valores observados. :: Há contexto, interpretação e uso.
- informação, pois os valores receberam contexto e período. :: Essa é a etapa anterior à aplicação.
- dado aberto, pois a proposta será tornada pública. :: A publicidade da proposta não muda a etapa.
E: Pergunte se já houve uso para decidir.

Q: No ciclo de vida, a etapa em que se deve definir a finalidade, a base legal, a qualidade esperada e o prazo de guarda de um novo dado é
- o arquivamento, depois do fim da utilização. :: O prazo precisa ser conhecido antes.
- o descarte, com o registro da eliminação. :: É a última etapa.
- a coleta, durante o recebimento dos registros. :: A coleta já deve seguir as regras definidas.
- o uso, quando os analistas pedirem o acesso. :: Seria tarde para definir finalidade.
+ o planejamento, antes da coleta. :: Decidir antes evita coletar o que não se pode usar.
E: Governança começa antes do primeiro registro.

Q: Uma equipe quer usar em um estudo dados de uma rede social, sem conhecer a forma como foram coletados. Antes de tratá-los como evidência, o cuidado principal é
+ avaliar a origem, a cobertura e a confiabilidade da fonte. :: Evidência depende de saber de onde vem e quem representa.
- converter os registros para tabelas relacionais. :: O formato não garante confiabilidade.
- retirar os registros que contrariam a hipótese do estudo. :: Cria viés de confirmação.
- aumentar o volume coletado até superar a base interna. :: Volume não corrige viés nem origem duvidosa.
- publicar os registros em um portal de dados abertos. :: Pode violar direitos e não valida a fonte.
E: Muito dado ruim continua sendo dado ruim.

Q: Sobre os tipos de dados, avalie as afirmativas a seguir.\nI. Uma série diária da taxa de câmbio é exemplo de dado temporal.\nII. A gravação de áudio de uma reunião é um dado semiestruturado.\nIII. As coordenadas de uma agência são um dado geoespacial.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: Áudio é não estruturado.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: Valor no tempo e posição no espaço.
- II e III, apenas. :: A II é falsa.
E: Áudio, imagem e texto livre não têm esquema próprio.

## Flashcards
F: Dado público é sempre dado aberto?
V: Não. Aberto exige formato legível por máquina e licença de reúso.
F: Dado mestre ou de referência?
V: Mestre: entidade central. Referência: lista de valores.
F: O que é dado semiestruturado?
V: Dado com marcas próprias e esquema flexível, como JSON e XML.
F: Quando a informação vira inteligência?
V: Quando é entendida e aplicada a uma decisão.
