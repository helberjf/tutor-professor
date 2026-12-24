# TODO — De app pessoal a SaaS

Roteiro para transformar o **Tutor and Professor** em um produto que qualquer
pessoa possa assinar, pagar e usar sem você no meio do caminho.

Boa parte já foi feita. O que está marcado com `[x]` está no código e coberto
por teste; o que continua `[ ]` é o que falta, com o motivo.

---

## 1. Bloqueadores — o que impedia cobrar de qualquer pessoa

- [x] **Fechar o inquilino anônimo.** Uma requisição sem sessão recebia o perfil
      compartilhado (`user_id IS NULL`). Agora responde 401 e nenhum perfil sem
      dono é criado. `ALLOW_GUEST_ACCESS=true` traz o comportamento antigo de
      volta para uma instalação de uma família só.
- [x] **Provar o isolamento em vez de confiar nele.**
      `scripts/test_tenant_isolation.py` faz três coisas: audita todas as rotas
      de dados exigindo que resolvam o inquilino por um helper conhecido, audita
      as rotas `/api/admin` exigindo a checagem de administrador, e tenta a
      invasão de verdade — a conta A pedindo o estudante da conta B espera 404.
- [x] **Recuperação de senha.** `services/email_service.py` (SMTP, com backend
      `console` para dev e CI), tokens de uso único guardados como hash, e as
      telas `/forgot-password`, `/reset-password` e `/verify-email`.
- [x] **Custo de IA amarrado ao plano.** Limite por dia, que não acumula: 3 no
      gratuito, 10 no Família, 50 no Estudo.
- [x] **Backend fora do seu PC.** API na Vercel e banco no Supabase
      (`docs/deploy-vercel-supabase.md`).
- [ ] **Configurar o que é de fora do código:** envio de e-mail, credenciais do
      Google e do Mercado Pago, dados legais e contato. Com isso, trocar
      `SIGNUP_MODE` para `open`. O painel `/admin` mostra o que falta.

---

## 2. Fundação multi-tenant

- [x] Toda rota de dados resolve o inquilino por um helper único, verificado por
      auditoria estática a cada execução do teste.
- [x] Chaves de IA guardadas com chave própria (`AI_ENCRYPTION_KEY`), envelope
      versionado e janela de rotação — girar `SESSION_SECRET` não torna mais as
      chaves ilegíveis.
- [ ] Introduzir `Account` como raiz do inquilino, com `User` pertencendo a ela.
      Hoje `User` acumula os dois papéis. Necessário para "família com dois
      responsáveis" e para o plano por assento.
- [ ] Substituir `user_is_admin()` (comparação com `ADMIN_EMAIL`) por papel
      persistido (`User.role`), auditável e transferível.
- [x] Quebrar `main.py` em routers por domínio (`apps/api/routers/`). O arquivo
      ainda guarda funções compartilhadas.
- [ ] Trilha de auditoria: quem aprovou, revogou, apagou, exportou.

## 3. Autoatendimento

- [x] E-mail transacional com verificação de endereço e redefinição de senha.
      Os dois fluxos respondem igual para um endereço que existe e um que não —
      caso contrário viram uma forma de descobrir quem tem conta aqui.
- [x] Fila de aprovação opcional: `SIGNUP_MODE=manual` (padrão, o de hoje) ou
      `open`, em que o e-mail verificado é a barreira.
- [x] Trocar senha, encerrar todas as sessões, exportar os dados, apagar a conta.
- [ ] Trocar o e-mail da conta.
- [x] Cadastro curto (nome, e-mail, senha e aceite) e primeiros passos em uma
      tela só: quem vai estudar, idioma e nível.
- [x] Entrar com Google, por código de uso único. Falta ligar as credenciais.
- [ ] Mensagem específica quando o provedor de IA está fora do ar — hoje o
      usuário vê a mensagem de crédito, que não é o que aconteceu.

## 4. Monetização

- [x] `Subscription`, `UsageRecord` e `BillingEvent` no banco; catálogo de planos
      em código (`services/billing_service.py`), porque preço muda por deploy
      revisável e não por linha editada em produção.
- [x] Planos: Gratuito (1 estudante, 3 usos de IA por dia), Família (R$ 34,90 —
      3 estudantes, 10 por dia), Estudo (R$ 69 — estudantes ilimitados, 50 por
      dia), Escola (sob consulta, não self-serve).
- [x] Limites em um lugar só (`Entitlement`): estudantes na criação do perfil,
      gerações via crédito. Mensagem de erro diz o que fazer, não só "não".
- [x] Trial de 14 dias sem cartão e sem gateway. Ao expirar, cai para o gratuito
      com os dados preservados em leitura.
- [x] `past_due` continua com acesso: um cartão que falhou hoje de manhã não tira
      a lição do estudante antes de o gateway terminar as tentativas.
- [x] Webhook `POST /api/billing/webhook` com assinatura HMAC sobre o corpo cru e
      idempotência por id de evento — a reentrega que todo gateway faz não
      aplica o efeito duas vezes.
- [x] Assinatura pelo Mercado Pago: assinar, voltar do pagamento, cancelar e
      receber avisos.
- [ ] **Ligar e testar de verdade** com credenciais de teste: uma assinatura, um
      cancelamento e um reembolso.
- [ ] Ver faturas dentro do app (hoje, no Mercado Pago).
- [ ] Nota fiscal e regime tributário. Dá mais trabalho que o código.

## 5. Operação e conformidade

- [x] Custo por conta: uma linha em `usagerecord` por geração, com custo
      estimado por chamada (`AI_GENERATION_COST_MICROS`) até o provedor devolver
      contagem de tokens. Consulta pronta em `docs/saas-operacao.md`.
- [x] Rate limiting em login, cadastro e geração — por conta e por endereço.
      Limitação conhecida e documentada: o contador é por worker do uvicorn.
- [x] Logs estruturados em JSON com `account_id`, `request_id`, rota, status e
      duração; requisição lenta sai como warning; `X-Request-ID` volta na
      resposta para o usuário poder citar.
- [x] Áudio em cache deixou de ser um diretório público: link assinado de curta
      duração, com verificação de path traversal.
- [x] Ensaio de restauração automatizado: `scripts/restore-drill.sh` restaura o
      dump num banco descartável, roda as migrações e confere as linhas.
- [ ] **Rodar o ensaio uma vez e anotar o tempo.** O script existe; o número que
      importa é quanto tempo uma restauração real leva no seu servidor.
- [x] Erros do navegador chegam ao log da API.
- [x] Fuzzing da API e das telas (`docs/testing.md`), uma vez por semana no CI.
- [ ] Sentry (ou equivalente) para exceções. Os logs cobrem o "o quê"; falta o
      alerta.
- [ ] Religar o GitHub Actions, parado desde novembro de 2026 por cobrança.
- [ ] Ambiente de staging com dados sintéticos.
- [x] LGPD, direitos do titular: `GET /api/account/export` e
      `POST /api/account/delete`, ambos na área da conta. A exclusão remove na
      ordem certa porque o esquema não tem cascade.
- [x] Política de privacidade e termos publicados, com aceite registrado.
- [ ] **Revisão jurídica** dos dois, e os dados de quem presta o serviço.
- [ ] DPA com o provedor de IA e confirmação de que o treinamento sobre os dados
      enviados está desligado.
- [ ] Retenção definida: quanto tempo o histórico fica após o cancelamento.

## 6. Produto e mercado

- [x] Módulos por conta: a parte de programação (currículo, decks, LeetCode) sai
      desligada e é ativada em Configurações. Resolve também o problema de
      posicionamento: o app é para estudantes em geral, e quem programa liga.
- [x] Página inicial para visitantes e `/planos`, com preço e perguntas frequentes.
- [ ] Imagens reais do app na página inicial.
- [ ] Analytics de produto: ativação, retenção D7/D30, conversão trial→pago.
- [ ] Relatório semanal por e-mail ao responsável — é o que faz o pagante
      perceber valor e renovar.
- [ ] Suporte: caixa de entrada, FAQ, changelog.
- [ ] Modo escola: turmas, atribuição de lições, painel do professor. É onde
      está o ticket alto.
- [x] Interface em português e inglês.

---

## 7. Decisões que continuam suas

1. **Gateway.** Mercado Pago está implementado. O Pix em assinaturas é limitado lá:
   confirme com eles antes de prometer Pix na página.
2. **Preço.** Os valores nos planos são um ponto de partida ancorado em custo
   estimado, não uma pesquisa de mercado.
3. **B2C ou escola.** O modelo de dados já comporta os dois; a landing page, não.
4. **Quanto de IA incluir.** 3, 10 e 50 por dia são chutes informados. O
   `usagerecord` existe justamente para você trocar chute por número depois do
   primeiro mês.

## 8. Definição de pronto para o v1 pago

- [x] Teste automatizado prova que a conta A não enxerga nada da conta B.
- [x] Uma pessoa cria conta, verifica e-mail, testa 14 dias e usa o produto sem
      ação manual sua.
- [x] Você consegue responder, por conta, quanto ela custou em IA neste mês.
- [ ] Ela consegue **pagar** — o código existe; faltam as credenciais e um
      pagamento de teste.
- [ ] Restauração de backup executada e cronometrada pelo menos uma vez.
- [x] Política de privacidade e termos publicados e aceitos no cadastro.
