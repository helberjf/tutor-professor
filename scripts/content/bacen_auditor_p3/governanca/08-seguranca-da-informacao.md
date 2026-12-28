# 08. Segurança: propriedades, criptografia e continuidade
@ 7 Confidencialidade, integridade, disponibilidade, autenticidade e não repúdio; classificação da informação; criptografia, gestão de chaves e segredos; cópias de segurança, continuidade e resposta a incidentes.

## Propriedades
• Confidencialidade: só vê quem pode.
• Integridade: não foi alterado sem autorização.
• Disponibilidade: está acessível quando preciso.
• Autenticidade: a origem é quem diz ser.
• Não repúdio: o autor não pode negar o ato.

## Criptografia
• Simétrica (AES): a mesma chave cifra e decifra. Rápida. O desafio é distribuir a chave.
• Assimétrica (RSA, curvas elípticas): par de chaves. Cifra-se com a pública do destinatário, e ele decifra com a sua privada.
• Hash (SHA-256): resumo de tamanho fixo, sem volta. Confere integridade.
• Assinatura digital: o autor assina com a sua chave privada, e todos conferem com a pública. Garante autenticidade, integridade e não repúdio. Não esconde o conteúdo.

Na prática, o TLS usa a assimétrica para combinar a chave e a simétrica para o tráfego.

Senhas: hash lento com sal, como Argon2 ou bcrypt. Segredos ficam em cofre, com rodízio, e nunca no código.

## Cópias e continuidade
• Completa: tudo. Incremental: o que mudou desde a última cópia de qualquer tipo. Diferencial: o que mudou desde a última completa.
• Regra 3-2-1: três cópias, dois meios, uma fora do local.
• RPO: quanto de dado se aceita perder. RTO: em quanto tempo o serviço deve voltar.

Resposta a incidentes: preparar, detectar e analisar, conter, erradicar, recuperar e aprender.

## Questões
Q: Ana envia a Bruno um relatório e quer garantir que só ele consiga lê-lo e que ele possa comprovar que o documento veio dela sem alteração. Usando criptografia assimétrica, Ana deve
- gerar o hash do relatório e enviá-lo no lugar do documento. :: O hash não permite recuperar o conteúdo.
+ assinar com a chave privada dela e cifrar com a chave pública de Bruno. :: A assinatura prova autoria e integridade. A cifra restringe a leitura a Bruno.
- assinar com a chave pública dela e cifrar com a chave privada de Bruno. :: Ana não tem a chave privada de Bruno, e a assinatura usa a privada do autor.
- assinar com a chave privada de Bruno e cifrar com a chave pública dela. :: A assinatura deve ser da autora, e a cifra deve servir ao destinatário.
- cifrar com a chave privada dela, o que garante sigilo e autoria. :: Qualquer pessoa com a chave pública dela abriria o conteúdo.
E: Privada do autor para assinar. Pública do destinatário para cifrar.

Q: Um sistema faz cópia completa no domingo e cópias incrementais de segunda a sábado. Na quinta-feira, antes da cópia do dia, o disco falhou. Para restaurar a situação mais recente, são necessárias
+ a completa de domingo e as incrementais de segunda, terça e quarta. :: Cada incremental guarda só o que mudou desde a cópia anterior.
- as incrementais de segunda, terça e quarta, sem a completa. :: Falta a base sobre a qual as mudanças se aplicam.
- apenas a incremental de quarta. :: Ela contém só as mudanças do último dia.
- a completa de domingo e a incremental de segunda. :: As mudanças de terça e quarta seriam perdidas.
- a completa de domingo e a incremental de quarta. :: Esse seria o caso da cópia diferencial.
E: Incremental: todas em sequência. Diferencial: a completa e a última.

Q: Para um sistema de liquidação, definiu-se que, em caso de desastre, o serviço deve voltar em até 2 horas e que se aceita perder, no máximo, 5 minutos de transações. Esses valores correspondem, respectivamente, a
- RPO de 2 horas e MTTR de 5 minutos. :: Nenhuma das duas correspondências está correta.
- RPO de 2 horas e RTO de 5 minutos. :: Os conceitos estão trocados.
+ RTO de 2 horas e RPO de 5 minutos. :: O primeiro é tempo de retorno. O segundo é perda de dados.
- MTTR de 2 horas e RTO de 5 minutos. :: MTTR é média observada de reparo, e 5 minutos é perda aceita.
- RTO de 2 horas e MTBF de 5 minutos. :: MTBF mede o tempo médio entre falhas.
E: T de tempo para voltar. P de ponto até onde os dados são recuperados.

Q: Um atacante instalou um programa em um servidor web crítico e tenta alcançar outras máquinas. O serviço atende o público. A ação imediata de contenção mais adequada é
- observar o atacante por alguns dias antes de agir. :: Permite que o dano cresça.
- restaurar uma cópia antiga e encerrar o caso sem investigar. :: A falha explorada continuaria aberta, e as provas se perderiam.
- divulgar nota pública antes de qualquer medida técnica. :: A comunicação é importante, mas não contém o ataque.
- desligar todos os servidores da instituição. :: É desproporcional e destrói evidências em memória.
+ isolar o servidor da rede interna e preservar provas. :: Limita o avanço e mantém o material da investigação.
E: Contenção equilibra três coisas: parar o avanço, manter o serviço e guardar provas.

Q: Um desenvolvedor gravou a senha do banco de produção no código e enviou ao repositório. Ao perceber, apagou a linha em um novo commit. A situação exige, em primeiro lugar,
- nada mais, pois a linha não aparece na versão atual. :: O histórico mantém a versão anterior.
- renomear o arquivo em que a senha estava. :: O conteúdo antigo continua acessível.
- tornar a senha mais longa no próximo projeto. :: Não resolve a exposição atual.
+ trocar a senha, que já foi exposta. :: O commit antigo guarda o segredo, que deve ser considerado exposto.
- cifrar o repositório a partir da próxima versão. :: Não protege o que já foi exposto.
E: Segredo vazado se troca. Depois se guarda em cofre e se limpa o histórico.

Q: Um sistema guarda as senhas com SHA-256 sem sal. Dois usuários com a mesma senha têm o mesmo resumo. A melhoria mais adequada é
- guardar as senhas em texto e restringir o acesso à tabela. :: Um vazamento exporia todas as senhas.
+ usar função lenta, com sal único por usuário. :: O sal impede resumos iguais, e a lentidão dificulta a força bruta.
- cifrar as senhas com AES e guardar a chave na mesma tabela. :: Quem obtiver a tabela obterá a chave.
- trocar o SHA-256 por MD5, que é mais curto. :: O MD5 é mais fraco.
- aplicar o SHA-256 duas vezes seguidas. :: Os resumos iguais continuam iguais, e o cálculo ainda é rápido.
E: Senha não se cifra para guardar: usa-se hash lento com sal.

Q: Um contrato eletrônico foi assinado digitalmente por um gestor, que depois alegou não ter assinado. A verificação com a chave pública confirmou a assinatura, e o certificado era válido. A propriedade que afasta a alegação é
- a redundância. :: Não é propriedade ligada à autoria.
- a confidencialidade. :: A assinatura não esconde o conteúdo.
+ o não repúdio. :: O autor não pode negar com êxito o ato que só a sua chave permitiria.
- a rastreabilidade do dado mestre. :: Não se trata de gestão de cadastro.
- a disponibilidade. :: Não se discute o acesso ao documento.
E: Assinatura digital: autenticidade, integridade e não repúdio. Sigilo exige cifra.

Q: Sobre segurança da informação, avalie as afirmativas a seguir.\nI. A função hash permite recuperar o conteúdo original quando se conhece o algoritmo.\nII. A classificação da informação orienta o nível de proteção de cada ativo.\nIII. A cópia de segurança que nunca foi restaurada em teste garante a recuperação.\nEstá correto o que se afirma em
- I, apenas. :: Hash não tem volta.
+ II, apenas. :: O nível de sigilo define os controles aplicáveis.
- III, apenas. :: Sem teste de restauração, não há garantia.
- I e II, apenas. :: A I é falsa.
- II e III, apenas. :: A III é falsa.
E: Cópia não testada é esperança, e não controle.

## Flashcards
F: Com que chave se assina e com que chave se cifra?
V: Assina-se com a privada do autor. Cifra-se com a pública do destinatário.
F: RPO e RTO?
V: RPO: perda de dados aceita. RTO: tempo para voltar.
F: Incremental ou diferencial?
V: Incremental: desde a última cópia. Diferencial: desde a última completa.
F: Como guardar senhas?
V: Hash lento com sal único: Argon2, bcrypt.
F: Assinatura digital garante sigilo?
V: Não. Garante autenticidade, integridade e não repúdio.
