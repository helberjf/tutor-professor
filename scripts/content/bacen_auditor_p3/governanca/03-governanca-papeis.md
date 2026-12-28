# 03. Governança de dados: papéis, políticas e DMBOK
@ 7 Princípios, estruturas e modelos operacionais de governança; papéis de data owner, data steward, custodiante e usuário; políticas, padrões, comitês e mecanismos de decisão; fundamentos do DAMA-DMBOK.

## Governar não é gerir
Governança define quem decide, com que regras e como se cobra. Gestão executa: modela, carrega, protege e entrega.

No DAMA-DMBOK, a governança fica no centro da roda e orienta as demais áreas: arquitetura, modelagem, armazenamento, segurança, integração, documentos, dados mestres e de referência, BI, metadados e qualidade.

## Papéis
• Data owner (proprietário): gestor da área de negócio. Responde pelo dado e decide acesso, classificação e nível de qualidade.
• Data steward (curador): cuida do dia a dia. Mantém definições, regras e qualidade.
• Custodiante: em geral a TI. Guarda, protege e opera o ambiente conforme as decisões do owner.
• Usuário: usa o dado segundo as regras.

O steward não é o encarregado da LGPD. São papéis diferentes.

## Modelos e documentos
• Centralizado: um grupo decide tudo. Padrão forte, risco de gargalo.
• Descentralizado: cada área decide. Rápido, risco de divergência.
• Federado (híbrido): regras comuns no centro e decisões nos domínios.

Política diz o que e por quê. Padrão diz a regra exigida. Procedimento diz como fazer. O comitê decide conflitos entre áreas e aprova políticas.

## Questões
Q: O Departamento de Crédito pediu acesso à base de reclamações, que pertence ao Departamento de Atendimento. A TI hospeda a base e tem condições técnicas de liberar o acesso. Em um programa de governança de dados, a decisão sobre a liberação cabe
+ ao data owner, no Departamento de Atendimento. :: O proprietário decide, e o custodiante aplica a decisão.
- à TI, por administrar a base e conhecer os riscos técnicos. :: O custodiante executa, mas não decide sobre o uso do dado.
- ao data owner do Departamento de Crédito, que usará os dados. :: Quem pede é usuário dessa base, e não o seu proprietário.
- ao comitê de governança, em todos os pedidos de acesso. :: O comitê trata de políticas e conflitos, e não de cada pedido.
- ao data steward, que substitui o owner em decisões de acesso. :: O steward apoia a definição e a qualidade, sem substituir o responsável.
E: Decidir é do owner. Guardar é do custodiante. Curar é do steward.

Q: Em um órgão de controle, Marina mantém o glossário do domínio de contratos, define com as áreas as regras de validação, acompanha os indicadores e aciona os responsáveis quando a qualidade cai. Ela não autoriza acessos nem administra servidores. O papel de Marina é o de
- custodiante. :: O custodiante opera e protege o ambiente técnico.
- data owner. :: O proprietário responde pelo dado e autoriza o acesso.
+ data steward. :: Definição, regras e acompanhamento da qualidade são tarefas do curador.
- usuário do dado. :: O usuário consome o dado, sem cuidar das definições.
- encarregado pelo tratamento de dados pessoais. :: O encarregado faz a ponte entre controlador, titulares e ANPD.
E: A FGV descreve a rotina e pede o nome do papel. Procure quem define, quem decide e quem guarda.

Q: Um banco tem um escritório central que publica políticas e padrões obrigatórios. Cada domínio (crédito, câmbio, meios de pagamento) tem o seu responsável, que decide sobre os próprios dados dentro dessas regras. O modelo de governança descrito é o
- terceirizado, pois a decisão sai do escritório central. :: Não há transferência para fora da organização.
- descentralizado, pois cada domínio tem o seu responsável. :: As políticas e os padrões comuns são obrigatórios.
- replicado, pois cada domínio copia o escritório central. :: Os domínios não reproduzem a estrutura do centro.
+ federado, que combina regras comuns e decisão nos domínios. :: O centro define o comum, e os domínios decidem o próprio.
- centralizado, pois as políticas vêm de um só lugar. :: As decisões sobre os dados não ficam no centro.
E: Federar é repartir as decisões e manter regras em comum.

Q: Uma norma interna diz: “Todo dado pessoal armazenado deve ser protegido contra acesso indevido”. Um segundo documento diz: “Usar criptografia AES com chave de 256 bits em repouso”. Um terceiro traz o passo a passo para ativá-la no banco. Esses documentos são, respectivamente,
- procedimento, padrão e política. :: A ordem está invertida.
+ política, padrão e procedimento. :: Intenção geral, requisito específico e modo de executar.
- padrão, política e procedimento. :: O primeiro é geral, e o segundo é específico.
- diretriz, política e padrão. :: O segundo documento não expressa intenção geral.
- política, procedimento e padrão. :: O segundo não traz passos, e o terceiro não traz requisito.
E: Política: o quê e por quê. Padrão: com que requisito. Procedimento: como.

Q: No DAMA-DMBOK, as áreas de conhecimento são representadas em uma roda. Sobre essa representação, é correto afirmar que a governança de dados
- equivale à gestão da qualidade, com outro nome. :: Qualidade é uma das áreas orientadas por ela.
- ocupa a borda, pois só começa depois das áreas técnicas. :: A governança não é etapa final.
- fica fora da roda, pois é uma função jurídica. :: Ela integra o modelo e envolve negócio e TI.
- substitui a arquitetura e a modelagem de dados. :: Ela orienta essas áreas, sem executá-las no lugar delas.
+ ocupa o centro, pois orienta e supervisiona as demais áreas. :: Ela dá direção, regras e cobrança às outras áreas.
E: Governança decide e supervisiona. As outras áreas executam a gestão.

Q: Dois departamentos usam definições diferentes de “cliente ativo”, e os relatórios à diretoria divergem. As áreas não chegam a um acordo. Em uma estrutura de governança madura, a divergência deve ser
+ levada ao comitê de governança para decisão. :: Conflito entre áreas é matéria do órgão colegiado.
- resolvida pela TI, que escolhe a definição mais simples de programar. :: A definição é de negócio, e não técnica.
- mantida, pois cada área é dona do seu relatório. :: A diretoria continuaria recebendo números incompatíveis.
- eliminada com a média dos dois resultados. :: A média não corresponde a nenhuma definição.
- decidida pela área que publicou primeiro. :: A ordem de publicação não dá autoridade sobre o conceito.
E: Decidiu, registre no glossário. Sem registro, a divergência volta.

Q: Um órgão criou o cargo de data owner, mas nomeou um técnico de infraestrutura sem autoridade sobre a área de negócio. Meses depois, ninguém aprova as regras de qualidade. A causa mais provável é que o proprietário do dado deve
- acumular os papéis de steward e de custodiante. :: Acumular papéis não resolve a falta de autoridade.
- pertencer à equipe de auditoria, para garantir a sua independência. :: A auditoria avalia, e não responde pelo dado.
+ ter autoridade sobre o processo que gera o dado. :: Sem esse poder, ele não consegue decidir nem cobrar.
- ser escolhido entre os maiores usuários do dado. :: Usar muito não significa responder pelo dado.
- dominar a ferramenta de banco de dados usada pela organização. :: Conhecimento técnico não supre a falta de autoridade.
E: Papel sem autoridade é só um título.

Q: Sobre governança de dados, avalie as afirmativas a seguir.\nI. A governança define direitos de decisão e responsabilidades sobre os dados.\nII. A compra de uma ferramenta de catálogo equivale à implantação da governança.\nIII. O custodiante decide a classificação de sigilo dos dados que armazena.\nEstá correto o que se afirma em
+ I, apenas. :: Só a primeira descreve corretamente a governança.
- III, apenas. :: Quem classifica é o proprietário do dado.
- I e II, apenas. :: Ferramenta apoia, mas não cria papéis nem decisões.
- I e III, apenas. :: O custodiante aplica a proteção definida.
- II e III, apenas. :: As duas são falsas.
E: Governança é feita de pessoas, regras e decisões. A ferramenta vem depois.

## Flashcards
F: Quem autoriza o acesso ao dado?
V: O data owner. O custodiante executa.
F: O que faz o data steward?
V: Cuida de definições, regras e qualidade do dado no dia a dia.
F: O que fica no centro da roda do DMBOK?
V: A governança de dados.
F: Política, padrão e procedimento?
V: O quê e por quê; requisito exigido; como fazer.
F: O que é governança federada?
V: Regras comuns no centro e decisões nos domínios.
