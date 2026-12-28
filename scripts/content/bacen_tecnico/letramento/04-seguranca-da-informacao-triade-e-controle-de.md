# 04. Segurança da informação: tríade e controle de acesso
@ Letramento 2.1 a 2.4. Conceitos e objetivos da segurança da informação; confidencialidade, integridade e disponibilidade; autenticação, autorização, controle de acesso e privilégios; senhas, autenticação multifator e biometria.

## A tríade
• Confidencialidade: só acessa quem tem autorização.
• Integridade: o dado está exato e completo e não foi alterado sem autorização.
• Disponibilidade: o dado está acessível quando é preciso.

Outros objetivos: autenticidade (a origem é quem diz ser) e irretratabilidade, ou não repúdio (o autor não pode negar o que fez).

## Quem é e o que pode
1. Identificação: dizer quem é (login).
2. Autenticação: provar que é (senha, token, digital).
3. Autorização: definir o que pode fazer.
4. Registro: guardar o que foi feito.

A autenticação vem antes da autorização. Entrar no sistema não dá acesso a tudo.

## Fatores e senhas
• Algo que se sabe: senha, PIN.
• Algo que se tem: token, celular, cartão.
• Algo que se é: digital, rosto.

Multifator exige fatores de tipos diferentes. Senha mais PIN é um só tipo. Senha mais código no celular são dois.
Boa senha é longa, diferente em cada serviço e guardada em gerenciador. A biometria é prática, mas não pode ser trocada se vazar.

## Privilégios
• Menor privilégio: só o acesso necessário à função.
• Segregação de funções: quem pede não aprova.
• Perfil por função: o acesso vem do cargo, e não da pessoa. Ao mudar de setor, o acesso antigo deve sair.

## Questões
Q: Um arquivo de pagamentos foi alterado por alguém sem autorização, que trocou o número de uma conta. O sistema não saiu do ar, e ninguém de fora viu o arquivo. O princípio violado de modo direto foi a
- irretratabilidade. :: Trata de não poder negar a autoria.
- confidencialidade. :: O caso informa que não houve exposição a terceiros. O dano foi a alteração.
- portabilidade. :: Não é princípio da tríade.
- disponibilidade. :: O sistema continuou acessível.
+ integridade. :: O conteúdo deixou de ser exato por alteração indevida.
E: Alterou sem autorização: integridade. Viu sem autorização: confidencialidade. Não conseguiu acessar: disponibilidade.

Q: Para entrar em um sistema, o servidor digita a senha e, em seguida, um código gerado em um aplicativo do seu celular. Esse acesso é um exemplo de autenticação
+ multifator, pois combina algo que se sabe com algo que se tem. :: A senha e o aparelho são de tipos diferentes.
- biométrica, pois depende de um objeto pessoal. :: Biometria usa característica do corpo ou do comportamento.
- por autorização, pois define o que o servidor pode fazer. :: Autorização é a etapa seguinte.
- multifator, pois exige dois segredos memorizados. :: O código não é memorizado: vem do aparelho.
- de fator único, pois os dois elementos são digitados. :: O que importa é o tipo do fator, e não o modo de informar.
E: Multifator: tipos diferentes de prova.

Q: Joana foi transferida da área de compras para o arquivo e manteve, por meses, a permissão para aprovar pedidos de compra. O princípio desrespeitado e a medida corretiva são, respectivamente,
+ menor privilégio e revisão periódica dos acessos. :: Ela tinha acesso além do que a função atual exige.
- disponibilidade e aumento do número de servidores. :: Não houve falta de acesso ao sistema.
- confidencialidade e troca mensal de senha. :: Trocar a senha mantém a permissão indevida.
- integridade e cópia de segurança diária. :: A cópia não corrige permissões em excesso.
- irretratabilidade e registro dos acessos. :: Registrar ajuda a apurar, mas não retira o excesso.
E: Mudou a função, muda o acesso.

Q: No acesso a um sistema, ocorrem as etapas: (1) o sistema confere a digital do usuário; (2) o usuário informa sua matrícula; (3) o sistema libera só a consulta, e não a edição. As etapas são, respectivamente,
- autorização, identificação e autenticação. :: Liberar a consulta é a autorização.
- identificação, autorização e registro. :: Nenhuma etapa descreve o registro das ações.
+ autenticação, identificação e autorização. :: Conferir a digital prova quem é, informar a matrícula identifica, e liberar a consulta autoriza.
- autenticação, autorização e identificação. :: Informar a matrícula é identificar-se.
- identificação, autenticação e autorização. :: Trocou as duas primeiras.
E: Quem diz ser, prova que é, o que pode fazer.

Q: Considere as práticas a seguir.\nI. Usar a mesma senha forte em todos os serviços.\nII. Adotar senha longa, com várias palavras, e guardá-la em gerenciador de senhas.\nIII. Emprestar a senha a um colega de confiança durante as férias.\nÉ boa prática de segurança o que se descreve em
- I, apenas. :: Se um serviço vaza, todos ficam expostos.
- I, II e III. :: Só a II é boa prática.
- I e II, apenas. :: Repetir a senha é má prática, mesmo que ela seja forte.
- II e III, apenas. :: A senha é pessoal. O substituto deve ter acesso próprio.
+ II, apenas. :: Senha longa e bem guardada resiste mais a tentativas.
E: Senha é única por serviço, pessoal e longa.

Q: Uma desvantagem própria da biometria, em comparação com a senha, é que
- ela dispensa a proteção dos dados coletados. :: É dado pessoal sensível, e exige mais proteção.
- ela não serve para compor autenticação multifator. :: Serve, como “algo que se é”.
- ela identifica o usuário, mas não o autentica. :: Pode servir às duas finalidades.
+ a característica não pode ser trocada se o registro vazar. :: Senha se troca. Digital, não.
- a pessoa pode esquecê-la com facilidade. :: Esse é problema da senha.
E: Biometria é prática, mas não se substitui depois de um vazamento.

## Flashcards
F: O que é a tríade CID?
V: Confidencialidade, integridade e disponibilidade.
F: Autenticação ou autorização?
V: Autenticação prova quem é. Autorização define o que pode fazer.
F: Senha mais PIN é multifator?
V: Não. Os dois são “algo que se sabe”.
F: O que é o princípio do menor privilégio?
V: Dar só o acesso necessário à função.
F: O que é irretratabilidade?
V: O autor não consegue negar que praticou o ato.
