# 06. Ameaças digitais mais comuns
@ Segurança 5 Ameaças mais comuns no ambiente digital.

## Programas maliciosos
• Vírus: precisa de arquivo hospedeiro e de execução.
• Verme (worm): espalha-se sozinho pela rede.
• Cavalo de Troia: parece útil e esconde função maliciosa.
• Ransomware: bloqueia ou cifra dados e pede resgate.
• Spyware: espiona. Keylogger registra o que se digita.
• Rootkit: esconde a presença do invasor.
• Backdoor: abre acesso para o retorno do invasor.
• Bot: máquina controlada a distância. Muitas formam uma botnet.

## Engenharia social
• Phishing: mensagem falsa em massa. • Spear phishing: alvo certo. • Whaling: alvo de alto cargo.
• Smishing: por mensagem de texto. • Vishing: por voz. • Quishing: por QR Code.
• Pretexto: história inventada para obter dado.
• Carona: entrar em área restrita atrás de quem tem acesso.
Vozes e vídeos falsos feitos com inteligência artificial tornam o golpe mais convincente. Confirme por outro canal.

## Ataques a sistemas
• Negação de serviço (DoS): sobrecarrega. Distribuída (DDoS): muitas origens.
• Força bruta: testa muitas senhas.
• Reuso de credenciais: testa senhas vazadas de outro site.
• Interceptação: alguém se põe entre as duas pontas.
• Pharming: leva ao site falso mesmo com endereço certo.

## Defesa
Atualização, antivírus, firewall (filtra tráfego), dois fatores, cópia fora da rede e treinamento.
No golpe, olhe: remetente, endereço real do link, urgência, pedido de senha ou pagamento, anexo inesperado.
No ransomware: isolar a máquina da rede, avisar a equipe, preservar evidência e restaurar de cópia limpa. Pagar não garante retorno.

## Questões
Q: Um programa se espalhou por toda a rede sem que ninguém abrisse arquivo. Outro parecia uma calculadora, mas roubava senhas. São, respectivamente,
- verme e rootkit. :: Rootkit esconde a presença do invasor.
+ verme e cavalo de Troia. :: Um se propaga sozinho. O outro finge ser útil.
- cavalo de Troia e verme. :: Inverte os tipos.
- vírus e cavalo de Troia. :: O vírus depende de execução do hospedeiro.
- bot e ransomware. :: Não houve pedido de resgate.
E: Sozinho: verme. Disfarçado: cavalo de Troia.

Q: Uma diretora recebeu mensagem que citava seu projeto atual e pedia transferência urgente em nome do presidente. O ataque é melhor descrito como
- verme de rede com cópia automática. :: Não se trata de programa que se propaga.
- força bruta contra a senha dela. :: Não houve teste de senhas.
- negação de serviço distribuída. :: Não há sobrecarga de sistema.
+ phishing dirigido a alvo de alto cargo. :: É a forma chamada de whaling.
- phishing em massa, sem alvo definido. :: A mensagem trazia dados dela.
E: Quanto mais pessoal a isca, mais perigoso o golpe.

Q: Um computador passou a mostrar aviso de arquivos cifrados e pedido de pagamento. A primeira medida é
- reenviar os arquivos por e-mail aos colegas. :: Pode espalhar o problema.
- ligar a ele o disco com a cópia de segurança. :: A cópia também seria cifrada.
- pagar logo, antes que o preço suba. :: Não garante o retorno dos dados.
+ isolar a máquina da rede e avisar a equipe. :: Evita que o ataque se espalhe.
- formatar a máquina sem registrar nada. :: Destrói evidências.
E: Isole, avise, preserve, restaure.

Q: O site de um órgão caiu porque milhares de máquinas invadidas enviaram pedidos ao mesmo tempo. O ataque e o conjunto de máquinas são, respectivamente,
- força bruta e botnet. :: Não se testaram senhas.
- DDoS e rootkit. :: Rootkit esconde a invasão.
+ DDoS e botnet. :: Sobrecarga de muitas origens, feita por rede de robôs.
- phishing e botnet. :: Não houve isca.
- DoS e firewall. :: Firewall é defesa.
E: Muitas origens: distribuído.

Q: Uma pessoa sem crachá, com as mãos cheias de caixas, pediu a um servidor que segurasse a porta de área restrita. A conduta correta é
- permitir a entrada, se ela souber o nome do chefe. :: O nome pode vir de fonte pública.
- emprestar o próprio crachá por alguns minutos. :: O crachá é pessoal.
- deixá-la entrar e avisar no dia seguinte. :: O dano já pode ter ocorrido.
- segurar a porta, pois recusar seria falta de educação. :: Abre a área a estranhos.
+ pedir a identificação e levá-la à recepção. :: A técnica explora a gentileza para entrar de carona.
E: Gentileza sim, acesso sem identificação não.

Q: Sobre ameaças digitais, considere:\nI. No reuso de credenciais, usam-se senhas vazadas de outros serviços.\nII. O firewall impede que o usuário seja enganado por telefone.\nIII. Uma voz conhecida ao telefone não basta para confirmar um pedido de pagamento.\nEstá correto o que se afirma em
- I, apenas. :: A III também está certa.
- II e III, apenas. :: A II está errada.
- I, II e III. :: A II está errada.
- I e II, apenas. :: A II está errada.
+ I e III, apenas. :: O firewall filtra tráfego de rede e não impede engano por voz.
E: Confirme por outro canal.

## Flashcards
F: Vírus e verme?
V: Vírus precisa de hospedeiro e execução. Verme se espalha sozinho.
F: O que o ransomware faz?
V: Bloqueia ou cifra dados e pede resgate.
F: Vishing e smishing?
V: Golpe por voz e por mensagem de texto.
F: DDoS?
V: Ataque de sobrecarga vindo de muitas origens.
F: Primeira medida contra ransomware?
V: Isolar a máquina da rede e avisar a equipe.
