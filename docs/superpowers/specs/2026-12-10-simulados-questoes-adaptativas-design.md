# Questões adaptativas para simulados

## Objetivo e escopo aprovado

Permitir gerar questões inéditas por IA dentro de um simulado, com foco nos erros da preparação ou na ampliação geral do acervo. Cada preparação corresponde a um `Exam`; conteúdo e desempenho são isolados por simulado e perfil do aluno. O objetivo pedagógico é reduzir erros recorrentes e permitir acompanhar a evolução, sem prometer redução automática.

## Dois modos e custo: refinamento autorizado

A implementação foi autorizada com dois modos visíveis: **Prova normal**, que usa apenas questões já salvas no acervo normal e não chama IA para iniciar ou retomar; e **Prova estilo concurso**, com ilustração de medalha/chama, maior dificuldade estimada e aviso de maior consumo de tokens antes de gerar. Tokens e custo do provedor dependem do modelo; créditos do app são cobrados por chamada bem-sucedida quando usada a chave da plataforma, incluindo revisões e novas tentativas. Chave própria segue o consumo do provedor, sem créditos do app.

Nesta entrega, o perfil concurso usa cinco alternativas, uma correta e três minutos por questão. O planejamento determinístico distribui a quantidade (1 a 100) por todos os tópicos e respeita pesos de domínios quando cadastrados. A qualidade é sustentada pelo material salvo e pela revisão; o modo não afirma reproduzir um edital oficial nem ter calibração empírica de dificuldade. Importação e interpretação automática de editais e provas externas ficam fora desta entrega.

O plano é criado sem chamadas de IA; a geração depende de um segundo clique explícito. Cada etapa elabora e revisa no máximo cinco questões de um tópico. Até duas correções adicionais podem ser solicitadas em uma etapa rejeitada. Estado, fontes congeladas e lotes aprovados persistem em `ExamPaper`. Fechar ou parar a interface interrompe entre lotes, preservando o que já foi aprovado; o lote em andamento ainda pode consumir tokens. Um lease de quinze minutos impede a mesma etapa de ser gerada simultaneamente e permite recuperação após queda do processo. A gravação de questões é serializada por preparação e usa savepoint contra conflitos de identidade.

Tópicos sem fonte suficiente, nomes maiores que 120 caracteres, quantidade menor que a cobertura mínima e material acima de 18.000 caracteres por tópico são rejeitados antes de consumir IA no modo concurso. Para preparações antigas sem matéria vinculada, as questões e explicações salvas são a base de referência, identificadas como acervo sem edital. O revisor não recebe o gabarito ou justificativas propostos: resolve os itens e sua resposta deve concordar com o autor. Trechos de suporte precisam existir literalmente na fonte congelada; cada alternativa recebe comentário para o resultado.

O histórico apresenta até dez tentativas por modo e a variação da taxa de erros em pontos percentuais. Tentativas e duração são congeladas ao início. Questões exclusivas de provas de concurso não entram automaticamente no sorteio normal. Questões geradas pelo formulário de prática entram no acervo normal; a partir do resultado, o formulário abre focado nos erros daquela tentativa.

## Experiência

- Cada cartão de simulado oferece “Gerar questões”, além de iniciar ou continuar a prova.
- Acrescentar “Prova completa da matéria”: avaliação planejada a partir do programa e das fontes da preparação, com cobertura e dificuldade deliberadas. A quantidade decorre do formato escolhido e da cobertura necessária; não corresponde a todas as questões do acervo. Antes de começar, mostrar matriz de cobertura, quantidade, tempo, fontes e eventuais lacunas. A geração por erros e a geração geral continuam sendo opções separadas.
- O formulário oferece “Focar nos meus erros” e “Novas questões”, quantidade de 1 a 20 (padrão 5) e instruções opcionais de até 2.000 caracteres.
- O modo de erros usa somente tentativas encerradas daquele simulado. Sem erros disponíveis, exibe uma explicação e permite selecionar novas questões.
- A tela de resultado oferece “Gerar questões com base nestes erros”. Nesse ponto, a tentativa exibida é a referência explícita; no cartão, a referência é o histórico da preparação.
- Após gerar, informa quantas questões foram acrescentadas e atualiza o acervo. O usuário pode fazer um novo simulado com o acervo ampliado. Uma tentativa aberta mantém suas questões, respostas e cronômetro.
- Durante a geração, impede envios duplicados e apresenta estado de carregamento. Falhas preservam os campos e permitem tentar novamente.
- No cartão, mostra a taxa de erros da última tentativa e a variação em pontos percentuais em relação à anterior. Um histórico compacto apresenta as últimas dez tentativas, em ordem cronológica, com data, erros/total e taxa de erros. Sem duas tentativas, não apresenta comparação.

## Seleção dos erros

Um serviço independente seleciona as respostas incorretas de tentativas encerradas, sempre restritas ao aluno e simulado autorizados. Questões em branco são incluídas como ausência de resposta, sem atribuir ao aluno uma alternativa que ele não escolheu. Tentativas em andamento ou abandonadas não participam.

No histórico, agrega erros por questão e usa até 20 questões como exemplos. A ordenação decrescente é: última resposta incorreta antes de última resposta correta; proporção de erros sobre ocorrências; quantidade de erros; data do último erro. Assim, acertos posteriores reduzem a prioridade de uma questão anteriormente errada, sem apagar seu histórico. O contexto informa enunciado, domínio, resposta escolhida, resposta correta e explicação. No resultado de uma tentativa específica, usa apenas os erros daquela tentativa e rejeita referências a outro simulado ou perfil.

## Prova completa: elaboração com rigor de banca

O requisito foi refinado em 10/12/2026: máxima fidelidade ao conteúdo, com elaboração semelhante ao trabalho de um professor sênior de concursos. O perfil inspirado na FGV deve ser calibrado por cargo, disciplina e provas de referência; não existe um único formato universal a presumir para qualquer preparação.

### Base de referência e matriz

Cada preparação precisa de um programa explícito: tópicos e subtópicos, materiais de referência e, quando fornecido, edital com regras e pesos. Os tópicos e conteúdos já cadastrados são a base inicial. Sem edital, a interface identifica a avaliação como baseada no programa cadastrado, sem alegar correspondência a um concurso oficial.

Antes de escrever questões, elaborar uma matriz que distribua o número de itens por conteúdo, competência (compreensão, aplicação, análise), dificuldade estimada e formato. Pesos oficiais prevalecem quando disponíveis; sem pesos, distribuir proporcionalmente aos objetivos cadastrados, garantindo representação dos tópicos principais. Se a quantidade não comportar a cobertura mínima, propor aumentá-la e apresentar o motivo. Não truncar silenciosamente os últimos tópicos para caber no contexto da IA: processar o conteúdo por tópico, mantendo o inventário completo para auditoria.

### Elaboração e revisão

Gerar cada questão para uma célula da matriz, vinculada a um objetivo de aprendizagem e a trechos identificáveis das fontes. Priorizar situações-problema, aplicação de regras e distinções conceituais relevantes. Alternativas incorretas devem refletir raciocínios plausíveis, com justificativa própria; evitar pistas por tamanho, redação ou posição da resposta. Usar o formato do concurso de referência quando definido, inclusive número de alternativas, resposta única ou múltipla, tempo e pontuação.

Separar elaboração e revisão em chamadas distintas. Na revisão, resolver a questão sem fornecer o gabarito proposto, depois confrontar resposta, justificativas e fontes. Rejeitar itens com duas respostas defensáveis, informação insuficiente, conteúdo fora do programa, premissas incorretas, falta de fundamentação ou divergência entre resolução e gabarito. Validadores determinísticos conferem esquema, quantidade, alternativas, distribuição e duplicatas. A revisão por IA é um controle adicional, não uma garantia de correção independente.

Regenerar itens rejeitados com limite de duas tentativas de correção por posição da matriz. Se restarem lacunas, salvar a preparação como incompleta, mostrar os motivos e permitir retomar; não iniciar uma prova rotulada como completa com cobertura faltante. A preparação deve ter progresso por etapa, com estados de planejamento, elaboração, revisão, pronta ou incompleta, e evitar perder itens já aprovados em uma falha externa.

Não alegar atualização normativa ou técnica sem fonte e data verificáveis. Quando a matéria depender de legislação ou versões de tecnologia, registrar a data ou versão de referência e solicitar atualização do material se a base não sustentar a questão. Provas oficiais servem para calibrar forma e exigência, mantendo as questões geradas inéditas.

### Execução e aprendizado

O modo completo mantém a matriz de cobertura mesmo quando o aluno erra muito em um assunto. O treino adaptativo é que aumenta a exposição às dificuldades. Separar os históricos dos modos para que melhorar em exercícios direcionados não seja apresentado como melhora equivalente em uma prova abrangente.

Depois da prova, mostrar desempenho por tópico, explicação da resposta correta e das demais alternativas e fontes consultadas. Classificar possíveis dificuldades como hipótese pedagógica (por exemplo, distinção entre conceitos ou aplicação de uma regra), sem afirmar que uma resposta isolada revela a causa exata do erro. Oferecer treino com situações novas do mesmo objetivo e reavaliar posteriormente em outra prova completa de matriz equivalente. Dificuldade inicialmente é estimada; só pode ser calibrada empiricamente após haver respostas suficientes.

## Geração e validação

Um novo serviço `apps/api/services/exam_question_generation_service.py` concentra montagem do contexto, seleção de dificuldades e chamada à IA existente (`PhraseGenerationService`), usando a configuração de IA do usuário.

O contexto inclui nome, código e domínios da preparação, exemplos do acervo e, quando disponíveis, materiais da matéria vinculada. As instruções opcionais refinam o pedido dentro desse escopo. No modo de erros, a IA deve trabalhar os conceitos e confusões observados em situações novas, sem copiar ou simplesmente parafrasear as questões originais. No modo geral, deve diversificar a cobertura do conteúdo da preparação.

As questões geradas usam o contrato existente de `ExamQuestion`: domínio, enunciado, quatro a seis alternativas completas, respostas corretas, tipo de resposta, explicação e dificuldade. Uma referência externa é opcional; o pedido não exige inventar URLs. Domínios precisam respeitar o blueprint quando ele existir; sem blueprint, usar domínios coerentes com o acervo ou “Geral”.

Validar a quantidade exata, todas as questões e suas identidades usando `validate_exam_question_batch`. Rejeitar enunciados repetidos no lote ou acervo, alternativas inválidas e gabaritos inconsistentes. Só gravar após validar todo o lote. A revalidação contra o acervo atualizado e a restrição única existente protegem contra concorrência. Duplicatas semânticas são desencorajadas pelo prompt; o validador de identidade não garante detecção de equivalência conceitual.

## API e persistência

- `POST /api/exams/{exam_id}/questions/generate`: recebe `mode` (`mistakes` ou `new`), `count`, `context` e `attempt_id` opcional apenas para o modo de erros. Retorna quantidade criada, tamanho atualizado do acervo e questões salvas.
- Estender `ExamOverviewSchema` com resumo de erros elegíveis, taxa de erros atual, variação e histórico de até dez tentativas. Calcular taxas a partir de `question_count - correct_count`; não usar o arredondamento de `score_percent` como fonte.
- Manter autenticação, propriedade do simulado e configuração de IA nos padrões existentes de `main.py`. Capturar os dados necessários e liberar a transação antes da chamada externa. Revalidar propriedade e acervo antes de persistir, usando o bloqueio de geração existente.
- A geração adaptativa usa as tabelas existentes. A prova completa requer persistir plano, fontes/versionamento, itens revisados e estado de preparação, além do modo (`standard` ou `competition`), matriz e duração na tentativa. A migração 0047 mantém compatibilidade com tentativas antigas. A rota existente inicia `standard`; a rota de início da preparação exige uma prova `competition` pronta e usa seus itens aprovados. A duração persistida é usada no cronômetro, retomada e resultado. Uma tentativa já aberta é retomada no seu modo original, sem converter nem descartar seu progresso.
- Acrescentar questões não muda o tamanho configurado ou a seleção por blueprint da prova padrão. A prova completa segue a matriz aprovada e embaralha os itens selecionados preservando a cobertura. Novas questões e alterações nas fontes só entram em novas preparações; congelar a prova iniciada e suas referências.
- Respostas: 404 para recursos de outro perfil ou inexistentes; 422 para modo inválido, ausência de erros ou configuração de IA ausente; 502 para saída inválida ou falha da IA; 409 para conflito de geração. Nenhuma falha salva um lote parcial.

## Integração web

Adicionar tipos e método em `apps/web/src/lib/api.ts`, respeitando as alterações locais já existentes. Criar formulário reutilizável em `apps/web/src/components/exam/ExamQuestionGenerator.tsx`, usado por `ExamList.tsx` e `ExamResult.tsx`. Propagar atualização do acervo sem substituir a sessão em andamento. Adicionar as traduções necessárias no catálogo em inglês, preservando português como texto de origem.

## Verificação

Testes de serviço cobrem isolamento do contexto, erros recorrentes, acertos posteriores, questões em branco, limites e instruções para ambos os modos. Testes de API cobrem autorização, tentativa de outro simulado, ausência de erros, configuração ausente, persistência atômica, quantidade incorreta, duplicatas e conflito de geração. Testes web cobrem os dois caminhos de entrada, quantidade e contexto enviados, estados de carregamento/erro/sucesso e atualização do acervo. Verificar regressão de retomada de tentativa e cálculo da taxa de erros, incluindo uma questão incorreta em três (33,33%).

Para a prova completa, verificar cobertura conforme matriz, respeito aos pesos e regras definidos, ausência de perda de tópicos por limite de contexto, rastreabilidade às fontes e rejeição de itens sem suporte. Testar revisor sem acesso ao gabarito proposto, divergência de respostas, limite de regeneração, retomada de preparação incompleta e bloqueio de início quando faltarem itens aprovados. Conferir tempo persistente, retomada sem mudar modo, congelamento de itens e compatibilidade de tentativas antigas. Separar comparações de desempenho por modo e matriz de cobertura.

## Limites

Esta entrega gera questões por IA e acrescenta a prova completa da matéria; não inclui editor manual, publicação ou criação de novas preparações. A taxa observada compara provas que podem conter questões e dificuldades diferentes, portanto representa evolução do histórico e não uma medição controlada de aprendizado.
