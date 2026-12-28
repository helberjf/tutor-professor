# 05. Segurança da informação e comportamento seguro
@ Segurança 5 Segurança da informação: comportamento seguro do usuário; gestão de riscos de segurança da informação e comunicações.

## Propriedades
• Confidencialidade: só vê quem pode.
• Integridade: não foi alterado sem autorização.
• Disponibilidade: está acessível quando preciso.
• Autenticidade: a origem é verdadeira.
• Não repúdio: o autor não pode negar o ato.

## Senha e acesso
Senha longa, única em cada serviço, guardada em gerenciador. Nunca compartilhada.
Fatores: o que se sabe (senha), o que se tem (celular, token), o que se é (biometria). Autenticação em dois fatores exige fatores diferentes: duas senhas não contam.
• Autenticar: provar quem é. • Autorizar: definir o que pode fazer. • Auditar: registrar o que fez.
Menor privilégio: só o acesso necessário. Mudou de setor ou saiu, revisa-se o acesso.

## No dia a dia
Bloquear a tela ao sair. Mesa limpa. Não usar pen drive desconhecido. Atualizar o sistema. Desconfiar de urgência. Usar rede privada virtual em rede pública. Enviar dado do trabalho só por canal oficial. Relatar incidente logo, mesmo se foi erro próprio.

## Criptografia em duas linhas
• Simétrica: a mesma chave cifra e decifra.
• Assimétrica: par de chaves. Para sigilo, cifra-se com a chave pública do destinatário. Para assinar, usa-se a chave privada do autor.
Resumo criptográfico (hash) verifica integridade, e não esconde o conteúdo.

## Cópia de segurança
Regra 3-2-1: três cópias, dois tipos de mídia, uma fora do local. Teste a restauração.
• Completa: tudo. • Incremental: o que mudou desde a última cópia de qualquer tipo. • Diferencial: o que mudou desde a última completa.

## Questões
Q: Um arquivo foi lido por quem não tinha permissão, e outro ficou fora do ar por horas. As propriedades violadas são, respectivamente,
- autenticidade e integridade. :: Não se trata da origem.
- integridade e disponibilidade. :: O primeiro arquivo não foi alterado.
+ confidencialidade e disponibilidade. :: Acesso indevido e falta de acesso.
- confidencialidade e integridade. :: O segundo não foi alterado.
- disponibilidade e confidencialidade. :: Inverte os casos.
E: Viu sem poder, mudou sem poder, não conseguiu ver.

Q: Um sistema pede senha e, em seguida, código gerado no celular do usuário. Há dois fatores porque se combinam
+ algo que se sabe e algo que se tem. :: Senha e aparelho são de naturezas diferentes.
- duas coisas que se sabem. :: O código depende da posse do aparelho.
- duas coisas que se têm. :: Senha é conhecimento.
- algo que se é e algo que se tem. :: Não há biometria.
- algo que se sabe e algo que se é. :: O celular é posse.
E: Fatores diferentes, e não duas senhas.

Q: Marina quer enviar a Paulo mensagem que só ele leia, usando criptografia assimétrica. Ela deve cifrar com a chave
- simétrica pública. :: Não existe esse par na assimétrica.
+ pública de Paulo. :: Só a chave privada dele decifra.
- privada de Marina. :: Serve para assinar, e não para sigilo.
- pública de Marina. :: Só ela conseguiria decifrar.
- privada de Paulo. :: Só ele a possui.
E: Sigilo: chave pública de quem recebe.

Q: Um órgão faz cópia completa no domingo e, nos demais dias, copia tudo o que mudou desde o domingo. Na quinta-feira de manhã houve perda, e a última cópia foi na quarta. Para restaurar, são necessárias as cópias
- só de quarta. :: Falta a base completa.
- de segunda, terça e quarta. :: Falta a completa.
- de domingo, segunda, terça e quarta. :: Seria assim na incremental.
- só de domingo. :: Perderia as mudanças da semana.
+ de domingo e de quarta. :: Na diferencial, basta a completa e a última diferencial.
E: Diferencial: duas cópias. Incremental: todas desde a completa.

Q: Um servidor clicou em link suspeito e digitou sua senha. A conduta correta é
- esperar para ver se algo estranho acontece. :: Dá tempo ao atacante.
+ avisar logo a área de segurança e trocar a senha. :: A rapidez reduz o dano.
- apagar a mensagem e não contar a ninguém. :: Impede a resposta ao incidente.
- avisar somente os colegas mais próximos. :: A área responsável precisa agir.
- desligar o monitor e continuar no dia seguinte. :: Não protege a conta.
E: Errou? Avise já.

Q: Sobre segurança da informação, considere:\nI. O menor privilégio limita o acesso ao necessário para a função.\nII. O resumo criptográfico serve para ocultar o conteúdo de um arquivo.\nIII. Autenticar é definir o que o usuário pode fazer no sistema.\nEstá correto o que se afirma em
- I e III, apenas. :: A III descreve a autorização.
+ I, apenas. :: O resumo verifica integridade, e definir permissões é autorizar.
- II, apenas. :: O resumo não oculta conteúdo.
- I, II e III. :: Só a I está certa.
- I e II, apenas. :: A II está errada.
E: Autenticar: quem é. Autorizar: o que pode.

## Flashcards
F: Três propriedades básicas da segurança da informação?
V: Confidencialidade, integridade e disponibilidade.
F: Três tipos de fator de autenticação?
V: O que se sabe, o que se tem e o que se é.
F: Assinatura digital usa qual chave?
V: A privada do autor.
F: Regra 3-2-1?
V: Três cópias, dois tipos de mídia, uma fora do local.
F: Diferencial e incremental?
V: Diferencial: desde a completa. Incremental: desde a última cópia.
