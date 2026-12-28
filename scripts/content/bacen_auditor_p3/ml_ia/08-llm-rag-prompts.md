# 08. LLMs, embeddings, RAG e prompts
@ 6 LLMs: pré-treino, fine-tuning e alinhamento; embeddings, similaridade de cosseno, busca semântica e bancos vetoriais; RAG; engenharia de prompts; multimodal e difusão.

## Etapas de um LLM
• Pré-treino: prevê o próximo token em muito texto.
• Fine-tuning: ajusta a uma tarefa ou estilo. LoRA ajusta poucos parâmetros.
• Alinhamento (como RLHF): usa preferências humanas para respostas úteis e seguras.

Temperatura baixa: respostas mais previsíveis. Não garante verdade.

## Embeddings e RAG
Embedding: vetor que guarda sentido. Cosseno: 1 mesma direção, 0 sem relação. Banco vetorial busca os mais próximos.

RAG: divide documentos em trechos, cria vetores, recupera, reordena (reranking) e responde com base neles.
• Trecho grande: ruído. Pequeno: perde contexto. Sobreposição ajuda.
• Avalie em duas partes: recuperou o certo? Respondeu fiel ao trecho?

Fato que muda: RAG. Formato ou estilo: fine-tuning.

## Prompts e outros modelos
• Diga papel, tarefa, contexto, formato e critério. Few-shot: dê exemplos.
• Saída estruturada: peça JSON com esquema e valide.
• Multimodal: texto, imagem, áudio. Difusão: gera imagem retirando ruído aos poucos.

## Questões
Q: Um assistente precisa responder com base em normas que mudam toda semana e citar a fonte. A solução mais adequada é
- prompt mais longo, com pedido para não errar. :: O pedido não traz a informação.
- fine-tuning semanal, com as normas gravadas nos pesos. :: É caro, atrasa e não garante a citação.
- temperatura zero, sem acesso às normas. :: O modelo não conheceria as mudanças.
- modelo maior, treinado com textos antigos. :: Continuaria desatualizado.
+ RAG, com busca nas normas atuais a cada pergunta. :: Atualiza a base sem treinar de novo e permite citar.
E: Conhecimento que muda fica fora do modelo.

Q: Em um RAG, a resposta está errada. Os trechos recuperados não continham a informação, que existe na base. O ajuste deve começar
- na base: exclusão dos documentos que têm a resposta. :: Agravaria o erro.
+ na recuperação: divisão, vetores, filtros e reordenação. :: O modelo não recebeu o que precisava.
- na geração: temperatura, estilo e tamanho da resposta. :: A geração não cria a informação que faltou.
- no alinhamento: novas preferências humanas para o modelo. :: O problema não é de preferência.
- na interface: cores, botões e mensagens de espera. :: Não altera a busca.
E: Primeiro veja o que foi recuperado. Depois, o que foi escrito.

Q: Dois vetores, a = (3, 4) e b = (4, 3), representam dois textos. A similaridade de cosseno entre eles é
+ 0,96. :: 24 / (5 x 5).
- 0,04. :: É a distância de cosseno: 1 - 0,96.
- 1,00. :: Exigiria a mesma direção.
- 0,48. :: Dividiu por 50.
- 24. :: É o produto escalar, sem dividir pelos tamanhos.
E: Produto escalar dividido pelo produto dos tamanhos.

Q: Um órgão quer que o modelo sempre responda no estilo e no formato dos seus pareceres, com termos padronizados. O conteúdo jurídico já é fornecido em cada pedido. A técnica voltada a isso é
- o reranking, com nova ordem dos documentos. :: Trata da recuperação.
- o RAG, com todas as leis em um banco vetorial. :: O conteúdo já é fornecido.
+ o fine-tuning, com exemplos de pareceres no padrão. :: Ajusta forma e estilo de resposta.
- a difusão, com geração a partir de ruído. :: É técnica usada sobretudo em imagens.
- o pré-treino, com um modelo criado do zero. :: Custo desproporcional ao objetivo.
E: Antes do ajuste, teste exemplos no prompt: pode bastar.

Q: Um sistema lê a resposta do modelo por programa, e às vezes ela vem com texto extra que quebra a leitura. A melhor prática é
- aumentar a temperatura, para variar o formato. :: Tornaria o formato menos estável.
- pedir educadamente que o modelo evite texto extra. :: Ajuda, mas não garante.
- retirar os exemplos de formato do prompt. :: Exemplos ajudam a manter o padrão.
- aceitar qualquer resposta e corrigir à mão depois. :: Não funciona em escala.
+ exigir saída com esquema definido e validá-la no sistema. :: Formato controlado e verificação antes do uso.
E: Peça, restrinja e valide.

Q: Em um RAG sobre normas longas, cada documento inteiro virou um único trecho. As respostas ficaram imprecisas. O motivo provável é que
- o banco vetorial só aceita trechos de uma palavra. :: Não há esse limite.
- o cosseno não funciona com documentos em português. :: O cosseno compara vetores de qualquer língua.
- o modelo gerador só lê os títulos dos documentos. :: Ele lê o texto recebido.
+ o vetor mistura muitos assuntos e perde precisão na busca. :: Trechos menores representam melhor cada tema.
- trechos longos impedem a criação de vetores. :: O vetor é criado, mas representa mal.
E: Divida por seções, com alguma sobreposição.

Q: Ao reduzir a temperatura de um LLM para perto de zero, espera-se que as respostas fiquem
- mais atuais, com dados posteriores ao treino. :: Temperatura não traz informação nova.
+ mais previsíveis, mas não necessariamente verdadeiras. :: O modelo escolhe os tokens mais prováveis, que podem estar errados.
- sempre verdadeiras, pois o modelo deixa de inventar. :: Alucinação pode ocorrer com qualquer temperatura.
- mais curtas, com número menor de tokens. :: O tamanho é controlado por outros meios.
- mais criativas, com maior variedade de palavras. :: É o efeito de aumentar a temperatura.
E: Estável não quer dizer correto.

Q: Sobre LLMs, avalie as afirmativas a seguir.\nI. No few-shot, exemplos da tarefa são incluídos no próprio prompt.\nII. O alinhamento por preferências humanas elimina o risco de respostas falsas.\nIII. O reranking reordena os trechos recuperados pela relevância para a pergunta.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: Reduz problemas, mas não elimina erros.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: Exemplos no prompt e nova ordenação dos trechos.
- II e III, apenas. :: A II é falsa.
E: Zero-shot: sem exemplo. Few-shot: com alguns.

## Flashcards
F: RAG ou fine-tuning?
V: RAG: fatos que mudam e citação. Fine-tuning: estilo e formato.
F: O que mede o cosseno?
V: O ângulo entre vetores: 1 é a mesma direção.
F: O que faz o alinhamento?
V: Ajusta o modelo às preferências humanas de utilidade e segurança.
F: Como avaliar um RAG?
V: Separe a recuperação da fidelidade da resposta.
