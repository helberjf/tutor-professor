# 02. Continuidade de negócios e crises
@ Segurança 2 Continuidade de negócios e gerenciamento de crises aplicados à segurança.

## Continuidade
Capacidade de manter serviços essenciais durante uma interrupção. Exemplo: manter a distribuição de cédulas durante um incêndio.
Primeiro passo: análise de impacto nos negócios. Ela responde: o que é crítico, quanto tempo pode parar e do que depende.

## Siglas de tempo
• RTO: em quanto tempo o serviço deve voltar.
• RPO: quanto dado se aceita perder, em tempo.
• MTPD: tempo máximo de parada que a organização suporta. O RTO deve ser menor.
Exemplo: cópia de segurança a cada 4 horas atende RPO de 4 horas ou mais.

## Planos
• Emergência: proteger a vida. Evacuar, socorrer.
• Gestão de crise: decidir e comunicar.
• Continuidade operacional: manter o essencial por meio alternativo.
• Recuperação de desastres: restaurar tecnologia e instalações.

Plano sem teste não é confiável. Testes: leitura conjunta, simulação de mesa, exercício parcial e completo. Atualize após cada teste e mudança.

## Crise
Evento que ameaça pessoas, serviço ou imagem, com pressa e incerteza.
Fases: prevenção → preparação → resposta → recuperação → aprendizado.
Comitê de crise com papéis definidos. Prioridade: vidas. Um porta-voz, informação verdadeira, rápida e regular. Não especular nem culpar.

## Local alternativo
• Quente: pronto, com dados atuais. Mais caro.
• Morno: tem parte da estrutura.
• Frio: só o espaço. Mais barato e lento.

## Questões
Q: Um serviço pode ficar parado por até 2 horas e perder, no máximo, 30 minutos de dados. Os valores são, respectivamente,
+ RTO e RPO. :: Tempo para voltar e perda aceita de dados.
- RTO e MTPD. :: MTPD trata da parada máxima suportada, e não de dados.
- RPO e RTO. :: Inverte as metas.
- MTPD e RTO. :: Meia hora é medida de perda de dados.
- RPO e MTPD. :: Duas horas é tempo de retorno.
E: RTO olha para a frente. RPO olha para a última cópia.

Q: Um sistema tem cópia de segurança a cada 6 horas, e a organização definiu RPO de 2 horas. A situação é
- inadequada, pois o RPO deveria ser de 12 horas. :: Isso aumentaria a perda.
- adequada, se o local alternativo for do tipo frio. :: O local não corrige o intervalo.
- adequada, pois há cópia de segurança todos os dias. :: Ter cópia não basta: o intervalo importa.
+ inadequada, pois se podem perder até 6 horas de dados. :: O intervalo entre cópias supera o RPO.
- adequada, pois o sistema volta em até 6 horas. :: O intervalo de cópia não mede tempo de retorno.
E: Intervalo entre cópias menor ou igual ao RPO.

Q: Durante um incêndio, a primeira prioridade da equipe é
- identificar o culpado. :: Fica para a apuração.
- falar com a imprensa. :: É importante, mas não a primeira ação.
+ proteger as pessoas. :: A vida vem antes de bens e serviços.
- restaurar os sistemas. :: É etapa de recuperação.
- salvar os documentos. :: Vem depois da segurança das pessoas.
E: Primeiro a vida, depois o resto.

Q: Uma organização quer retomar o serviço em minutos, mesmo com custo alto. O local alternativo adequado é o
+ quente. :: Está pronto e com dados atualizados.
- compartilhado sem reserva. :: Não há garantia de uso.
- morno. :: Exige completar a estrutura.
- frio. :: Só oferece espaço.
- itinerante sem equipamento. :: Não permite retorno em minutos.
E: Mais quente, mais rápido e mais caro.

Q: Após uma falha grave, três diretores deram versões diferentes à imprensa. A medida que evitaria o problema é
- esperar o fim da apuração para falar. :: A comunicação deve ser rápida e regular.
- deixar cada área falar por si. :: Repete a falha.
- proibir qualquer comunicação externa. :: O silêncio alimenta boato.
+ definir um porta-voz no plano de crise. :: Centraliza a mensagem e reduz contradição.
- culpar o fornecedor de imediato. :: Não se deve especular.
E: Uma voz, fatos confirmados, ritmo regular.

Q: Sobre continuidade e crises, considere:\nI. A análise de impacto nos negócios identifica processos críticos.\nII. Um plano aprovado dispensa testes.\nIII. As lições de uma crise devem atualizar os planos.\nEstá correto o que se afirma em
- II e III, apenas. :: A II está errada.
+ I e III, apenas. :: O plano precisa ser testado e revisto.
- I, II e III. :: A II está errada.
- I, apenas. :: A III também está certa.
- I e II, apenas. :: A II está errada.
E: Plano na gaveta não protege ninguém.

## Flashcards
F: RTO?
V: Tempo definido para o serviço voltar.
F: RPO?
V: Perda máxima aceita de dados, medida em tempo.
F: O que faz a análise de impacto nos negócios?
V: Identifica o que é crítico, o tempo tolerável de parada e as dependências.
F: Prioridade em uma emergência?
V: Proteger vidas.
F: Local quente e local frio?
V: Quente está pronto. Frio só tem o espaço.
