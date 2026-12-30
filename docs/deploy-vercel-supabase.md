# Deploy: Supabase + Vercel

Banco no Supabase, backend e frontend na Vercel, Kokoro na sua máquina alcançado por
túnel. O caminho da VPS ([DEPLOY-VPS.md](DEPLOY-VPS.md)) continua válido e usa o mesmo
código — a diferença é só quais variáveis de ambiente estão ligadas.

> **Antes de começar:** o plano Hobby da Vercel proíbe uso comercial nos termos deles.
> Se a intenção é cobrar dos usuários (veja [TODO-SAAS.md](TODO-SAAS.md)), isso é
> uma decisão contratual sua, não um impedimento técnico.

---

## 0. As três credenciais do Supabase, e qual é qual

Confundir as duas chaves é o erro mais fácil de cometer aqui:

| | O que é | Onde fica | Serve para |
|---|---|---|---|
| `SUPABASE_URL` | endereço do projeto | Settings → API | tudo |
| chave **publicável** (`sb_publishable_…`) | pública por desenho, respeita row level security | Settings → API | nada neste app — o frontend fala com a nossa API, nunca com o Supabase direto; as tabelas ficam fechadas para ela (veja §3) |
| chave **service_role** | **secreta**, ignora row level security | Settings → API → `service_role` | gravar no bucket privado de áudio (`SUPABASE_SERVICE_ROLE_KEY`) |

A chave publicável **não** consegue escrever num bucket privado. Se ela for
colocada em `SUPABASE_SERVICE_ROLE_KEY`, os uploads de áudio falham e o app cai
no cache local — silenciosamente, porque a falha é tratada como "sem cache
compartilhado" e não como erro.

O projeto deste repositório é `hmimoqtoztlozqtvpwsb`.

---

## 1. As duas connection strings do Supabase

Você vai usar **duas**, e usar a errada no lugar errado é a causa mais comum de
problema nesta migração:

| Uso | Host | Porta |
|---|---|---|
| Runtime (Vercel) | `aws-0-us-west-2.pooler.supabase.com` | **6543**, pooler em modo transação |
| Migrations, dump/restore | `aws-0-us-west-2.pooler.supabase.com` | **5432**, pooler em modo sessão |

Usuário `postgres.hmimoqtoztlozqtvpwsb` nos dois. A senha tem `@`, que numa URL
precisa ir escrito como `%40`.

O pooler em modo transação não preserva estado de sessão, e `pg_advisory_lock` (usado
pelo `database_bootstrap`) e `pg_restore --single-transaction` dependem disso. Por
isso migrations e restore vão **sempre** pela porta 5432.

> **A conexão direta não é usável a partir daqui.** `db.hmimoqtoztlozqtvpwsb.supabase.co`
> tem **só registro AAAA** (IPv6), sem IPv4 — verificado durante a migração, quando o
> container Docker não conseguiu nem resolver o nome. O session pooler é o substituto
> correto: também é escopo de sessão, e é IPv4.

**Como a região foi descoberta**, caso precise repetir isso num projeto novo: conecte
no pooler de cada região com o usuário `postgres.<ref>`. A região errada responde
`tenant/user not found`; a certa responde sobre a senha. Este projeto é `us-west-2`.

---

## 2. Migrar os dados

**2.1 Antes de qualquer coisa, tire as chaves de IA de cima do `SESSION_SECRET`.**
Elas usam o envelope legado, cuja chave deriva dele; trocar o segredo depois as torna
ilegíveis para sempre.

```bash
cd apps/api
DATABASE_URL="postgresql://kids_tutor:<PW>@127.0.0.1:5433/kids_tutor" \
SESSION_SECRET="<o valor ANTIGO>" \
AI_ENCRYPTION_KEY="<o valor NOVO>" \
APP_ENV=development \
python ../scripts/reencrypt_ai_keys.py
```

O script termina provando o resultado: reconstrói um cofre com um segredo
deliberadamente errado e decifra todas as linhas de novo. Só depois que ele imprimir
"Verified" o `SESSION_SECRET` pode ser girado.

**2.2 Dump do Postgres local** (cliente `pg_dump` ≥ versão do servidor Supabase):

```bash
pg_dump "postgresql://kids_tutor:<PW>@127.0.0.1:5433/kids_tutor" \
  --format=custom --no-owner --no-privileges --no-acl --schema=public \
  --file=kids_tutor.dump
```

`--no-owner --no-privileges` é o que torna o dump restaurável: sem eles ele carrega
`ALTER ... OWNER TO kids_tutor` e `GRANT` para um papel que não existe no Supabase.

**2.3 Restore na conexão direta:**

```bash
pg_restore --dbname="postgresql://postgres.<ref>:<SENHA>@aws-0-us-west-2.pooler.supabase.com:5432/postgres" \
  --no-owner --no-privileges --schema=public \
  --single-transaction --exit-on-error \
  kids_tutor.dump
```

**A versão do cliente importa.** O Supabase roda PostgreSQL **17**. Se o seu Postgres
local é 16, o `pg_dump`/`pg_restore` do container local também é 16, e restaurar num
servidor mais novo com cliente mais velho não é garantido. Um container descartável
com o cliente 17 resolve as duas pontas:

```bash
docker run --rm -e PGPASSWORD='<SENHA_LOCAL>' -v "$PWD/tmp/backups:/backup" postgres:17-alpine \
  pg_dump -h host.docker.internal -p 5433 -U kids_tutor -d kids_tutor \
  --format=custom --no-owner --no-privileges --no-acl --schema=public -f /backup/migration.dump
```

**2.4 Conferir — os três que importam:**

```sql
-- 1. Tem que ser a revisão corrente. O dump traz alembic_version junto, e é isso
--    que faz o bootstrap reconhecer o banco em vez de tentar detectar a forma.
SELECT version_num FROM alembic_version;

-- 2. Sequences. Se alguma ficou em 1, o primeiro insert depois do corte falha com
--    chave duplicada e parece bug aleatório.
SELECT sequencename, last_value FROM pg_sequences WHERE schemaname = 'public';

-- 3. Contagem exata por tabela, para comparar com o banco local.
--    (n_live_tup é estimativa e mente logo depois de um restore.)
SELECT table_name,
       (xpath('/row/c/text()',
              query_to_xml(format('SELECT count(*) AS c FROM %I.%I', table_schema, table_name),
                           false, true, '')))[1]::text::bigint AS rows
FROM information_schema.tables
WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
ORDER BY table_name;
```

Se `alembic_version` vier vazio, **pare**. Não rode o bootstrap: ele vai tentar
detectar um schema sem versão e falhar na validação de forma sem um motivo claro.

**2.5 O checkpoint que vale mais que o resto.** Antes de tocar na Vercel, aponte o
backend **do seu PC** para o Supabase (`DATABASE_URL` em `apps/api/.env`) e rode como
você roda hoje. Se funciona ponta a ponta a partir do notebook, a única variável
restante no passo seguinte é a Vercel.

---

## 3. Migrations, daqui em diante

Deixam de rodar sozinhas no boot quando a variável `VERCEL` existe (ou com
`RUN_STARTUP_MIGRATIONS=false`). Viram um passo explícito, contra a **direta**:

```bash
cd apps/api
DATABASE_URL="<url direta>" python database_bootstrap.py
```

Rode **antes** do deploy que precisa delas. No caminho da VPS nada muda: o `CMD` do
Dockerfile já roda o bootstrap antes do uvicorn.

### Row level security: a API pública do Supabase não enxerga nada

O Supabase publica todas as tabelas do schema `public` pela Data API (PostgREST e
GraphQL), acessível com a chave publicável — que é pública por desenho. Este app não
usa esse caminho, então a regra para `anon`, `authenticated` e `service_role` é
"nada", aplicada duas vezes pela migration `0023` e reaplicada pelo bootstrap depois
de **todo** upgrade (`apps/api/database_security.py`):

- RLS ligado em toda tabela, **sem nenhuma policy**: nega todas as linhas a quem não
  é dono da tabela.
- Todos os privilégios desses papéis revogados em tabelas, sequences e funções —
  inclusive `TRUNCATE`, que o RLS não cobre — e também os default privileges, para
  uma tabela nova não nascer liberada para `anon`.

O RLS **não** é forçado (`FORCE ROW LEVEL SECURITY`): o backend conecta como
`postgres`, dono das tabelas, e é isso que o deixa funcionar sem policies. Não crie
policy nem `GRANT` para esses papéis sem uma razão explícita; a chave `service_role`
continua servindo só para o bucket de áudio, que fica no schema `storage`.

Conferir depois de rodar o bootstrap:

```sql
-- Nenhuma linha: toda tabela tem RLS e nenhuma é legível pela API pública.
SELECT c.relname
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'public' AND c.relkind = 'r'
  AND (NOT c.relrowsecurity OR has_table_privilege('anon', c.oid, 'SELECT'));
```

Pela própria API, `GET /rest/v1/user` com a chave publicável tem que responder
`401`/`403` (`permission denied`), não `200`.

---

## 4. Projeto da API na Vercel

Novo projeto, **Root Directory = `apps/api`**. Os arquivos já estão no repositório:
`api/index.py` (entrypoint), `vercel.json` (só `maxDuration`) e `.vercelignore`.

Se você migrar para o plano Pro, suba `maxDuration` para 300 no `vercel.json` e
afrouxe os valores da tabela em §5.

### Publicando a API (o push na main **não** faz isso)

Para metas por tópicos, publique a API com a migration `0046` aplicada antes de
usar o frontend novo. Confirme no `/openapi.json` que
`UpdateDailyReadingGoalSchema` inclui `daily_reading_goal_unit`,
`StudyMotivationSchema` inclui `topics_completed_today` e
`UpdateProgrammingTopicSchema` inclui `reading_completed`. A API antiga responde
200 ao salvar a meta, mas ignora a unidade desconhecida e grava o número como
partes. A existência da rota e um `/health` saudável não comprovam compatibilidade.


Um push na `main` sobe os projetos de frontend; a API é deploy explícito. Rode
sempre de uma árvore que esteja exatamente no commit que você quer publicar:

```bash
cd apps/api && vercel --prod
```

**Confira em qual projeto o deploy vai cair antes de rodar.** O vínculo mora em
`apps/api/.vercel/project.json`, que é ignorado pelo git e portanto varia por
máquina e por checkout. Um `orgId` de outra conta com o `projectId` certo deploya
em silêncio no projeto errado — o comando responde "Production: ..." como se
tivesse dado certo, e a API de produção continua velha.

```bash
vercel whoami            # tem que ser a conta dona da API
vercel project inspect   # tem que dizer <conta>/tutor-professor-api
```

Se o vínculo estiver errado, corrija o `orgId` no arquivo (ou apague o arquivo e
refaça o `vercel link`). Em conta pessoal, `vercel link --scope <conta>` falha
com "You cannot set your Personal Account as the scope", e sem `--scope` o modo
não interativo para em `missing_scope`: nesse caso escreva o arquivo à mão com o
`projectId` e o `orgId` corretos.

**Depois de publicar, prove que subiu** — `/health` responde 200 mesmo na versão
antiga e mesmo sem banco, então ele não prova nada sozinho:

```bash
# 401 = a rota nova existe e pede sessão. 404 = ainda é a versão anterior.
curl -s -o /dev/null -w "%{http_code}
" https://tutor-professor-api.vercel.app/api/<rota-nova>
# 401 = o banco responde. 500 = variável de ambiente quebrada (veja abaixo).
curl -s -o /dev/null -w "%{http_code}
" -X POST https://tutor-professor-api.vercel.app/api/auth/login   -H "Content-Type: application/json" -d '{"email":"x@example.invalid","password":"x"}'
```

### Duas armadilhas que custaram tempo na primeira vez

**Não use `rewrites` no `vercel.json`.** A Vercel detecta o FastAPI e roteia tudo
para o app sozinha. Um rewrite catch-all faz o oposto do esperado: ela entrega ao
app o caminho **reescrito** (`/api/index`), não o original, então toda rota
responde 404 — com o app rodando perfeitamente, o que torna o sintoma confuso.

**Cuidado com CRLF ao definir variáveis pelo CLI no Windows.** Um arquivo de
variáveis salvo com quebras de linha do Windows faz cada valor chegar na Vercel
com um **carriage return** no fim. Um `PGSSLMODE` terminado em CR é inválido para
o psycopg2, e o nome do banco na connection string vira `postgres` mais o CR —
então **só as rotas que não tocam o banco funcionam**: `/health` e a lista de
planos respondem 200, e o login devolve 500. Confira depois de subir:

```bash
vercel env pull .env.check --environment=production
grep -c $'
' .env.check    # tem que ser 0
```

### Variáveis de ambiente

**Obrigatórias — sem elas o app não funciona ou não é seguro:**

| Variável | Valor |
|---|---|
| `DATABASE_URL` | pooler, porta 6543, usuário `postgres.<ref>` |
| `SESSION_SECRET` | token novo de 48 bytes |
| `AI_ENCRYPTION_KEY` | token novo de 48 bytes (o mesmo usado no passo 2.1) |
| `APP_ENV` | `production` |
| `RUN_STARTUP_MIGRATIONS` | `false` |
| `AUDIO_CACHE_DIR` | `/tmp/audio_cache` — o bundle é somente leitura |
| `TRUST_PROXY_HEADERS` | `true` — sem isso o limite por IP vira um teto global |
| `CORS_ALLOWED_ORIGINS` | `https://tutorprofessor.vercel.app` |
| `FRONTEND_BASE_URL` | `https://tutorprofessor.vercel.app` |
| `PARENT_COOKIE_SECURE` | `true` |
| `PARENT_COOKIE_SAMESITE` | `none` |
| `ALLOW_GUEST_ACCESS` | `false` |

**Não** defina `DIRECT_DATABASE_URL` na Vercel. Não existe caminho de código que
deva usá-la lá, e a ausência é uma trava.

**Carregadas do que você já tem:** `ADMIN_EMAIL`, `ADMIN_PASSWORD_HASH`,
`GEMINI_API_KEY`, `GEMINI_MODEL`, `SIGNUP_MODE`, `MAX_FAILED_LOGINS`,
`LOGIN_LOCK_MINUTES`, `EMAIL_PROVIDER` + `SMTP_*`, `BILLING_PROVIDER`,
`BILLING_WEBHOOK_SECRET`, `AI_GENERATION_COST_MICROS`, `AUTH_RATE_LIMIT`,
`AI_RATE_LIMIT`, `LOG_FORMAT=json`.

**Google OAuth:** `GOOGLE_REDIRECT_URI` passa a ser `https://<api>/api/auth/google/callback`,
e esse endereço precisa ser adicionado no console do Google, com `https://<web>` como
origem JavaScript autorizada. Defina `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` e
`GOOGLE_REDIRECT_URI`; enquanto faltar um deles, o botão não aparece. Web e API ficam em
domínios diferentes, então o callback não grava cookie: ele devolve ao frontend um código
de uso único, que só o navegador que começou o login consegue trocar pela sessão.

**Para vender** (o painel `/admin` mostra o que ainda falta):

| Variável | Onde | Para quê |
|---|---|---|
| `EMAIL_PROVIDER=smtp` + `SMTP_*` | API | Confirmação de e-mail, senha nova e avisos |
| `EMAIL_FROM`, `EMAIL_REPLY_TO` | API | Remetente, num domínio verificado, e para onde vai a resposta |
| `BILLING_PROVIDER=mercadopago` | API | Liga a assinatura |
| `MERCADOPAGO_ACCESS_TOKEN`, `MERCADOPAGO_WEBHOOK_SECRET` | API | Credenciais do Mercado Pago |
| `SIGNUP_MODE=open` | API | Entrar sem esperar aprovação. Só depois do e-mail funcionar |
| `TERMS_VERSION` | API | Versão dos termos gravada em cada aceite |
| `INTERNAL_EMAILS`, `EXPERIMENT_STAGES` | API | Quem vê os experimentos primeiro (ver `saas-operacao.md`) |
| `NEXT_PUBLIC_SITE_URL` | Web | Endereço oficial, quando houver domínio próprio |
| `NEXT_PUBLIC_SUPPORT_EMAIL` | Web | Contato mostrado no site |
| `NEXT_PUBLIC_LEGAL_NAME`, `NEXT_PUBLIC_LEGAL_DOCUMENT`, `NEXT_PUBLIC_LEGAL_ADDRESS` | Web | Quem presta o serviço, nos termos e na política |

A documentação automática da API (`/docs`) fica desligada na Vercel;
`EXPOSE_API_DOCS=true` liga.

**E-mail pelo Resend:** `SMTP_HOST=smtp.resend.com`, `SMTP_PORT=465`,
`SMTP_USERNAME=resend` e a chave de API em `SMTP_PASSWORD` (marque como sensível). O
domínio de `EMAIL_FROM` precisa estar verificado no Resend. O limite de envio é da conta
do Resend, somando todos os aplicativos que a usam: 100 por dia no plano gratuito.

**Ordem de publicação:** migração do banco, depois a API, depois o frontend. A migração
não roda sozinha na Vercel, e a API nova lê colunas que só existem depois dela.

---

## 5. Limites de tempo

O Hobby corta a requisição em 60s. Os valores ficam em variáveis para você afrouxar
sem mexer em código se mudar de plano:

| Variável | Hobby | Pro |
|---|---|---|
| `maxDuration` (vercel.json) | 60 | 300 |
| `GEMINI_REQUEST_TIMEOUT_SECONDS` | 25 | 40 |
| `MAX_LESSONS_PER_REQUEST` | 1 | 5 |
| `REQUEST_TIME_BUDGET_SECONDS` | 45 | 270 |
| `BOOK_GENERATION_MAX_RETRIES` | 2 | 2 |
| `KOKORO_TIMEOUT_SECONDS` | 20 | 20 |

`KOKORO_TIMEOUT_SECONDS` sobe de 8 para 20 porque a chamada agora atravessa
Vercel → borda Cloudflare → seu notebook; 8s foi calibrado para localhost.

---

## 6. Kokoro pelo túnel

O túnel deixa de expor a API (porta 8001) e passa a expor o Kokoro (porta 8880).

**Se você tiver um domínio no Cloudflare**, use um túnel nomeado com hostname fixo e
defina `KOKORO_URL` como variável estática. Acabou — o resto desta seção não se aplica.

**Com quick tunnel** a URL rotaciona, e variáveis da Vercel são estáticas por deploy.
Então a URL corrente vive numa linha de configuração no banco: o script de publicação
manda a URL nova para `POST /api/runtime/tts-backend` (protegido por
`RUNTIME_SYNC_TOKEN`), e o backend lê com cache de 60s.

> **Segurança, e isto não é opcional.** Hoje o túnel expõe a API, que autentica
> tudo. Apontá-lo para a porta 8880 expõe o **Kokoro sem autenticação nenhuma** —
> quem descobrir o hostname sintetiza no seu notebook à vontade, e a URL fica guardada
> numa linha de banco e nos logs da Vercel. Um hostname aleatório é obscuridade, não
> segurança. Coloque o proxy de segredo compartilhado na frente do Kokoro antes de
> abrir o túnel.

Quando o Kokoro não responde, o comportamento já existente assume: o backend devolve
`audio_url: null` com `fallback_text`, e o navegador lê com `speechSynthesis`. Ou seja,
com o seu PC desligado o app continua funcionando, só com voz de menor qualidade.

---

## 7. Limitações conhecidas

- **Preview deployments do frontend serão bloqueados por CORS**, porque
  `allow_origins` é comparação exata de string. Suportá-los exige `allow_origin_regex`.
- **Cold start** de 1 a 3 segundos depois de ociosidade: o `main.py` é grande e carrega
  SQLAlchemy e cryptography junto.
- **Um domínio próprio** (`app.` e `api.` do mesmo domínio) torna os cookies first-party e ainda dá o hostname fixo do §6. Se em algum
  momento você registrar um, é a melhoria de maior alcance por menos trabalho.

## Processamento em segundo plano

Consulte [Filas no Supabase e Redis na Vercel](filas-redis.md) para ativar o processamento, configurar o Cron e conferir as tarefas no banco.
