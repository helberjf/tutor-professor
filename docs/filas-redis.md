# Filas no Supabase e Redis na Vercel

## Responsabilidades

O PostgreSQL do Supabase guarda a fila na tabela `public.workitem`. O backend FastAPI autoriza cada pedido e grava os dados criptografados. O Supabase Cron verifica a fila a cada cinco segundos. Com trabalho elegível, o pg_net chama `POST /api/internal/jobs/run` na API da Vercel. Cada chamada executa uma tarefa ou uma etapa e encerra. Não há processo permanente para manter na VPS.

| Prioridade | Trabalho | Concorrência inicial |
| --- | --- | --- |
| 1 | Confirmação de e-mail e recuperação de senha | 1 |
| 2 | Reposição de questões, análise de objetivos, simulado, estrutura de curso, página de livro e análise do diário | 2 no total e 1 por conta |
| 3 | Próximo áudio de uma lição com armazenamento compartilhado | 1 |

O limite de despacho é de uma chamada a cada cinco segundos, até 12 etapas por minuto. Cron continua consultando o banco mesmo com a fila vazia. Acompanhe o atraso por prioridade, em especial se houver muitos e-mails. Se mudar a concorrência, ajuste o seletor em `scripts/supabase_jobs.sql` e a função `claim` em `services/jobs.py` juntos.

O cliente web usa `?background=1` nas operações demoradas compatíveis. O retorno 202 traz `task_id`. O cliente acompanha `GET /api/jobs/{task_id}` e pode solicitar uma parada pelo endpoint `POST /api/jobs/{task_id}/stop` para simulados. O lote em execução pode terminar. O acesso ao resultado exige a conta e o perfil originais. Se a sessão de origem vencer ou for revogada, o executor pode recusar uma tarefa pendente. Operações interativas, como ouvir o áudio atual, continuam respondendo na própria requisição.

## Ativação por ambiente

1. Use um banco separado para teste. Faça backup e configure `DATABASE_URL` para a conexão de migração conforme [o guia de deploy](deploy-vercel-supabase.md). No ambiente Python da API, a partir da raiz, rode `python apps/api/database_bootstrap.py`. Confirme a revisão `0052` ou posterior. A tabela tem RLS habilitada. Mantenha as credenciais do backend fora do navegador.
2. Configure as variáveis abaixo no projeto da **API** na Vercel. Comece com `JOBS_ENABLED=false`. Mantenha os segredos existentes da aplicação, inclusive `SESSION_SECRET` e a chave estável usada pelo cofre de IA (`AI_ENCRYPTION_KEY`). Não altere essa chave com tarefas em aberto. Publique a API e o frontend compatíveis. Confira o limite de execução de 300 segundos em `apps/api/vercel.json`.
3. No Supabase, habilite Cron e pg_net. No Vault, cadastre `tutor_jobs_origin` com a origem HTTPS fixa da API, por exemplo `https://api.exemplo.com`, sem barra final e sem `/api`. Cadastre `tutor_jobs_secret` com o mesmo valor de `JOB_RUNNER_SECRET`. A rota deve estar acessível ao pg_net sem redirecionamento nem tela de login da Vercel. Ela valida o segredo no backend.
4. Como proprietário do banco, execute [supabase_jobs.sql](../scripts/supabase_jobs.sql) no editor SQL. Confira os dois agendamentos abaixo. O script usa nomes fixos e lê os segredos do Vault a cada despacho.
5. Ative `JOBS_ENABLED=true` na API e faça novo deploy. Verifique primeiro em teste se um pedido de recuperação de senha da conta de teste chega, se uma análise retorna 202 e se o frontend mostra o resultado. Confira também a recusa de chamadas sem segredo à rota interna (404). Use o serviço de e-mail real somente com uma caixa de teste controlada.

| Variável da API | Valor |
| --- | --- |
| `JOB_RUNNER_SECRET` | Segredo exclusivo por ambiente. Gere com `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Mínimo de 32 caracteres. |
| `JOBS_ENABLED` | Ativa produção e consumo quando o segredo é válido. |
| `UPSTASH_REDIS_REST_URL` e `UPSTASH_REDIS_REST_TOKEN` | Endpoint HTTPS e token de leitura e escrita do Upstash Redis REST. Funcionam independentemente da fila. |
| `REDIS_PREFIX` | Identificador distinto por projeto e ambiente. Exemplo `english-kids-staging`. |
| `AUDIO_RATE_LIMIT` e `AUDIO_RATE_WINDOW_SECONDS` | Padrão de 120 requisições de áudio em 3.600 segundos. |

Não use o prefixo `NEXT_PUBLIC_` para segredos. Nunca grave tokens no SQL, nos logs ou no Git.

## Como verificar e recuperar

```sql
select jobname, schedule, active from cron.job
where jobname in ('tutor-queue-dispatch', 'tutor-queue-retention');

select lane, kind, state, error_code, count(*) as total, min(created_at) as oldest_utc
from public.workitem group by lane, kind, state, error_code order by oldest_utc;
```

- Se a fila crescer, confira o histórico do Cron, os códigos HTTP em `net._http_response` e os logs da API. O sucesso de um despacho SQL só confirma que o pedido HTTP foi agendado. O estado final está em `workitem`. Evite expor cabeçalhos, conteúdo ou segredos ao investigar.
- A chave única agrupa solicitações iguais enquanto ativas. Cada execução reserva a tarefa por 330 segundos e só o recibo atual pode gravar o resultado. E-mail, áudio e etapas de objetivo admitem até quatro tentativas em falhas transitórias, com espera crescente. Uma falha após o provedor aceitar um e-mail pode provocar reenvio. A entrega não tem garantia de execução única.
- Verifique o progresso e o consumo de créditos antes de repetir uma geração com resultado incerto. Simulados, cursos, questões e relatórios interrompidos não repetem automaticamente a chamada paga. As tarefas em `dead` ficam para diagnóstico. O conteúdo de entrada é apagado ao encerrar e a limpeza horária remove tarefas encerradas há mais de 24 horas.
- O Redis guarda contadores, travas temporárias de áudio e resumos criptografados do painel por conta e perfil. O painel expira em 20 segundos e gravações de estudo invalidam sua versão. Se houver indisponibilidade, a API volta a consultar o banco e usa os limites do PostgreSQL. Os contadores de cada serviço são independentes, então a troca pode permitir requisições extras na janela atual. A geração de áudio segue com coordenação local. O aquecimento entre instâncias requer o Supabase Storage já configurado.
- Para desativar, interrompa novas solicitações durante a manutenção e aguarde zerar `pending` e `running`. Publique a API com `JOBS_ENABLED=false`. Para pausar o Cron, execute `select cron.unschedule('tutor-queue-dispatch');`. Mantenha a limpeza para os resultados restantes. Se desativar antes de esvaziar a fila, as tarefas ficam paradas até a reativação. Não apague a tabela. Para desativar somente o Redis, retire as duas credenciais e publique novamente.

## Testes locais

No ambiente de desenvolvimento da API, rode `python scripts/test_serverless_jobs.py` e `python scripts/test_parallel_requests.py`. O primeiro usa SQLite e substitutos locais dos serviços externos. A validação de Cron, Vault, Redis e entrega pelo provedor deve ser repetida no ambiente de teste antes de ativar em produção.
