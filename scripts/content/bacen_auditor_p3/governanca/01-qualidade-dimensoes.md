# 01. Dimensões da qualidade e perfilamento
@ 7 Dimensões da qualidade: exatidão ou acurácia, completude, consistência, validade, unicidade, integridade, atualidade e tempestividade; perfilamento, regras, indicadores e monitoramento.

## As dimensões
• Exatidão (acurácia): o dado corresponde à realidade.
• Validade: respeita formato, tipo, domínio ou regra.
• Completude: não falta o que é obrigatório.
• Consistência: não há contradição entre registros ou bases.
• Unicidade: cada entidade aparece uma vez.
• Integridade: as ligações entre os dados se mantêm (toda chave estrangeira existe).
• Atualidade: o dado reflete a situação presente.
• Tempestividade: chega a tempo de ser usado.

## A distinção que a FGV cobra
Válido não é exato. Um CPF pode passar no dígito verificador e pertencer a outra pessoa.

Atual não é tempestivo. O saldo pode estar certo e atualizado, mas chegar depois da reunião.

Um mesmo defeito pode afetar várias dimensões. Marque a que o enunciado descreve de forma direta.

## Perfilar, regrar, medir
Perfilamento (profiling) descobre como o dado é: tipos, nulos, valores distintos, faixas, padrões e chaves candidatas. Vem antes de criar regras.

Regra diz como o dado deve ser. Indicador mede o quanto a regra é cumprida. Monitoramento repete a medida ao longo do tempo e alerta quando passa do limite.

Exemplo: 980 mil de 1 milhão de registros com CNPJ preenchido dão completude de 98%.

## Questões
Q: Uma instituição enviou ao supervisor uma base em que todos os CPFs têm 11 dígitos e dígito verificador correto. Ao cruzar uma amostra com os documentos, a equipe descobriu que 6% dos CPFs pertencem a pessoas diferentes das indicadas no campo “nome”. Considerando as dimensões da qualidade, a base apresenta falha de
- completude, pois o titular correto está ausente do registro. :: O campo está preenchido. O problema é o valor.
- tempestividade, pois o erro só foi achado depois do envio. :: A dimensão trata do prazo de entrega do dado, e não da descoberta do erro.
+ exatidão, embora atenda à regra de validade do campo. :: O formato está certo, mas o valor não corresponde à realidade.
- unicidade, pois duas pessoas passam a ter o mesmo CPF. :: O enunciado não fala em registros repetidos.
- validade, embora atenda ao requisito de exatidão. :: Os dois conceitos foram trocados: o formato é válido.
E: Validade compara o dado com a regra. Exatidão compara o dado com o mundo real.

Q: Para decidir intervenções no dia, um analista consulta os saldos das reservas das 10h. O arquivo traz os valores corretos desse horário, mas só fica disponível às 18h, quando a mesa já encerrou. A dimensão da qualidade diretamente comprometida é a
- completude. :: Não há informação de dado ausente.
+ tempestividade. :: O dado está certo, mas chega depois do momento de uso.
- exatidão. :: Os valores do horário estão corretos.
- validade. :: Não há violação de formato ou de domínio.
- consistência. :: Não há contradição entre fontes.
E: Pergunte se o dado chegou a tempo da decisão. Se não, falta tempestividade.

Q: Em uma base de contratos, foram encontradas 1.200 operações com código de cliente que não existe na tabela de clientes. O carregamento foi feito sem as restrições do banco. O problema e o controle mais adequado são, respectivamente,
- falta de completude e preenchimento do código com valor padrão. :: O campo está preenchido, e o valor padrão esconderia o problema.
- falta de atualidade e aumento da frequência da carga. :: Carregar mais vezes não impede a referência órfã.
- falta de unicidade e criação de índice no código do cliente. :: O código não está repetido, e índice comum não valida a referência.
+ quebra de integridade e checagem de chave estrangeira na carga. :: Há referências órfãs, que a restrição ou o teste de referência impediria.
- falta de validade e checagem do tamanho do código. :: O código pode ter o tamanho certo e não existir.
E: Integridade, aqui, é a referencial: toda referência aponta para algo que existe.

Q: Antes de definir as regras de qualidade de uma base recebida de outro órgão, a equipe levantou, para cada coluna, o percentual de nulos, a quantidade de valores distintos, os valores mínimo e máximo e os formatos mais frequentes. Essa atividade é
+ o perfilamento, que descreve o conteúdo real dos dados. :: O levantamento mostra como o dado é, sem corrigi-lo.
- o enriquecimento, que acrescenta atributos de fontes externas. :: Nenhum atributo foi acrescentado.
- a limpeza, que corrige os valores fora do padrão. :: Nada foi alterado na base.
- a reconciliação, que compara os totais de duas fontes. :: Só uma base foi examinada.
- o monitoramento, que verifica as regras a cada nova carga. :: As regras ainda não existem.
E: Primeiro se conhece o dado, depois se define como ele deveria ser.

Q: Uma tabela tem 50.000 registros. O campo “data de nascimento” está vazio em 2.000 deles e, entre os preenchidos, 960 trazem datas futuras. O indicador de completude do campo e o percentual de valores válidos entre os preenchidos são, respectivamente,
- 98% e 96%. :: Os dois indicadores foram trocados.
- 96% e 94,08%. :: O segundo valor usou o total como denominador.
- 96% e 98,08%. :: O segundo valor usou 50.000 como base: 960 é 1,92% do total, e não dos preenchidos.
- 94,08% e 98%. :: 94,08% é a parcela de preenchidos e válidos sobre o total.
+ 96% e 98%. :: Preenchidos: 48.000 de 50.000. Válidos: 47.040 de 48.000.
E: Leia o denominador. “Entre os preenchidos” muda a base do cálculo.

Q: O sistema de cadastro informa que uma cooperativa está ativa. O sistema de supervisão, alimentado pela mesma origem, informa que ela foi liquidada. Nenhum dos campos está vazio, e os dois códigos pertencem à lista permitida. Com base apenas nessas informações, é correto afirmar que há falha de
+ consistência, pois as duas bases se contradizem sobre o mesmo fato. :: A contradição entre bases é o que o enunciado descreve.
- completude, pois falta a data em que a situação mudou. :: O enunciado não trata esse campo como obrigatório.
- unicidade, pois a cooperativa aparece em dois sistemas. :: Estar em dois sistemas não é duplicação dentro de uma base.
- validade, pois um dos códigos não deveria ser aceito. :: Os dois pertencem ao domínio permitido.
- exatidão do cadastro, pois a supervisão tem o dado certo. :: O enunciado não permite saber qual sistema está certo.
E: A inconsistência prova que alguém está errado, mas não diz quem.

Q: Um painel mostra que a completude de um arquivo mensal ficou em 99,5% por dois anos e caiu para 91% neste mês, ainda acima da meta de 90%. O comportamento mais adequado do monitoramento é
- reduzir a meta para 85%, para evitar alertas futuros. :: Isso esconderia o problema.
- descartar o histórico, pois ele não reflete a situação atual. :: O histórico é o que permite ver o desvio.
- completar os vazios com a média e encerrar o caso. :: Altera o dado sem investigar a causa.
- não alertar, pois o indicador continua acima da meta. :: O limite fixo não capta a mudança de comportamento.
+ alertar sobre a queda brusca em relação ao histórico. :: O desvio em relação ao histórico importa, mesmo com a meta cumprida.
E: Bom monitoramento combina limite fixo e comparação com o histórico.

Q: Sobre qualidade de dados, avalie as afirmativas a seguir.\nI. Um valor pode ser válido e, ainda assim, inexato.\nII. Eliminar registros duplicados melhora a unicidade e sempre aumenta a completude.\nIII. A mesma base pode ter qualidade suficiente para um uso e insuficiente para outro.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: Eliminar duplicatas não preenche campos vazios.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: Validade não garante exatidão, e qualidade é adequação ao uso.
- II e III, apenas. :: A II é falsa, e a I é verdadeira.
E: Qualidade se mede em relação à finalidade, com regras definidas por quem usa o dado.

## Flashcards
F: Validade ou exatidão?
V: Validade: respeita a regra. Exatidão: corresponde à realidade.
F: Atualidade ou tempestividade?
V: Atualidade: reflete a situação presente. Tempestividade: chega a tempo do uso.
F: O que é perfilamento?
V: Exame do conteúdo real dos dados: nulos, faixas, padrões e distintos.
F: Contradição entre dois sistemas fere qual dimensão?
V: Consistência.
F: Referência a um cliente que não existe fere qual dimensão?
V: Integridade.
