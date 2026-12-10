# Questões adaptativas para simulados

## Objetivo e escopo aprovado

Permitir gerar questões inéditas por IA dentro de um simulado, com foco nos erros da preparação ou na ampliação geral do acervo. Cada preparação corresponde a um `Exam`; conteúdo e desempenho são isolados por simulado e perfil do aluno. O objetivo pedagógico é reduzir erros recorrentes e permitir acompanhar a evolução, sem prometer redução automática.

## Experiência

- Cada cartão de simulado oferece “Gerar questões”, além de iniciar ou continuar a prova.
- Acrescentar “Prova completa da matéria”: uma tentativa com todas as questões válidas do acervo daquela preparação, sem o limite da prova curta. Antes de começar, mostrar quantidade, tempo e assuntos disponíveis. Para matérias com tópicos cadastrados, informar quais ainda não possuem questões; o rótulo de prova completa não deve sugerir cobertura de tópicos ausentes. O usuário pode ampliar o acervo antes de iniciar. A geração por erros e a geração geral continuam sendo opções separadas.
- O formulário oferece “Focar nos meus erros” e “Novas questões”, quantidade de 1 a 20 (padrão 5) e instruções opcionais de até 2.000 caracteres.
- O modo de erros usa somente tentativas encerradas daquele simulado. Sem erros disponíveis, exibe uma explicação e permite selecionar novas questões.
- A tela de resultado oferece “Gerar questões com base nestes erros”. Nesse ponto, a tentativa exibida é a referência explícita; no cartão, a referência é o histórico da preparação.
- Após gerar, informa quantas questões foram acrescentadas e atualiza o acervo. O usuário pode fazer um novo simulado com o acervo ampliado. Uma tentativa aberta mantém suas questões, respostas e cronômetro.
- Durante a geração, impede envios duplicados e apresenta estado de carregamento. Falhas preservam os campos e permitem tentar novamente.
- No cartão, mostra a taxa de erros da última tentativa e a variação em pontos percentuais em relação à anterior. Um histórico compacto apresenta as últimas dez tentativas, em ordem cronológica, com data, erros/total e taxa de erros. Sem duas tentativas, não apresenta comparação.

## Seleção dos erros

Um serviço independente seleciona as respostas incorretas de tentativas encerradas, sempre restritas ao aluno e simulado autorizados. Questões em branco são incluídas como ausência de resposta, sem atribuir ao aluno uma alternativa que ele não escolheu. Tentativas em andamento ou abandonadas não participam.

No histórico, agrega erros por questão e usa até 20 questões como exemplos. A ordenação decrescente é: última resposta incorreta antes de última resposta correta; proporção de erros sobre ocorrências; quantidade de erros; data do último erro. Assim, acertos posteriores reduzem a prioridade de uma questão anteriormente errada, sem apagar seu histórico. O contexto informa enunciado, domínio, resposta escolhida, resposta correta e explicação. No resultado de uma tentativa específica, usa apenas os erros daquela tentativa e rejeita referências a outro simulado ou perfil.

## Geração e validação

Um novo serviço `apps/api/services/exam_question_generation_service.py` concentra montagem do contexto, seleção de dificuldades e chamada à IA existente (`PhraseGenerationService`), usando a configuração de IA do usuário.

O contexto inclui nome, código e domínios da preparação, exemplos do acervo e, quando disponíveis, materiais da matéria vinculada. As instruções opcionais refinam o pedido dentro desse escopo. No modo de erros, a IA deve trabalhar os conceitos e confusões observados em situações novas, sem copiar ou simplesmente parafrasear as questões originais. No modo geral, deve diversificar a cobertura do conteúdo da preparação.

As questões geradas usam o contrato existente de `ExamQuestion`: domínio, enunciado, quatro a seis alternativas completas, respostas corretas, tipo de resposta, explicação e dificuldade. Uma referência externa é opcional; o pedido não exige inventar URLs. Domínios precisam respeitar o blueprint quando ele existir; sem blueprint, usar domínios coerentes com o acervo ou “Geral”.

Validar a quantidade exata, todas as questões e suas identidades usando `validate_exam_question_batch`. Rejeitar enunciados repetidos no lote ou acervo, alternativas inválidas e gabaritos inconsistentes. Só gravar após validar todo o lote. A revalidação contra o acervo atualizado e a restrição única existente protegem contra concorrência. Duplicatas semânticas são desencorajadas pelo prompt; o validador de identidade não garante detecção de equivalência conceitual.

## API e persistência

- `POST /api/exams/{exam_id}/questions/generate`: recebe `mode` (`mistakes` ou `new`), `count`, `context` e `attempt_id` opcional apenas para o modo de erros. Retorna quantidade criada, tamanho atualizado do acervo e questões salvas.
- Estender `ExamOverviewSchema` com resumo de erros elegíveis, taxa de erros atual, variação e histórico de até dez tentativas. Calcular taxas a partir de `question_count - correct_count`; não usar o arredondamento de `score_percent` como fonte.
- Manter autenticação, propriedade do simulado e configuração de IA nos padrões existentes de `main.py`. Capturar os dados necessários e liberar a transação antes da chamada externa. Revalidar propriedade e acervo antes de persistir, usando o bloqueio de geração existente.
- A geração adaptativa e suas métricas usam as tabelas existentes. A prova completa requer persistir o modo (`standard` ou `full`) e a duração na tentativa, com migração e compatibilidade para tentativas antigas. O início recebe o modo opcional, mantendo `standard` como padrão; `full` usa todas as questões disponíveis e calcula o tempo pela quantidade efetiva. A duração persistida deve ser usada no cronômetro, retomada e resultado. Uma tentativa já aberta é retomada no seu modo original, sem converter nem descartar seu progresso.
- Acrescentar questões não muda o tamanho configurado ou a seleção por blueprint da prova padrão. A prova completa embaralha todo o acervo, sem descartar questões por quota de domínio. Novas questões geradas durante uma tentativa só entram nas próximas provas.
- Respostas: 404 para recursos de outro perfil ou inexistentes; 422 para modo inválido, ausência de erros ou configuração de IA ausente; 502 para saída inválida ou falha da IA; 409 para conflito de geração. Nenhuma falha salva um lote parcial.

## Integração web

Adicionar tipos e método em `apps/web/src/lib/api.ts`, respeitando as alterações locais já existentes. Criar formulário reutilizável em `apps/web/src/components/exam/ExamQuestionGenerator.tsx`, usado por `ExamList.tsx` e `ExamResult.tsx`. Propagar atualização do acervo sem substituir a sessão em andamento. Adicionar as traduções necessárias no catálogo em inglês, preservando português como texto de origem.

## Verificação

Testes de serviço cobrem isolamento do contexto, erros recorrentes, acertos posteriores, questões em branco, limites e instruções para ambos os modos. Testes de API cobrem autorização, tentativa de outro simulado, ausência de erros, configuração ausente, persistência atômica, quantidade incorreta, duplicatas e conflito de geração. Testes web cobrem os dois caminhos de entrada, quantidade e contexto enviados, estados de carregamento/erro/sucesso e atualização do acervo. Verificar regressão de retomada de tentativa e cálculo da taxa de erros, incluindo uma questão incorreta em três (33,33%).

Para a prova completa, verificar inclusão de todas as questões sem duplicação, ausência de corte pelo tamanho padrão, tempo proporcional e persistente, retomada sem mudar modo e compatibilidade de tentativas antigas. Verificar aviso sobre tópicos sem questões e identificação do modo no histórico, para contextualizar a comparação das taxas de erros.

## Limites

Esta entrega gera questões por IA e acrescenta a prova completa da matéria; não inclui editor manual, publicação ou criação de novas preparações. A taxa observada compara provas que podem conter questões e dificuldades diferentes, portanto representa evolução do histórico e não uma medição controlada de aprendizado.
