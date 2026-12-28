# 08. IA generativa, prompts, limites e uso responsável
@ Letramento 3.6 a 3.10. IA generativa e modelos de linguagem; prompts e LLM; alucinações, vieses, erros de classificação e qualidade dos dados; ética, transparência, privacidade e responsabilidade; avaliação crítica e supervisão humana.

## Como funciona
IA generativa cria conteúdo novo: texto, imagem, áudio, código. O modelo de linguagem de grande escala (LLM) foi treinado com enorme volume de texto e gera a resposta prevendo, a cada passo, o próximo pedaço de texto (token) mais provável no contexto.
Ele não consulta uma base de verdades. Por isso, pode escrever bem e estar errado.

## Prompt
Prompt é a instrução dada ao modelo. Um bom prompt traz:
• tarefa clara;
• contexto;
• formato e limite da resposta;
• exemplos, se ajudarem;
• o texto-base, com pedido para usar só ele.

Um prompt melhor reduz erros, mas não os elimina.

## Limitações
• Alucinação: afirmação falsa com aparência de certa, como lei ou decisão que não existe.
• Viés: dados desiguais geram resultado desigual para certos grupos.
• Erros de classificação: falso positivo aponta problema onde não há. Falso negativo deixa passar o problema.
• Dependência dos dados: dado ruim gera resultado ruim.
• Desatualização: o modelo pode não saber de fatos recentes.

## Uso responsável
• Não coloque dado pessoal ou sigiloso em ferramenta não autorizada.
• Diga quando a IA foi usada, se isso importa para quem recebe.
• Confira fatos, leis e contas na fonte.
• A responsabilidade é de quem usa e assina, e não da ferramenta.
• Decisão que afeta direitos pede supervisão humana real, com poder de discordar do sistema.

## Questões
Q: Um servidor pediu a um assistente de IA um parecer com jurisprudência. O texto veio bem escrito e citou três decisões, mas duas não existem. O fenômeno e a conduta correta são, respectivamente,
- phishing e bloqueio do endereço do remetente. :: Não houve mensagem fraudulenta.
- sobreajuste e aumento do tamanho da resposta. :: O tamanho não corrige a falsidade.
+ alucinação e conferência das citações na fonte oficial. :: O modelo gerou conteúdo plausível e falso. Só a fonte confirma.
- alucinação e novo pedido para que a IA confirme as citações. :: A própria ferramenta pode repetir o erro.
- viés algorítmico e troca do tema do parecer. :: Viés é tratamento desigual de grupos, e trocar o tema não resolve.
E: Texto fluente não é prova de verdade.

Q: Sobre o funcionamento dos modelos de linguagem de grande escala, é correto afirmar que eles
+ geram o texto prevendo os trechos mais prováveis no contexto. :: É a ideia básica da geração por previsão de tokens.
- verificam cada afirmação em fontes oficiais antes de responder. :: Essa conferência não faz parte do funcionamento básico.
- só funcionam com regras gramaticais escritas por especialistas. :: Aprendem padrões a partir de textos.
- entendem a intenção do usuário e por isso não erram. :: Podem interpretar mal e errar.
- copiam a resposta de um banco de perguntas e respostas já revisado. :: Não buscam uma resposta pronta e conferida.
E: O modelo busca o provável, e não o verdadeiro.

Q: Para resumir uma norma interna pública, qual das instruções tende a dar o melhor resultado?
+ “Resuma o texto abaixo em cinco itens, só com o que ele traz.” :: Traz tarefa, formato e fonte.
- “Resuma.” :: Falta contexto e o próprio texto.
- “Fale sobre a norma do jeito que achar melhor.” :: Não define formato nem fonte.
- “Resuma a norma e complete as lacunas com o que parecer provável.” :: Pede conteúdo inventado.
- “Escreva tudo o que sabe sobre essa norma e outras parecidas, sem limite de tamanho.” :: Convida a sair do texto e a inventar.
E: Bom prompt: tarefa, contexto, formato e fonte.

Q: Um sistema de triagem de currículos, treinado com contratações antigas, dá notas mais baixas a candidatas mulheres com a mesma qualificação. A causa mais provável é
- falta de capacidade de processamento. :: Lentidão não explica a diferença por gênero.
- excesso de supervisão humana. :: A supervisão ajudaria a detectar o problema.
- uso de dados de teste no lugar de cópias de segurança. :: As coisas não têm relação entre si.
- alucinação causada por um prompt curto. :: Não se trata de conteúdo inventado.
+ viés herdado dos dados de treinamento. :: O modelo repetiu o padrão desigual das decisões passadas.
E: Dado com desigualdade ensina desigualdade.

Q: Um filtro de IA sinaliza transações suspeitas. Em um dia, sinalizou 40 transações, das quais 10 eram fraudes, e deixou passar 5 fraudes. Os números de falsos positivos e de falsos negativos são, respectivamente,
- 30 e 15. :: 15 é o total de fraudes do dia.
+ 30 e 5. :: 40 − 10 = 30 alertas errados, e 5 fraudes não sinalizadas.
- 5 e 30. :: Trocou os dois erros.
- 40 e 5. :: 40 é o total de alertas, com os acertos.
- 10 e 5. :: 10 são os acertos nos alertas.
E: Falso positivo: alarme sem problema. Falso negativo: problema sem alarme.

Q: Um técnico quer usar uma ferramenta pública de IA, não autorizada pelo órgão, para organizar uma planilha com nomes, CPF e dados de saúde de colegas. A conduta adequada é
+ não inserir os dados e buscar solução autorizada pelo órgão. :: Evita expor dados pessoais e sensíveis a terceiros.
- inserir os dados se o texto gerado for revisado depois. :: A revisão do resultado não desfaz a exposição.
- inserir só os dados de saúde, sem os nomes, mas com o CPF. :: O CPF identifica a pessoa.
- inserir os dados e pedir à ferramenta que os esqueça. :: O pedido não garante a eliminação.
- inserir os dados, já que a finalidade é de trabalho. :: A finalidade não autoriza o envio a ferramenta externa.
E: O que entra na ferramenta pode sair do controle do órgão.

Q: Um órgão adotou sistema de IA que recomenda negar ou conceder benefícios. O servidor confirma todas as recomendações sem ler os casos. Sobre a situação, é correto afirmar que
- a transparência é dispensável, pois a decisão é técnica. :: Quem é afetado deve poder entender a decisão.
- a responsabilidade passa a ser só do fornecedor do sistema. :: O órgão e o agente continuam responsáveis.
- o risco de viés desaparece com a confirmação automática. :: Sem análise, o viés passa sem ser notado.
- a supervisão está garantida, pois uma pessoa confirma cada caso. :: Confirmar sem ler não é supervisionar.
+ a supervisão humana é só aparente, pois falta análise crítica. :: Supervisionar exige examinar e poder discordar.
E: Supervisão real exige leitura, critério e poder de discordar.

## Flashcards
F: O que é alucinação em IA?
V: Conteúdo falso apresentado com aparência de verdadeiro.
F: Como um LLM gera texto?
V: Prevendo, passo a passo, o próximo token mais provável no contexto.
F: O que um bom prompt traz?
V: Tarefa, contexto, formato, limites e, se possível, o texto-base.
F: Falso positivo e falso negativo?
V: Positivo: alerta sem problema. Negativo: problema sem alerta.
F: Quem responde pelo uso do texto gerado por IA?
V: Quem usa e assina, e não a ferramenta.
