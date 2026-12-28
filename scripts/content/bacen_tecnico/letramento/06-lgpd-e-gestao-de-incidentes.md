# 06. LGPD e gestão de incidentes
@ Letramento 2.8 e 2.9. Proteção de dados pessoais e princípios da LGPD; gestão de incidentes de segurança, medidas preventivas e corretivas.

## Conceitos da LGPD (Lei nº 13.709/2018)
• Dado pessoal: ligado a pessoa natural identificada ou identificável.
• Dado sensível: origem racial ou étnica, convicção religiosa, opinião política, filiação a sindicato, saúde, vida sexual, dado genético ou biométrico.
• Dado anonimizado: não permite identificar a pessoa com meios razoáveis. Em regra, fica fora da lei.
• Titular: a pessoa a quem os dados se referem.
• Controlador: decide sobre o tratamento.
• Operador: trata os dados em nome do controlador.
• Encarregado: canal entre controlador, titulares e ANPD.

A lei não protege dados de pessoa jurídica.

## Princípios do art. 6º
• Finalidade: propósito legítimo, específico e informado.
• Adequação: uso compatível com a finalidade.
• Necessidade: o mínimo de dados.
• Livre acesso, qualidade dos dados e transparência.
• Segurança: medidas de proteção.
• Prevenção: evitar o dano antes que ocorra.
• Não discriminação.
• Responsabilização e prestação de contas: demonstrar que cumpre.

## Consentimento e poder público
O consentimento é uma das bases legais, e não a única. O órgão público pode tratar dados para executar políticas públicas e cumprir obrigação legal, sem pedir consentimento. Deve informar a finalidade e usar só o necessário.

## Incidente de segurança
Incidente é um evento que afeta a segurança da informação: vazamento, invasão, perda.
Etapas: preparar, detectar e analisar, conter, erradicar, recuperar e aprender.
• Preventiva: age antes. Treinar, atualizar, limitar acesso.
• Corretiva: age depois. Isolar a máquina, restaurar a cópia, trocar senhas.

Se houver risco ou dano relevante aos titulares, o controlador comunica à ANPD e ao titular (art. 48). O usuário que percebe o incidente deve avisar logo e preservar as provas.

## Questões
Q: Para a visita guiada a um órgão, o formulário pede nome, documento, religião e estado de saúde. A finalidade declarada é controlar a entrada no prédio. Quanto à religião e à saúde, a coleta fere de modo mais direto o princípio
- da transparência, pois a finalidade do formulário não foi declarada. :: A finalidade foi informada.
- da qualidade, pois os dados podem estar desatualizados. :: O problema é coletar demais, e não a exatidão.
- da responsabilização, pois falta autorização judicial. :: A lei não exige autorização judicial para isso.
- do livre acesso, pois o visitante não pode consultar os dados. :: Nada se diz sobre negar consulta.
+ da necessidade, pois os dados passam do mínimo exigido. :: Para controlar a entrada, religião e saúde não são necessárias.
E: Necessidade: só o mínimo para a finalidade.

Q: Um órgão público contrata uma empresa para guardar e processar os dados dos seus servidores, conforme instruções do órgão. Pela LGPD, o órgão, a empresa e os servidores são, respectivamente,
- controlador, encarregado e titulares. :: O encarregado é o canal de comunicação, e não quem processa os dados.
- encarregado, operador e titulares. :: O órgão decide sobre o tratamento, logo é controlador.
- titular, operador e controladores. :: Titular é a pessoa a quem os dados se referem.
- operador, controlador e titulares. :: Quem decide sobre o tratamento é o controlador.
+ controlador, operador e titulares. :: O órgão decide, a empresa executa, e os dados se referem aos servidores.
E: Controlador decide. Operador executa. Titular é a pessoa.

Q: Um cidadão exige que a secretaria de um órgão apague seus dados de um cadastro exigido por lei, com o argumento de que nunca deu consentimento. É correto afirmar que
- os dados devem ser apagados, pois todo tratamento depende de consentimento. :: A lei prevê outras bases além dele.
+ a obrigação legal permite o tratamento sem consentimento. :: O consentimento é uma entre várias bases legais.
- o órgão pode usar os dados para qualquer finalidade. :: O uso continua limitado à finalidade.
- os dados só são protegidos se forem sensíveis. :: A lei protege todo dado pessoal.
- a LGPD não se aplica a órgãos públicos. :: Aplica-se, com regras próprias.
E: Consentimento não é a única base legal.

Q: São exemplos de dado pessoal sensível, segundo a LGPD,
- o estado de saúde e o CNPJ da empresa. :: Saúde é sensível, mas CNPJ é de pessoa jurídica.
- a opinião política e a profissão. :: A opinião política é sensível. A profissão, não.
- o número do CPF e o telefone. :: São dados pessoais comuns, embora mereçam cuidado.
+ a filiação a sindicato e a impressão digital. :: Estão na lista legal: filiação sindical e dado biométrico.
- o endereço residencial e o salário. :: São dados pessoais comuns.
E: A lista dos sensíveis é da lei. Dado íntimo ou financeiro não entra só por ser delicado.

Q: Um servidor percebe que seu computador abre janelas estranhas e que arquivos estão mudando de nome. A conduta inicial adequada é
+ desligar o computador da rede e avisar a equipe de segurança. :: Contém o avanço e aciona quem sabe tratar, com as provas preservadas.
- esperar o fim do dia para confirmar o problema. :: O atraso permite que o ataque se espalhe.
- enviar os arquivos aos colegas para comparação. :: Pode espalhar o programa malicioso.
- apagar os arquivos alterados e seguir o trabalho. :: Destrói provas e não interrompe o ataque.
- formatar o computador por conta própria. :: Perde as provas e pode não eliminar a causa.
E: Conter, comunicar e preservar provas.

Q: Classifique como preventiva (P) ou corretiva (C) cada medida.\n( ) Treinar servidores para reconhecer mensagens falsas.\n( ) Restaurar o sistema a partir da cópia de segurança depois de um ataque.\n( ) Aplicar atualizações de segurança assim que são publicadas.\nA sequência correta é
- P, P e P. :: Restaurar ocorre depois do dano.
- C, P e C. :: As três classificações estão invertidas.
+ P, C e P. :: Treinar e atualizar evitam. Restaurar corrige depois.
- P, C e C. :: Atualizar evita a exploração da falha.
- C, C e P. :: Treinar vem antes do incidente.
E: Antes do dano: preventiva. Depois: corretiva.

Q: Houve vazamento de dados de saúde de servidores, com risco relevante de discriminação. Pela LGPD, o controlador deve
- manter sigilo sobre o fato para não ampliar o dano. :: A comunicação permite que os titulares se protejam.
- comunicar aos titulares só depois de ordem judicial. :: O dever decorre da lei, sem ordem judicial.
+ comunicar o fato à ANPD e aos titulares. :: É o que prevê o art. 48, quando há risco ou dano relevante.
- comunicar apenas à empresa que opera o sistema. :: O operador não substitui a autoridade nem os titulares.
- comunicar apenas se houver prova de prejuízo financeiro. :: Basta o risco ou dano relevante.
E: Risco relevante: avise a autoridade e as pessoas atingidas.

## Flashcards
F: Controlador ou operador?
V: Controlador decide sobre o tratamento. Operador trata em nome dele.
F: O que diz o princípio da necessidade?
V: Usar só o mínimo de dados para a finalidade.
F: A LGPD protege dados de pessoa jurídica?
V: Não. Só de pessoa natural.
F: Etapas do tratamento de um incidente?
V: Preparar, detectar e analisar, conter, erradicar, recuperar e aprender.
F: Quando comunicar um incidente à ANPD e ao titular?
V: Quando puder causar risco ou dano relevante aos titulares.
