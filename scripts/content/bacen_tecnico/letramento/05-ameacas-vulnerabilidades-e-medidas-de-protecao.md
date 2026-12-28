# 05. Ameaças, vulnerabilidades e medidas de proteção
@ Letramento 2.5 a 2.7. Malware, ransomware, phishing, engenharia social e ataques cibernéticos; antivírus, firewall, criptografia, backup e atualizações; armazenamento, compartilhamento e transmissão segura.

## Ameaça, vulnerabilidade e risco
• Vulnerabilidade: a fraqueza. Sistema sem atualização.
• Ameaça: o que pode explorar a fraqueza. Um criminoso, um vírus, uma enchente.
• Risco: a chance de isso ocorrer combinada com o dano.

## Os ataques mais cobrados
• Vírus: precisa de um arquivo hospedeiro e da ação do usuário.
• Worm: espalha-se sozinho pela rede.
• Cavalo de Troia: parece útil, mas esconde função maliciosa.
• Spyware: espiona. O keylogger grava o que se digita.
• Ransomware: bloqueia ou cifra os dados e exige resgate.
• Phishing: mensagem falsa para obter dados. Dirigido a uma pessoa certa, é spear phishing.
• Engenharia social: manipula pessoas, e não máquinas.
• Negação de serviço (DDoS): sobrecarrega o serviço até cair.

## Medidas de proteção
• Antivírus: detecta e remove programas maliciosos.
• Firewall: filtra o tráfego de rede conforme regras. Não remove vírus de arquivos.
• Atualização: corrige falhas conhecidas.
• Backup: cópia para recuperar. Completo copia tudo. Incremental copia o que mudou desde a última cópia. Diferencial copia o que mudou desde a última completa.
• Regra 3-2-1: três cópias, em dois tipos de mídia, uma fora do local.

Contra ransomware, a cópia precisa estar isolada da rede e ser testada.

## Criptografia
• Simétrica: a mesma chave cifra e decifra.
• Assimétrica: par de chaves. Para sigilo, cifra-se com a pública do destinatário, e ele abre com a sua privada.
• Assinatura digital: o autor assina com a sua chave privada, e todos conferem com a pública. Garante autoria e integridade, e não sigilo.

O cadeado do navegador (HTTPS) diz que a transmissão é cifrada. Não garante que o site seja honesto.

## Questões
Q: Um servidor recebeu mensagem que parecia vir da área de TI, com pedido urgente para “validar a senha” em um endereço parecido com o do órgão. Ele informou a senha. O golpe descrito é
- força bruta, que testa muitas senhas. :: A senha foi entregue pela vítima, e não adivinhada.
- worm, que se espalha sozinho pela rede. :: O ataque dependeu de enganar a pessoa.
+ phishing, que usa mensagem falsa para obter dados. :: Reúne imitação de fonte confiável, urgência e página falsa.
- negação de serviço, que sobrecarrega o sistema. :: O sistema não saiu do ar.
- ransomware, que cifra os dados e pede resgate. :: Não houve bloqueio de dados nem pedido de resgate.
E: Urgência, imitação e link parecido: sinais de phishing.

Q: Um órgão foi atingido por ransomware. As cópias de segurança estavam em uma pasta de rede ligada permanentemente aos computadores e também foram cifradas. A medida que teria preservado a recuperação é
- pagar o resgate assim que o ataque começa. :: Não garante a recuperação e estimula o crime.
- aumentar a frequência das cópias na mesma pasta. :: Mais cópias no mesmo lugar seriam cifradas também.
+ manter ao menos uma cópia isolada da rede e testada. :: O programa malicioso não alcança a cópia desconectada.
- trocar a senha do antivírus todos os meses. :: Não protege as cópias ligadas à rede.
- usar cópia incremental, em vez de completa. :: O tipo de cópia não a protege do ataque.
E: Cópia que o ataque alcança não é proteção.

Q: O sistema de cópias de um órgão faz cópia completa aos domingos e, nos demais dias, incremental. O disco falhou na quarta-feira, depois da cópia do dia. Para restaurar tudo, são necessárias as cópias
- de segunda, terça e quarta, apenas. :: Faltaria a base, que é a completa.
- de domingo, apenas. :: Perderia as mudanças de segunda a quarta.
+ de domingo, segunda, terça e quarta. :: Cada incremental guarda só o que mudou desde a cópia anterior.
- de domingo e quarta, apenas. :: Bastaria se as diárias fossem diferenciais.
- de quarta, apenas. :: Ela contém só as mudanças do último dia.
E: Incremental: completa mais todas as seguintes. Diferencial: completa mais a última.

Q: Ana quer enviar a Bruno um documento que só ele possa ler. Usando criptografia assimétrica, Ana deve cifrar o documento com a chave
- privada de Ana. :: Qualquer um com a pública de Ana abriria. Serve para assinatura.
+ pública de Bruno. :: Só a chave privada de Bruno consegue abrir.
- pública de Ana. :: Só Ana conseguiria abrir.
- privada de Bruno. :: Ana não pode ter essa chave.
- simétrica compartilhada em mensagem aberta. :: Não é assimétrica, e a chave ficaria exposta.
E: Sigilo: pública do destinatário. Assinatura: privada do autor.

Q: Sobre ferramentas de proteção, considere:\nI. O firewall filtra o tráfego de rede segundo regras definidas.\nII. O antivírus dispensa a atualização do sistema operacional.\nIII. O HTTPS cifra a transmissão, mas não garante que o site seja honesto.\nEstá correto o que se afirma em
- I, apenas. :: A III também está certa.
- I e II, apenas. :: A II está errada.
- I, II e III. :: A II está errada.
- II e III, apenas. :: Uma medida não dispensa a outra.
+ I e III, apenas. :: O antivírus não corrige as falhas do sistema, que a atualização corrige.
E: As medidas se somam. Nenhuma substitui as outras.

Q: Um programa gratuito de “limpeza” funcionava como prometido, mas, sem avisar, abria acesso remoto ao computador. Ele é classificado como
- phishing. :: É mensagem falsa para obter dados, e não um programa instalado.
+ cavalo de Troia. :: Parece útil e esconde função maliciosa.
- ransomware. :: Cifra ou bloqueia dados e pede resgate.
- worm. :: Espalha-se sozinho, sem precisar enganar o usuário.
- firewall. :: É ferramenta de proteção de rede.
E: Cavalo de Troia engana pela aparência útil.

Q: Uma porta destrancada na sala de servidores, um possível invasor e a chance de furto com seu prejuízo são, respectivamente, exemplos de
- ameaça, vulnerabilidade e risco. :: Trocou a fraqueza com quem a explora.
- ameaça, risco e vulnerabilidade. :: Nenhum dos três está no lugar certo.
- vulnerabilidade, risco e ameaça. :: O invasor é a ameaça.
+ vulnerabilidade, ameaça e risco. :: A fraqueza, quem pode explorá-la e a combinação de chance e dano.
- risco, ameaça e vulnerabilidade. :: A porta é a fraqueza, e não a chance de dano.
E: Vulnerabilidade é interna. Ameaça a explora. Risco é a chance com o dano.

## Flashcards
F: Vírus ou worm: qual se espalha sozinho?
V: O worm.
F: Backup incremental ou diferencial?
V: Incremental: mudanças desde a última cópia. Diferencial: desde a última completa.
F: Para sigilo com chaves assimétricas, qual se usa para cifrar?
V: A chave pública do destinatário.
F: O que a assinatura digital garante?
V: Autoria e integridade. Não garante sigilo.
F: O que é a regra 3-2-1?
V: Três cópias, em dois tipos de mídia, com uma fora do local.
