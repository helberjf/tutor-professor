# 02. Metadados, catálogo e linhagem
@ 1 Metadados técnicos, operacionais e de negócio; catálogo, glossário, dicionário; linhagem, proveniência, rastreabilidade e auditabilidade.

## Três tipos de metadado
• Técnico: tipo, tamanho, tabela, índice.
• Operacional: hora da carga, linhas lidas, erros.
• De negócio: significado, dono, regra, sigilo.

## Três instrumentos
• Glossário: o que o termo significa para o negócio.
• Dicionário: como cada campo é guardado.
• Catálogo: onde estão os dados, quem é o dono e como pedir acesso. Reúne e liga os outros.

## Seguir o caminho
• Proveniência: de onde veio e quem produziu.
• Linhagem: por onde passou e como foi transformado.
• Rastreabilidade: capacidade de seguir o caminho nos dois sentidos.
• Auditabilidade: provas de quem fez, o quê e quando.

Para trás, a linhagem acha a causa de um erro. Para a frente, mostra o impacto de uma mudança.

## Questões
Q: Um indicador do painel apareceu com valor errado. A equipe quer descobrir em qual transformação o erro entrou. O recurso mais adequado é
- o dicionário, com o tipo e o tamanho de cada campo. :: Descreve a estrutura, e não as transformações.
- a lista de usuários com acesso ao painel. :: Trata de permissão de acesso.
- a linhagem, percorrida do painel até os usuários. :: Esse sentido mostra impacto, e não causa.
- o glossário, com a definição oficial do indicador. :: Explica o conceito, e não o caminho.
+ a linhagem, percorrida do painel até a origem. :: Mostra cada passo e transformação do dado.
E: Causa: para trás. Impacto: para a frente.

Q: Considere: (1) campo VL_OP, DECIMAL(15,2); (2) carga concluída às 3h12, com 48.210 linhas; (3) “valor contratado, sem encargos; responsável: Depto. X”. São metadados, respectivamente,
- operacional, de negócio e técnico. :: Os três papéis estão trocados.
- técnico, de negócio e operacional. :: A carga é operação, e o significado, negócio.
- operacional, técnico e de negócio. :: Tipo e tamanho são técnicos.
+ técnico, operacional e de negócio. :: Estrutura, execução e significado.
- de negócio, operacional e técnico. :: O item 1 descreve a estrutura física.
E: Como é guardado, como rodou e o que significa.

Q: Dois departamentos usam “cliente ativo” com sentidos diferentes: um considera 90 dias, o outro, 180. Para formalizar uma definição única do termo, usa-se
- o índice da tabela, com as chaves de busca. :: É estrutura física de acesso.
- o log da carga, com a hora e o número de registros. :: É metadado operacional.
+ o glossário de negócio, com a definição oficial. :: É o instrumento dos conceitos do negócio.
- o plano de execução, com a ordem das junções. :: Trata do desempenho da consulta.
- o dicionário de dados, com o tipo e o tamanho do campo. :: Descreve a coluna, e não resolve o conceito.
E: Conflito de significado se resolve no glossário.

Q: Um analista novo quer saber quais bases sobre crédito existem, quem responde por elas e como pedir acesso. Ele deve consultar
- o plano de testes do sistema. :: Trata da verificação do software.
+ o catálogo de dados. :: Serve para encontrar, entender e solicitar dados.
- o registro de auditoria. :: Mostra acessos já realizados.
- o dicionário de uma das tabelas. :: Exige já saber qual é a tabela.
- o modelo físico do banco. :: Mostra estruturas, sem dono nem forma de acesso.
E: Catálogo é a vitrine. Dicionário é a ficha técnica.

Q: Uma investigação precisa provar quem alterou a classificação de um contrato, qual era o valor anterior e quando ocorreu. A propriedade necessária é a
- normalização, apoiada em tabelas sem redundância. :: Trata da estrutura das tabelas.
- elasticidade, apoiada em recursos que crescem com o uso. :: É característica de nuvem.
+ auditabilidade, apoiada em registros protegidos contra alteração. :: Exige prova de autor, ação e momento.
- completude, apoiada em campos obrigatórios preenchidos. :: É dimensão de qualidade.
- interoperabilidade, apoiada em formatos comuns entre sistemas. :: Trata da troca de dados.
E: Registro que pode ser alterado sem rastro não serve de prova.

Q: Antes de mudar o tipo de uma coluna na origem, a equipe quer saber quais tabelas, relatórios e modelos serão afetados. O procedimento adequado é
+ analisar o impacto pela linhagem no sentido do consumo. :: Mostra tudo o que depende daquela coluna.
- consultar a proveniência para saber quem criou a coluna. :: Informa a origem, e não os dependentes.
- comparar o número de linhas antes e depois da mudança. :: Só detecta parte do problema, e tarde.
- conferir a definição da coluna no glossário de negócio. :: O conceito não mostra os dependentes.
- fazer a mudança e aguardar os avisos dos usuários. :: Descobre o impacto depois do dano.
E: Mudança em origem pede análise de impacto.

Q: Sobre metadados, avalie as afirmativas a seguir.\nI. O catálogo substitui a necessidade de um responsável pelos dados.\nII. Metadados operacionais ajudam a perceber falhas de carga.\nIII. A classificação de sigilo de um campo é exemplo de metadado de negócio.\nEstá correto o que se afirma em
- I, apenas. :: O catálogo registra o responsável, e não o substitui.
- II, apenas. :: A III também é verdadeira.
- I e III, apenas. :: A I é falsa.
+ II e III, apenas. :: Execução e regra de uso do dado.
- I, II e III. :: A I é falsa.
E: Ferramenta sem dono fica desatualizada.

## Flashcards
F: Glossário, dicionário e catálogo?
V: Significado do termo; estrutura do campo; onde achar e como pedir acesso.
F: Linhagem ou proveniência?
V: Linhagem: caminho e transformações. Proveniência: origem e autor.
F: Metadado operacional?
V: Dados da execução: hora, linhas, erros.
F: Para que serve a linhagem para a frente?
V: Análise de impacto de uma mudança.
