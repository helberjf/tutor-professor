# Impressão de toda a matéria

Abra uma matéria em Programação ou Outras matérias e toque em **Imprimir toda a matéria**, acima do resumo. O navegador abre uma nova aba com o documento completo e a janela de impressão. Escolha a impressora ou **Salvar como PDF**. Se cancelar, o botão da nova aba permite imprimir novamente.

O documento contém sumário, tópicos na ordem do curso, textos das aulas com formatação, exemplos de código, quizzes com respostas e explicações, flashcards da aula e anotações pessoais. Usa o conteúdo carregado da matéria; não gera aulas nem consome créditos de IA. Flashcards adicionais do baralho e questões de simulados ficam em suas respectivas telas.

O formato A4 tem hierarquia de títulos, identificação do caderno, numeração de páginas nos navegadores compatíveis e blocos de exercícios que permanecem juntos quando cabem em uma página. Textos e códigos longos podem continuar na página seguinte. A prévia também se adapta a telas pequenas.

Tópicos sem conteúdo gerado aparecem identificados no documento e em um aviso na primeira página. A opção fica desativada enquanto os tópicos carregam ou quando a matéria está vazia. Se o navegador bloquear a nova aba, a tela orienta a permitir sua abertura.

Validação: `npm run test:subject-print` em `apps/web`. Para incluir abertura da aba, paginação e geração de PDF em Chromium: `node scripts/test-subject-print.mjs --browser`.

O teste de integração `npx playwright test e2e/subjects/subject-print.spec.ts --project=chromium` usa contas e banco descartáveis. Cobre Programação e Outras matérias em desktop e celular, impressão automática e manual, conteúdo pendente, matéria vazia, popup bloqueado e ausência de chamadas de geração de IA. Salva capturas da tela e da prévia e anexa os PDFs ao relatório.
