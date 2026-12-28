# 07. Dados e IA em supervisão, regulação e riscos
@ 8 Aplicações de dados e IA em supervisão, regulação, fiscalização, riscos, estabilidade financeira, políticas públicas e processos institucionais; cultura orientada a dados, colaboração multidisciplinar e gestão da mudança.

## Onde os dados entram
• SupTech: tecnologia usada pelo supervisor.
• RegTech: tecnologia usada pela instituição para cumprir normas.
• Supervisão baseada em risco: mais esforço onde o risco e o impacto são maiores.
• Alerta antecipado: indicadores que sinalizam o problema antes da crise.
• Teste de estresse: efeito de um cenário severo sobre capital e liquidez.
• Análise de redes: quem está ligado a quem e por onde o contágio passa.

Microprudencial: solidez de cada instituição. Macroprudencial: estabilidade do sistema como um todo.

## Cuidados com o modelo que escolhe
Se o modelo só aprende com quem já foi fiscalizado, ele repete o padrão antigo. É o viés de seleção. Reserve parte das inspeções para uma amostra aleatória.

O alerta não é prova. Ele orienta a investigação, que segue o devido processo.

Falso negativo é o risco não visto. Falso positivo consome equipe. O limiar depende do custo de cada um.

## Cultura e mudança
Cultura orientada a dados: a decisão considera a evidência, mesmo quando contraria a opinião do chefe. Não é ter muitos painéis.

Equipes multidisciplinares juntam negócio, dados, tecnologia e jurídico desde o início.

Na mudança: explique o motivo, envolva os afetados, capacite, comece com um piloto e mostre resultados. Resistência é informação, e não só obstáculo.

## Questões
Q: Um banco contratou uma ferramenta que verifica se os seus relatórios atendem às normas. O supervisor, por sua vez, passou a usar um algoritmo que lê esses relatórios e aponta inconsistências. As soluções são exemplos, respectivamente, de
- RegTech e FinTech. :: O algoritmo do supervisor não oferece serviço financeiro.
- SupTech e SupTech. :: A ferramenta do banco serve ao regulado.
+ RegTech e SupTech. :: A primeira ajuda o regulado a cumprir. A segunda ajuda o supervisor.
- FinTech e RegTech. :: O algoritmo do supervisor não serve ao cumprimento pelo regulado.
- SupTech e RegTech. :: Os conceitos estão trocados.
E: Pergunte quem usa: supervisor é Sup, regulado é Reg.

Q: Um modelo escolhe as instituições a inspecionar e foi treinado só com inspeções passadas, que se concentravam em bancos grandes. As cooperativas quase nunca são indicadas. A medida que melhor corrige essa limitação é
- retirar do modelo a informação sobre o porte. :: Não cria dados sobre quem nunca foi inspecionado.
+ incluir inspeções aleatórias para obter dados novos. :: Gera informação sobre grupos pouco observados e reduz o viés de seleção.
- aceitar o resultado, pois cooperativas são seguras. :: Não há evidência: quase não foram inspecionadas.
- reduzir pela metade o número total de inspeções. :: Diminui a informação disponível.
- treinar o modelo outra vez com as mesmas inspeções. :: Repetiria o padrão dos dados antigos.
E: Quem não é observado parece não ter problema.

Q: Um algoritmo deu a uma instituição a nota máxima de risco de fraude. Com base apenas na nota, um servidor propôs aplicar multa. A conduta correta é
- divulgar a nota ao mercado, para prevenir novas fraudes. :: Causaria dano sem apuração.
- aplicar a multa pela metade, em razão da incerteza do modelo. :: Reduzir o valor não supre a falta de prova.
- descartar a nota, pois algoritmos não servem à fiscalização. :: Podem orientar a priorização.
- aplicar a multa, pois a nota máxima dispensa outras provas. :: O modelo estima probabilidade, e não comprova o fato.
+ usar a nota para abrir a apuração, com direito de defesa. :: O alerta orienta o trabalho, mas a sanção exige prova e processo.
E: Risco alto não é culpa. O modelo aponta, e o processo decide.

Q: Em um sistema, os bancos A, B e C cumprem todos os limites individuais. Os três, porém, têm grande exposição ao mesmo fundo, e a quebra dele afetaria todos ao mesmo tempo. A preocupação descrita é de natureza
+ macroprudencial, pois envolve o risco do sistema como um todo. :: A exposição comum pode gerar perda conjunta.
- microprudencial, pois cada banco descumpriu o seu limite individual. :: O enunciado diz que os limites foram cumpridos.
- consumerista, pois os clientes do fundo não foram bem informados. :: O enunciado não trata disso.
- operacional, pois a falha decorre dos sistemas internos de cada banco. :: O risco vem da exposição comum.
- concorrencial, pois os bancos disputam os mesmos clientes no mercado. :: Não se trata de concorrência.
E: Árvores saudáveis não garantem a floresta.

Q: No alerta de fraude, deixar passar uma fraude custa, em média, R$ 50 mil, e investigar um caso normal custa R$ 500. A equipe quer escolher o limiar de alerta. Considerando só esses custos, a escolha deve
- aceitar mais falsos negativos para reduzir os falsos positivos. :: Aumentaria o erro mais caro.
+ aceitar mais falsos positivos para reduzir os falsos negativos. :: O erro de não ver a fraude custa cem vezes mais.
- igualar a quantidade de falsos positivos e falsos negativos. :: Quantidades iguais não significam custos iguais.
- manter o limiar em 0,5, que é o valor neutro do modelo. :: O limiar deve refletir os custos.
- maximizar a acurácia, que já considera o custo dos erros. :: A acurácia trata os dois erros da mesma forma.
E: O melhor limiar depende do preço de cada erro.

Q: Um órgão comprou uma plataforma cara e criou 200 painéis. Nas reuniões, porém, as decisões continuam sendo tomadas pela opinião de quem tem o cargo mais alto. O caso mostra que a cultura orientada a dados depende, sobretudo,
- da troca da plataforma por outra com mais recursos visuais. :: O problema não é a ferramenta.
- da contratação de cientistas para substituir os gestores. :: Dados apoiam os gestores, e não os substituem.
+ do uso da evidência na decisão, a começar pela liderança. :: Ferramenta e painel não mudam o modo de decidir.
- da quantidade de painéis disponíveis para cada servidor. :: Já há 200, e nada mudou.
- da proibição de opiniões nas reuniões de diretoria. :: Experiência e evidência se completam.
E: Pergunte quantas decisões mudaram por causa dos dados.

Q: Uma equipe técnica desenvolveu, sozinha, um modelo de triagem e o apresentou pronto. Os fiscais o rejeitaram, dizendo que ele ignora situações comuns no trabalho. A forma mais adequada de conduzir a mudança é
- tornar o uso obrigatório, pois a resistência é natural. :: Ignora uma crítica que pode ser correta.
- substituir os fiscais por servidores mais novos. :: Não corrige a falha apontada.
- abandonar o projeto, pois os usuários já o rejeitaram. :: A crítica indica o que melhorar.
+ rever o modelo com os fiscais e testá-lo em um piloto. :: Aproveita o conhecimento de quem faz e gera confiança com resultados.
- repetir a apresentação com linguagem mais técnica. :: O problema está no modelo e no processo.
E: Resistência pode ser aviso de defeito. Escute antes de impor.

Q: Sobre dados na supervisão, avalie as afirmativas a seguir.\nI. O teste de estresse prevê a próxima crise e a sua data.\nII. A supervisão baseada em risco distribui o esforço de forma igual entre as instituições.\nIII. A análise de redes ajuda a identificar instituições cuja falha afetaria muitas outras.\nEstá correto o que se afirma em
- I, apenas. :: O teste mede o efeito de um cenário hipotético.
- II, apenas. :: O esforço é maior onde há mais risco e impacto.
+ III, apenas. :: Mostra ligações e possíveis caminhos de contágio.
- I e III, apenas. :: A I é falsa.
- II e III, apenas. :: A II é falsa.
E: Estresse responde “e se”. Não responde “quando”.

## Flashcards
F: SupTech ou RegTech?
V: Supervisor; regulado.
F: Micro ou macroprudencial?
V: Solidez de cada instituição; estabilidade do sistema.
F: Como reduzir o viés de seleção na escolha de inspeções?
V: Reservar parte delas para uma amostra aleatória.
F: Alerta de modelo é prova?
V: Não. Ele orienta a apuração.
