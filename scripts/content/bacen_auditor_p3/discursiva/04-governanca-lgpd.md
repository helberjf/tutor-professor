# 04. Proposta 3: compartilhamento de dados e LGPD
@ 7 Qualidade, governança, privacidade e ética.

## Proposta
Escreva até 30 linhas, à mão, antes de abrir a resposta.

O órgão público Alfa quer cruzar a sua base de operações financeiras com a base de beneficiários do órgão Beta, para avaliar uma política de crédito. O plano prevê copiar toda a base de Beta, com nome, endereço e dados de saúde, e guardá-la sem prazo. Na carga de teste, 6% dos CPF estavam repetidos e, em 9% dos casos, a UF era diferente nas duas bases.

a) Aponte dois princípios da LGPD contrariados pelo plano e explique cada um com o caso. (7 pontos)

b) Identifique a dimensão de qualidade afetada em cada problema da carga e proponha um controle para cada um. (6 pontos)

c) Proponha três medidas de governança para tornar o compartilhamento adequado. (7 pontos)

## Resposta modelo
a) O plano contraria o princípio da necessidade, que limita o tratamento ao mínimo para a finalidade. Avaliar uma política de crédito não exige nome, endereço completo nem dados de saúde, que são dados pessoais sensíveis e têm proteção reforçada. Contraria também o princípio da segurança e, sobretudo, a regra do término do tratamento: guardar sem prazo mantém os dados depois de alcançada a finalidade e amplia o dano de um vazamento. A própria finalidade deve ser específica e informada, o que afasta cópias “para uso futuro”.

b) A repetição de CPF afeta a unicidade, pois cada pessoa deve aparecer uma vez. O controle é a regra de chave única na entrada, com tratamento dos duplicados por critério definido. A divergência de UF afeta a consistência, pois o mesmo fato tem valores diferentes em bases distintas. O controle é a comparação automática entre as bases, com definição da fonte de referência e registro da correção na origem.

c) Primeira medida: formalizar o compartilhamento em instrumento próprio, com finalidade, base legal, campos, prazo e responsáveis. Segunda: reduzir e proteger os dados, com envio só dos campos necessários, troca do CPF por código (pseudonimização), criptografia e acesso por perfil, com registro das consultas. Terceira: definir papéis, com um responsável por cada base, participação do encarregado e elaboração de relatório de impacto, dada a presença de dados sensíveis. Ao fim do prazo, os dados devem ser eliminados, salvo hipótese legal de guarda. Também cabe dar transparência ao cidadão sobre o uso.

## Grade de correção
Sugestão de grade, feita para estudo. A banca publica a sua própria.

• a) Dois princípios corretos (2). Explicação ligada ao caso em cada um (4). Dado de saúde como sensível (1).
• b) Unicidade e controle (3). Consistência e controle (3).
• c) Três medidas concretas (2 cada). Ligação com o caso (1).

Erros que custam pontos: dizer que a LGPD proíbe o compartilhamento entre órgãos, exigir consentimento em todo caso e trocar unicidade por completude. O poder público pode tratar dados para executar políticas públicas, dentro das condições da lei.

## Questões
Q: Uma resposta afirma: “o cruzamento é ilegal, pois os cidadãos não deram consentimento”. A correção adequada é que
- o consentimento é sempre exigido do poder público. :: Há outras bases legais.
- a LGPD não se aplica a órgãos públicos federais. :: Ela se aplica ao poder público.
+ há outras bases legais, como a execução de políticas públicas. :: O consentimento é uma entre várias hipóteses.
- dados de saúde dispensam qualquer base legal. :: São sensíveis e têm regras mais rígidas.
- o cruzamento é livre, se não houver venda de dados. :: A ausência de venda não basta.
E: Consentimento não é a única base legal.

Q: A troca do CPF por um código, com a tabela de ligação guardada em separado, é
+ pseudonimização, e o dado continua pessoal. :: A ligação permite identificar a pessoa.
- anonimização, e o dado deixa de ser pessoal. :: A identificação ainda é possível.
- pseudonimização, e o dado deixa de ser pessoal. :: Com a tabela, a pessoa é identificável.
- eliminação, e o dado não pode mais ser usado. :: O dado permanece em uso.
- anonimização, e o dado passa a ser sensível. :: A natureza do dado não muda assim.
E: Dá para voltar à pessoa? Então é dado pessoal.

Q: No caso, em 9% dos registros a UF difere entre as bases. A dimensão afetada e o primeiro passo são
- unicidade e exclusão dos registros repetidos. :: O problema não é de repetição.
- completude e preenchimento dos campos vazios. :: Os campos estão preenchidos.
- atualidade e aumento do número de cópias. :: Mais cópias podem aumentar a divergência.
- validade e troca do formato da sigla da UF. :: O enunciado não indica sigla inválida.
+ consistência e definição da fonte de referência. :: É preciso saber qual base vale e corrigir na origem.
E: Mesmo fato, valores diferentes: consistência.

Q: Entre as medidas a seguir, a que melhor atende ao princípio da necessidade é
- guardar a base completa em servidor com senha forte. :: Protege, mas não reduz os dados.
- informar ao cidadão que toda a base será copiada. :: Informa, mas mantém o excesso.
- criar um painel com os nomes e os endereços dos beneficiários. :: Amplia a exposição.
+ receber só faixa de renda, UF e o resultado do crédito. :: Limita o envio ao que a análise usa.
- repetir a cópia a cada mês, para manter atualizada. :: Aumenta o volume sem justificar.
E: Segurança protege o que se tem. Necessidade reduz o que se pede.

Q: O item c) pede três medidas. A resposta com maior chance de nota máxima é
- “treinar, treinar e treinar todos os servidores”. :: É uma só medida, repetida.
+ “instrumento formal, dados mínimos e papéis definidos”, com aplicação ao caso. :: São distintas e concretas.
- “cumprir a LGPD, a lei e as normas em vigor”. :: É vaga, sem ação.
- “comprar um sistema novo de governança de dados, com painel, alertas e suporte”. :: Ferramenta sem processo não resolve.
- “proibir todo compartilhamento entre os órgãos”. :: Impede o objetivo legítimo.
E: Medida boa diz quem faz o quê.

Q: Terminada a avaliação da política, os dados pessoais recebidos de Beta devem, em regra, ser
- mantidos sem prazo, para estudos ainda não definidos. :: Falta finalidade específica.
- publicados em dados abertos, por interesse público. :: Exporia dados pessoais.
+ eliminados, salvo hipótese legal de conservação. :: Alcançada a finalidade, encerra-se o tratamento.
- transferidos a outro órgão, que decidirá o destino. :: Cria novo tratamento sem base.
- copiados para o ambiente de testes do sistema. :: Amplia o risco sem necessidade.
E: O prazo de guarda se define antes da coleta.

## Flashcards
F: Princípio da necessidade?
V: Tratar só o mínimo para a finalidade.
F: Pseudonimização tira o dado da LGPD?
V: Não. A pessoa ainda pode ser identificada.
F: Unicidade ou consistência?
V: Sem repetição; sem contradição entre bases.
F: O poder público sempre precisa de consentimento?
V: Não. Pode haver outra base, como a execução de política pública.
