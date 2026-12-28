# 10. Análise de sobrevivência
@ Análise de sobrevivência: censura, Kaplan-Meier, modelo de Cox.

## O que se mede
O tempo até um evento: inadimplência, encerramento de conta, saída do mercado.

• Função de sobrevivência S(t): probabilidade de o evento ainda não ter ocorrido após o tempo t. Começa em 1 e não aumenta.
• Função de risco h(t): taxa instantânea do evento em t, entre os que chegaram até t sem o evento.
• Mediana de sobrevivência: primeiro tempo em que S(t) chega a 0,5 ou menos. Pode não ser alcançada no estudo.

## Censura
Há censura quando se sabe apenas parte da informação sobre o tempo.

• À direita: o evento não ocorreu até o fim do estudo, ou a unidade deixou de ser acompanhada. Sabe-se que o tempo é maior que o observado.
• À esquerda: o evento ocorreu antes do primeiro registro.
• Intervalar: ocorreu entre duas observações.

Excluir os censurados ou tratar a censura como evento distorce o resultado, em geral subestimando a sobrevivência.

Os métodos usuais supõem censura não informativa: quem sai do estudo tem o mesmo risco futuro de quem fica, dadas as covariáveis.

## Kaplan-Meier
Estimador não paramétrico, em degraus. A cada tempo com evento:

S(t) = S anterior × (1 − eventos / em risco)

O censurado conta no grupo em risco até sair e reduz o denominador depois disso. Não provoca degrau.

Para comparar curvas de grupos: teste log-rank. H0: as funções de sobrevivência são iguais.

## Modelo de Cox
h(t | X) = h0(t) · e^(β1·X1 + ... + βk·Xk)

É semiparamétrico: h0(t) não recebe forma específica, e os efeitos das covariáveis são paramétricos.

e^β é a razão de riscos (hazard ratio):
• 1,5: risco instantâneo 50% maior;
• 0,6: risco 40% menor;
• 1: sem efeito.

Pressuposto central: riscos proporcionais. A razão de riscos entre dois grupos é constante no tempo. Curvas de sobrevivência que se cruzam indicam violação. Verifica-se com resíduos de Schoenfeld. Alternativas: estratificar ou incluir efeito que varia no tempo.

## Questões
Q: Um estudo acompanha, por 24 meses, contratos de crédito firmados no mesmo dia, para medir o tempo até a primeira inadimplência. Ao final, 60% dos contratos continuavam adimplentes. Para simplificar, um analista propõe calcular a média do tempo só com os 40% que ficaram inadimplentes. A avaliação correta da proposta é que ela
- é adequada, pois contratos sem evento não informam sobre o tempo. :: Eles informam que o tempo supera 24 meses.
+ subestima o tempo até a inadimplência, pois descarta os casos censurados à direita. :: Ficam só os contratos com evento precoce.
- superestima o tempo até a inadimplência, pois descarta os contratos mais longos. :: Descartar os mais longos reduz a média.
- é adequada, desde que os 60% recebam o valor de 24 meses como tempo do evento. :: Isso trataria a censura como evento e também subestimaria o tempo.
- é inadequada, pois os 60% são censurados à esquerda. :: O evento, se ocorrer, virá depois do estudo: a censura é à direita.
E: Censura à direita é informação parcial. Kaplan-Meier e Cox a aproveitam sem inventar a data do evento.

Q: Dez participantes de um arranjo são acompanhados a partir da adesão. No mês 2, um deles encerra a participação (evento). No mês 3, um deixa de ser acompanhado, sem evento (censura). No mês 4, dois encerram a participação. A estimativa de Kaplan-Meier para a sobrevivência logo após o mês 4 é
- 0,700. :: 7/10 trata o censurado como se estivesse no grupo até o fim.
- 0,600. :: Conta a censura do mês 3 como evento.
+ 0,675. :: (1 − 1/10) × (1 − 2/8) = 0,9 × 0,75.
- 0,750. :: Usa só o fator do mês 4.
- 0,900. :: É a estimativa até o mês 3, antes dos eventos do mês 4.
E: No mês 4 estão em risco 10 − 1 evento − 1 censura = 8. A censura não cria degrau, mas reduz o grupo em risco.

Q: Um modelo de Cox para o tempo até a inadimplência estimou razão de riscos de 0,6 para clientes que participaram de um programa de renegociação, em comparação com os que não participaram, com as demais variáveis constantes. A interpretação adequada é que, para os participantes,
- a probabilidade de inadimplência ao longo da vida é de 60%. :: A razão compara taxas e não é probabilidade.
- o tempo até a inadimplência é 40% maior, em média. :: Razão de riscos não se converte diretamente em tempo.
- o risco instantâneo é 60% menor em qualquer momento. :: A redução é de 1 − 0,6 = 40%.
+ o risco instantâneo é 40% menor em qualquer momento. :: É a leitura de e^β = 0,6 com riscos proporcionais.
- 40% dos clientes nunca ficarão inadimplentes. :: O modelo não estima fração de imunes.
E: O modelo de Cox compara riscos entre os que ainda não tiveram o evento, em cada instante.

Q: Ao comparar o tempo até o encerramento de contas em dois canais, as curvas de Kaplan-Meier se cruzam: o canal digital perde mais clientes no início e menos depois do primeiro ano. A equipe pretende resumir a diferença por uma única razão de riscos de um modelo de Cox com a variável canal. O principal problema é que
- o modelo de Cox não aceita variável explicativa binária. :: Aceita, e esse é um uso comum.
- o cruzamento indica censura informativa, que o modelo corrige automaticamente. :: Cruzamento não prova censura informativa, e o modelo não a corrige.
- o modelo exige que o risco de base tenha distribuição normal. :: O risco de base não recebe forma específica.
- as curvas só poderiam ser estimadas depois do ajuste do modelo. :: Kaplan-Meier não depende do modelo de Cox.
+ a razão de riscos muda no tempo, o que viola a proporcionalidade. :: Ela é maior que 1 no início e menor que 1 depois.
E: Uma razão única esconderia a inversão. É possível deixar o efeito variar no tempo ou analisar os períodos separadamente.

Q: O modelo de Cox é descrito como semiparamétrico em um parecer técnico, que o compara ao Kaplan-Meier e a modelos com distribuição de Weibull. A justificativa correta para o termo é que o modelo de Cox
+ deixa livre a forma do risco de base e especifica o efeito das covariáveis. :: h0(t) é não especificado, e e^(Xβ) é a parte paramétrica.
- especifica a forma do risco de base e deixa livre o efeito das covariáveis. :: Inverte as duas partes.
- usa metade dos dados para o risco de base e metade para os coeficientes. :: Todos os dados entram na estimação.
- dispensa qualquer pressuposto sobre os dados. :: Supõe riscos proporcionais e censura não informativa.
- não admite covariáveis, tal como o Kaplan-Meier. :: Admitir covariáveis é sua principal vantagem.
E: Kaplan-Meier é não paramétrico, Weibull é paramétrico e Cox fica entre os dois.

Q: Um órgão quer verificar se o tempo até a regularização de pendências difere entre instituições que receberam e que não receberam notificação eletrônica. Há observações censuradas à direita nos dois grupos, e nenhuma covariável adicional será usada. O procedimento mais adequado para testar a igualdade das curvas é
- teste t entre os tempos médios observados, com exclusão dos censurados. :: Excluir censurados enviesa a comparação.
- teste qui-quadrado entre as proporções regularizadas ao final. :: Ignora quando cada regularização ocorreu.
- comparação visual das medianas de Kaplan-Meier. :: Descreve, mas não testa hipótese.
+ teste log-rank. :: Compara eventos observados e esperados em cada tempo, com uso dos censurados.
- teste de Hausman. :: Compara estimadores em dados em painel.
E: O log-rank é o companheiro do Kaplan-Meier. Para ajustar por covariáveis, passa-se ao modelo de Cox.

Q: Uma coorte de 20 contratos é acompanhada desde a assinatura para estudar o tempo até a rescisão. No mês 3, ocorrem 2 rescisões. No mês 5, 3 contratos são transferidos para outra instituição e deixam de ser acompanhados, sem rescisão. No mês 8, ocorrem mais 3 rescisões. A estimativa de Kaplan-Meier da probabilidade de um contrato permanecer vigente após o mês 8 é
- 0,600. :: Conta as 3 transferências como rescisões: 12/20.
+ 0,720. :: (18/20) × (12/15), pois há 15 contratos em risco no mês 8.
- 0,750. :: Calcula 15/20 e ignora que os 3 transferidos já não estavam em risco.
- 0,765. :: Usa 20 no lugar de 15 como denominador do mês 8: 0,9 × 17/20.
- 0,800. :: É só o fator do mês 8, sem multiplicar pelo do mês 3.
E: A cada tempo com evento, multiplica-se a sobrevivência anterior por (1 − eventos/em risco). A censura não gera degrau, mas reduz o grupo em risco a partir dali.

Q: Um modelo de Cox foi usado para estudar o tempo até o primeiro atraso relevante em operações de crédito. A razão de riscos estimada para operações sem garantia, em relação às com garantia, foi 1,25. Parte das operações foi encerrada sem atraso.\nAvalie as afirmativas a seguir e assinale (V) para a verdadeira e (F) para a falsa.\n( ) O modelo exige que se especifique uma distribuição para o risco de base, como a de Weibull.\n( ) Em qualquer momento, o risco instantâneo de atraso é 25% maior nas operações sem garantia, mantidas as demais covariáveis.\n( ) As operações encerradas sem atraso contribuem para a estimação enquanto estavam em acompanhamento.\nAs afirmativas são, respectivamente,
- V – V – F. :: O risco de base fica livre no Cox, e os censurados contam no grupo em risco.
- V – F – V. :: Erra as duas primeiras: não há distribuição especificada, e 1,25 significa 25% a mais.
- F – V – F. :: Os censurados informam que o evento não ocorreu até a saída, logo a terceira é verdadeira.
+ F – V – V. :: Risco de base livre, razão de riscos constante e uso da informação dos censurados.
- F – F – V. :: A segunda é a leitura correta de uma razão de riscos de 1,25.
E: O Cox é semiparamétrico: não dá forma ao risco de base, mas supõe razão de riscos constante no tempo. A censura à direita traz informação parcial, que o método aproveita.

Q: Em um estudo sobre o tempo de permanência de clientes em carteiras digitais, com 36 meses de acompanhamento, 62% dos clientes continuavam ativos ao final. A equipe redigiu observações metodológicas para o relatório.\nAvalie as afirmativas a seguir.\nI. A mediana do tempo de permanência não pode ser estimada diretamente da curva de Kaplan-Meier, pois ela não chegou a 0,5.\nII. O teste log-rank avalia a igualdade entre os tempos médios de permanência observados em cada grupo.\nIII. Se clientes prestes a encerrar a conta tendem a sair antes do acompanhamento, a curva estimada pode ficar distorcida.\nEstá correto o que se afirma em
- I, apenas. :: Descarta a III, verdadeira: censura informativa viola o pressuposto do método.
- I e II, apenas. :: A II é falsa: o log-rank compara as curvas de sobrevivência inteiras, e não médias.
+ I e III, apenas. :: A curva parou em 0,62, acima de 0,5, e a censura ligada ao evento causa distorção.
- II e III, apenas. :: Aceita a II, falsa, e rejeita a I, verdadeira.
- I, II e III. :: A II descreve um teste de médias, inadequado quando há censura.
E: A mediana é o primeiro tempo em que a curva chega a 0,5 ou menos. O método supõe que quem é censurado tem o mesmo risco futuro de quem permanece.

## Flashcards
F: O que se sabe de um caso censurado à direita?
V: Que o tempo até o evento é maior que o tempo observado.
F: Fator de Kaplan-Meier em cada tempo com evento?
V: 1 − eventos / em risco.
F: Censura gera degrau na curva?
V: Não. Só reduz o grupo em risco dali em diante.
F: Razão de riscos de 0,6 significa?
V: Risco instantâneo 40% menor.
F: Pressuposto central do modelo de Cox?
V: Riscos proporcionais: razão de riscos constante no tempo.
