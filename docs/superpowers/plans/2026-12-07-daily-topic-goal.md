# Meta diária por tópicos

Objetivo aprovado: permitir partes lidas ou tópicos completos por dia, editáveis no dashboard e em Objetivos. Uma configuração por perfil, preservando metas antigas como partes. Um tópico conta ao concluir a leitura ou marcar como estudado, uma vez por dia; mudar para dominado não duplica.

- [x] Cobrir via HTTP: configuração de unidade, validação, persistência, partes não concluem tópicos, conclusão e deduplicação.
- [x] Adicionar unidade parts/topics ao perfil, migração 0046 e bootstrap. Calcular tópicos concluídos pelos eventos do dia do próprio perfil, filtrados pelas matérias acessíveis.
- [x] Reutilizar editor de meta na página inicial, dashboard e Objetivos, com botões 1 e 2 tópicos e quantidade personalizada, estados de salvar/erro/cancelar.
- [x] Atualizar indicador da leitura e lembrete para respeitar a unidade.
- [x] Rodar teste HTTP, verificação de migração, TypeScript e ESLint dos arquivos alterados.

- [x] Playwright: cinco fluxos de edição/conclusão e regressão em 1440px e 390px passaram. Revisão independente sem pendências após corrigir contagem de revisões.
