# 09. Identidades, acessos, Zero Trust e ISO 27001
@ 7 Gestão de identidades e acessos; RBAC, ABAC, privilégio mínimo e segregação de funções; segurança de APIs, bancos, pipelines, nuvem, repositórios e cadeia de suprimentos; noções de Zero Trust e ISO/IEC 27001 e 27002.

## Autenticar e autorizar
• Autenticação: quem é você? Senha, token, biometria. MFA combina fatores diferentes: algo que sabe, tem ou é.
• Autorização: o que você pode fazer?

OAuth 2.0 trata de autorização. OpenID Connect acrescenta a autenticação.

## Modelos de acesso
• RBAC: permissão pelo papel (analista, gestor). Simples, mas pode criar papéis demais.
• ABAC: decisão por atributos do usuário, do recurso e do contexto (setor, sigilo, horário).
• Privilégio mínimo: só o necessário, pelo tempo necessário.
• Segregação de funções: quem pede não aprova. Quem desenvolve não publica sozinho.

Acesso acumulado depois de mudar de setor é falha comum. A revisão periódica corrige.

## Zero Trust e ISO
Zero Trust: estar na rede interna não gera confiança. Cada acesso é verificado por identidade, dispositivo e contexto. Não é um produto, nem bloquear tudo.

• ISO/IEC 27001: requisitos do sistema de gestão (SGSI). É certificável.
• ISO/IEC 27002: orientações para os controles. Não certifica.

Cadeia de suprimentos: fixe versões, confira a origem das bibliotecas e mantenha a lista de componentes (SBOM). Em APIs: autenticação, autorização por objeto, limite de requisições e validação da entrada.

## Questões
Q: Após ler sobre Zero Trust, um gestor quer tratar como confiável todo acesso vindo da rede interna e exigir verificação apenas de quem acessa de fora. A proposta contraria o modelo porque nele
+ a posição na rede não gera confiança, e cada acesso é verificado. :: Identidade, dispositivo e contexto são avaliados também na rede interna.
- todo acesso remoto deve ser proibido. :: O modelo permite acesso remoto verificado.
- a autenticação é dispensada quando há criptografia. :: Cifrar o tráfego não comprova a identidade.
- basta trocar a VPN por outro produto de acesso. :: Zero Trust é uma arquitetura, e não a troca de uma ferramenta.
- a verificação ocorre uma única vez, no primeiro acesso do dia. :: A verificação é contínua.
E: “Nunca confie, sempre verifique” vale para dentro e para fora.

Q: Uma regra de acesso diz: “permitir leitura se o usuário for do mesmo departamento do documento, o sigilo for até reservado e o acesso ocorrer em equipamento da instituição”. O modelo de controle usado é o
- discricionário, pois o dono do arquivo escolhe quem acessa. :: A regra é geral, e não uma escolha do dono.
- RBAC, pois a decisão depende do cargo do usuário. :: O cargo não aparece na regra.
- baseado em lista, pois os usuários estão nomeados. :: Nenhum usuário é nomeado.
- obrigatório, pois só o nível de sigilo é avaliado. :: Há outros atributos além do sigilo.
+ ABAC, pois a decisão combina vários atributos. :: Departamento, sigilo e equipamento são atributos avaliados no momento.
E: Papel fixo: RBAC. Condições sobre atributos: ABAC.

Q: Em um pipeline, a mesma pessoa pode alterar o código, aprovar a mudança e publicá-la em produção. Uma alteração indevida mudou o cálculo de um indicador. O princípio que teria reduzido esse risco é
- a normalização das tabelas do indicador. :: Trata de modelagem.
- o balanceamento de carga entre os ambientes. :: Trata de desempenho.
- a tokenização dos dados de entrada. :: Protege o dado, e não o processo de mudança.
+ a segregação de funções, com aprovação por outra pessoa. :: Ninguém deve controlar todas as etapas críticas.
- a alta disponibilidade, com dois servidores de produção. :: Não impede a alteração indevida.
E: Divida o poder: quem faz, quem aprova e quem publica.

Q: Um servidor passou por quatro setores em seis anos e manteve as permissões de todos eles. O controle que trata diretamente essa situação é
- a troca de senha a cada trinta dias. :: Muda a credencial, e não as permissões.
- a autenticação multifator no início da sessão. :: Confirma a identidade, mas mantém o excesso de acesso.
+ a revisão periódica dos acessos. :: Corrige o acúmulo e restaura o privilégio mínimo.
- a cifragem dos discos dos quatro setores. :: Quem tem permissão continua lendo os dados.
- a cópia de segurança diária das bases. :: Trata de recuperação.
E: Mudou de função, muda o acesso. O antigo sai.

Q: Uma instituição quer obter certificado de segurança da informação e, ao mesmo tempo, precisa de orientações detalhadas para implantar controles. As normas adequadas são, respectivamente,
- ISO/IEC 27001 e ISO 9001. :: A ISO 9001 trata de gestão da qualidade.
+ ISO/IEC 27001 e ISO/IEC 27002. :: A primeira traz requisitos certificáveis. A segunda orienta os controles.
- ISO 31000 e ISO/IEC 27001. :: A ISO 31000 traz diretrizes de gestão de riscos e não é certificável.
- ISO/IEC 27002 e ISO/IEC 27001. :: As funções estão trocadas.
- ISO/IEC 27002 e LGPD. :: A 27002 não certifica, e a LGPD é lei.
E: 27001: requisitos do SGSI. 27002: como aplicar os controles.

Q: Uma API devolve os dados do contrato informado no endereço. Um usuário autenticado trocou o número do contrato e viu os dados de outro cliente. A falha é de
- criptografia, pois os dados trafegaram sem cifra. :: O enunciado não trata do tráfego.
- disponibilidade, pois a API respondeu ao pedido. :: Responder não é a falha.
- limite de requisições, pois houve pedidos em excesso. :: Bastou um pedido para expor o dado.
- autenticação, pois o usuário não informou a senha. :: O enunciado diz que ele estava autenticado.
+ autorização, pois o contrato não era dele. :: A identidade foi confirmada, mas não o direito sobre aquele registro.
E: Estar logado não dá direito a tudo. Confira o dono do registro a cada pedido.

Q: Uma equipe instala bibliotecas públicas sempre na versão mais recente, sem registro do que foi usado. Uma delas foi adulterada e passou a enviar dados para fora. O conjunto de medidas que melhor trata esse risco é
- exigir senha maior dos desenvolvedores. :: Não impede a entrada de pacote adulterado.
- instalar as bibliotecas em horário de menor uso. :: O horário não muda o conteúdo do pacote.
- usar só bibliotecas com muitos arquivos. :: A quantidade de arquivos não indica segurança.
+ fixar versões e conferir a origem dos pacotes. :: Controla o que entra e permite achar rapidamente o que foi afetado.
- ampliar a memória dos servidores de produção. :: Não há relação com a adulteração.
E: Dependência também é fornecedor. Trate como risco de cadeia de suprimentos.

Q: Sobre identidade e acesso, avalie as afirmativas a seguir.\nI. Senha e pergunta secreta, juntas, formam autenticação multifator.\nII. O OpenID Connect acrescenta autenticação ao OAuth 2.0.\nIII. No RBAC, as permissões são associadas a papéis, e os papéis, a usuários.\nEstá correto o que se afirma em
- I, apenas. :: As duas são do mesmo fator: algo que se sabe.
- III, apenas. :: A II também é verdadeira.
- I e II, apenas. :: A I é falsa.
- I e III, apenas. :: A I é falsa.
+ II e III, apenas. :: As duas descrevem corretamente os conceitos.
E: Multifator exige fatores de naturezas diferentes.

## Flashcards
F: RBAC ou ABAC?
V: RBAC: por papel. ABAC: por atributos do usuário, do recurso e do contexto.
F: Autenticação ou autorização?
V: Quem é você; o que pode fazer.
F: ISO 27001 ou 27002?
V: 27001: requisitos, certificável. 27002: orientação sobre controles.
F: Ideia central do Zero Trust?
V: A rede não gera confiança. Cada acesso é verificado.
