# 10. Governança de modelos e IA responsável
@ 7 Governança de modelos analíticos e de IA; risco de modelos, documentação, validação, monitoramento, prestação de contas, maturidade e geração de valor. Ética e IA responsável: justiça, equidade, não discriminação, transparência, explicabilidade, robustez, supervisão humana e prestação de contas; avaliação de impacto algorítmico, limites da automação e gestão de riscos durante o ciclo de vida.

## Risco de modelo
Risco de modelo é o dano causado por modelo errado ou mal usado. Um modelo correto usado fora do seu propósito também gera risco.

• Inventário: que modelos existem, donos e criticidade.
• Documentação: propósito, dados, premissas, limites e versão.
• Validação independente: por quem não desenvolveu.
• Monitoramento: desempenho, mudança nos dados e efeitos.
• Aposentadoria: o modelo também tem fim.

O rigor cresce com o impacto da decisão.

## Justiça e viés
Retirar raça ou gênero da base não garante justiça. Outras variáveis, como o CEP, podem funcionar como substitutas (proxies).

• Paridade demográfica: mesma taxa de aprovação entre grupos.
• Igualdade de oportunidade: mesma taxa de verdadeiros positivos entre grupos.

Em geral, não dá para satisfazer todos os critérios ao mesmo tempo. A escolha precisa ser justificada.

## Transparência e supervisão
• Transparência: dizer que há IA, para quê e com que dados.
• Explicabilidade: tornar compreensível por que o resultado saiu assim.
• Robustez: manter o desempenho diante de ruído, ataque ou mudança.
• Supervisão humana: alguém com informação, tempo e poder para discordar. Aprovar tudo sem ler é viés de automação.

Avaliação de impacto algorítmico: feita antes do uso e revista no ciclo de vida. Identifica afetados, riscos, medidas e responsáveis.

## Questões
Q: Um banco removeu a variável “raça” do modelo de crédito. Mesmo assim, moradores de certos bairros, de maioria negra, passaram a ter muito mais recusas com renda e histórico iguais aos demais. A explicação mais provável é que
+ o CEP atua como substituto da variável removida. :: A informação sensível continua presente de forma indireta.
- a remoção da variável causou sobreajuste. :: O enunciado não trata de desempenho em dados novos.
- o modelo está correto, pois não usa dado sensível. :: Não usar a variável não impede efeito discriminatório.
- a amostra tem poucos atributos numéricos. :: Não explica a diferença entre pessoas com o mesmo perfil.
- o limiar de decisão varia ao acaso. :: O padrão por bairro não é aleatório.
E: Cegueira à variável não é justiça. Meça o resultado por grupo.

Q: Um modelo sugere quais denúncias arquivar. Um servidor deve confirmar cada sugestão, mas recebe 900 por dia e confirma 99,9% sem abrir o processo. Sobre a supervisão humana, é correto afirmar que ela é
- efetiva, pois a decisão final é registrada em nome do servidor. :: O registro não prova que houve exame.
- inadequada, pois decisões de arquivamento devem ser automáticas. :: O impacto da decisão recomenda controle humano.
- desnecessária, pois a taxa de concordância é alta. :: A concordância alta decorre da falta de leitura.
+ apenas formal, pois falta condição real de analisar e discordar. :: Volume e ausência de leitura revelam viés de automação.
- efetiva, pois há uma pessoa no fim do processo. :: A presença sem análise não controla nada.
E: Supervisão exige informação, tempo e autoridade para mudar o resultado.

Q: Um modelo criado para estimar a demanda por cédulas passou a ser usado para prever risco de fraude, sem novo teste. Ele nunca apresentou erro técnico. À luz da gestão de risco de modelo, a situação é
- inadequada, pois modelos não podem ser reaproveitados. :: Podem, desde que validados para o novo uso.
- adequada, pois não houve erro técnico registrado. :: O risco inclui o uso indevido de modelo correto.
+ inadequada, pois o novo uso não foi validado. :: A validação vale para a finalidade e a população testadas.
- adequada, pois o modelo já foi validado uma vez. :: A validação anterior não cobre o novo uso.
- indiferente, pois o risco de modelo só existe em bancos privados. :: O risco independe da natureza da instituição.
E: Risco de modelo tem duas fontes: modelo errado e modelo certo no lugar errado.

Q: A equipe que desenvolveu um modelo de supervisão também escreveu os testes, avaliou os resultados e aprovou o uso. Para fortalecer a governança, a medida prioritária é
- retirar a documentação para evitar questionamentos. :: Reduz a prestação de contas.
- publicar o código para que o público faça a validação. :: Transparência ajuda, mas não substitui a validação formal.
- pedir à mesma equipe que repita os testes. :: Mantém o conflito de papéis.
- trocar o algoritmo por outro mais recente. :: O problema é de governança, e não de técnica.
+ submeter o modelo a validação independente. :: Quem cria tende a não ver as próprias falhas.
E: Independência é o que dá valor à validação.

Q: Em um modelo de concessão de benefício, entre as pessoas que de fato têm direito, 90% das do grupo X são aprovadas, contra 70% das do grupo Y. As taxas gerais de aprovação dos dois grupos são iguais. Com base nesses dados, o modelo
+ atende à paridade demográfica, mas viola a igualdade de oportunidade. :: Aprovação geral igual, mas verdadeiros positivos diferentes.
- viola os dois critérios, pois há diferença entre grupos. :: A taxa geral de aprovação é a mesma.
- viola a paridade demográfica, mas atende à igualdade de oportunidade. :: Os critérios estão trocados.
- atende aos dois critérios, pois a aprovação geral é igual. :: A igualdade de oportunidade olha só quem tem direito.
- não pode ser avaliado, pois falta a acurácia geral. :: Os critérios citados não dependem da acurácia.
E: Paridade: taxa de aprovação de todos. Oportunidade: taxa entre os que têm direito.

Q: Uma autarquia pretende usar IA para selecionar empresas que serão fiscalizadas. O momento adequado e o conteúdo da avaliação de impacto algorítmico são
- antes do uso, sem necessidade de revisão posterior. :: Dados, contexto e efeitos mudam com o tempo.
+ antes do uso, com riscos e medidas, e revisão periódica. :: É preventiva e acompanha o ciclo de vida.
- no encerramento do projeto, com a lista de gastos. :: Trata-se de prestação de contas financeira.
- depois do primeiro dano, com o valor da indenização. :: Perderia o caráter preventivo.
- antes do uso, com a acurácia do modelo como único item. :: Desempenho é só parte dos impactos.
E: Avalia-se antes e revê-se sempre que o contexto mudar.

Q: Um órgão mantém 40 modelos em uso. Não se sabe quem responde por 15 deles, nem quando foram atualizados. O primeiro passo para governá-los é
+ criar um inventário com dono, finalidade, versão e criticidade. :: Só se controla o que se conhece.
- desligar todos os modelos até a contratação de uma ferramenta. :: É desproporcional e pode parar serviços.
- exigir a mesma validação profunda para todos, sem distinção. :: O rigor deve ser proporcional ao impacto.
- unificar os 40 modelos em um só. :: Finalidades diferentes não cabem em um modelo único.
- treinar de novo os 40 modelos com dados recentes. :: Sem dono nem finalidade, não há como definir prioridade.
E: Inventário, classificação por risco e, então, controles proporcionais.

Q: Sobre IA responsável, avalie as afirmativas a seguir.\nI. Um modelo pode ser preciso na média e errar muito mais em um grupo minoritário.\nII. Explicabilidade significa publicar o código-fonte do modelo.\nIII. É sempre possível atender a todos os critérios de justiça ao mesmo tempo.\nEstá correto o que se afirma em
+ I, apenas. :: A média esconde o desempenho por grupo.
- II, apenas. :: O código não explica, por si, uma decisão ao afetado.
- I e II, apenas. :: A II é falsa.
- I e III, apenas. :: Critérios podem ser incompatíveis entre si.
- II e III, apenas. :: As duas são falsas.
E: Desagregue as métricas por grupo antes de aprovar o modelo.

## Flashcards
F: O que é risco de modelo?
V: Dano por modelo errado ou por modelo correto usado fora do seu propósito.
F: O que é proxy em viés?
V: Variável que substitui, de forma indireta, um atributo sensível. Exemplo: CEP.
F: Paridade demográfica ou igualdade de oportunidade?
V: Mesma aprovação entre grupos; mesma taxa de acerto entre os que têm direito.
F: Quando a supervisão humana é real?
V: Quando há informação, tempo e poder para discordar.
F: Quando fazer a avaliação de impacto algorítmico?
V: Antes do uso, com revisões no ciclo de vida.
