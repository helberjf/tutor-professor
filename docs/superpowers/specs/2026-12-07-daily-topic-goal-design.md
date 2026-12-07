# Meta diária por tópicos completos

Requisito aprovado: manter a meta por partes e oferecer tópicos completos por dia, incluindo 1 ou 2 tópicos. Editar a mesma configuração no dashboard e em Objetivos. O indicador da leitura deve respeitar a unidade escolhida.

Uma meta por perfil contém quantidade e unidade parts/topics. Metas antigas sem unidade continuam em parts. O editor oferece atalhos de quantidade, número personalizado entre 1 e 200, salvar, cancelar e remover. Falhas de carregamento permitem tentar novamente; falhas de salvamento preservam o formulário.

Partes contam pelo mecanismo existente. Tópicos contam por identificadores distintos nos eventos do dia do perfil, limitados às matérias acessíveis. Concluir a leitura registra um evento inclusive em revisões de tópicos já estudados. Marcar um tópico novo como estudado também conta. Repetições do mesmo tópico no mesmo dia não duplicam a meta. A conclusão salva as últimas partes e reinicia o marcador em uma única requisição; em erro a leitura fica aberta para nova tentativa.

A migração 0046 adiciona daily_reading_goal_unit, anulável, ao perfil. É necessária antes de publicar a nova API. O frontend usa um editor compartilhado na página inicial, no dashboard e em Objetivos; o indicador da leitura oferece atalho para o dashboard. Não há publicação nem mudança no banco de produção nesta tarefa.

Verificação: teste HTTP da meta e revisões/deduplicação, migrações e bootstrap legados, teste de cálculo de progresso por unidade, TypeScript, ESLint e fluxos Playwright no computador e celular.
