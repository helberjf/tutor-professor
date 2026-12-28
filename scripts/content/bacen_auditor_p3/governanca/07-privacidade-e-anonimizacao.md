# 07. Privacidade desde a concepção e anonimização
@ 7 Privacidade desde a concepção e por padrão; necessidade, adequação e minimização; anonimização, pseudonimização, mascaramento e tokenização; proteção em análises, modelos e ambientes de teste.

## Desde a concepção e por padrão
• Desde a concepção: a proteção entra no projeto antes da primeira linha de código.
• Por padrão: a configuração inicial é a mais protetora. O usuário não precisa agir para ter privacidade.

## Técnicas
• Anonimização: o dado não se liga mais à pessoa, com meios técnicos razoáveis. Deixa de ser dado pessoal, salvo se o processo puder ser revertido.
• Pseudonimização: troca o identificador e guarda a ligação em separado. Continua sendo dado pessoal.
• Mascaramento: esconde parte do valor (XXX.456.789-XX).
• Tokenização: troca o valor por um código sem relação matemática com ele. A tabela de correspondência fica em cofre.
• Generalização: idade 37 vira faixa de 30 a 39.
• Supressão: remove o campo ou o registro.

## Reidentificação
Tirar o nome não basta. CEP, data de nascimento e sexo, juntos, podem identificar alguém. São os quase-identificadores.

• k-anonimato: cada combinação de quase-identificadores aparece em pelo menos k registros.
• l-diversidade: cada grupo tem valores sensíveis variados.
• Privacidade diferencial: ruído calibrado limita o que se aprende sobre uma pessoa.

Em teste, use dados sintéticos ou mascarados, e não a cópia da produção. Modelos também podem memorizar dados pessoais do treino.

## Questões
Q: Para enviar uma base a pesquisadores, um órgão removeu nome e CPF e atribuiu um número a cada pessoa. Manteve CEP completo, data de nascimento e sexo. A tabela que liga número e CPF ficou guardada no órgão. Para o órgão, a base enviada é
- anonimizada, pois os pesquisadores não têm a tabela de ligação. :: O órgão pode reverter, e a combinação dos campos também identifica.
+ pseudonimizada e continua sujeita à LGPD. :: A ligação existe em separado, e a pessoa pode ser reidentificada.
- pseudonimizada e, por isso, fora do alcance da LGPD. :: Só o dado anonimizado sai do alcance da lei.
- mascarada e, por isso, equivalente a dado público. :: Não houve ocultação parcial, e mascarar não torna o dado público.
- anonimizada, pois o nome e o CPF foram removidos. :: A tabela e os quase-identificadores permitem a reidentificação.
E: Se alguém guarda a chave de volta, é pseudonimização.

Q: Em uma base divulgada, cada combinação de faixa etária, município e sexo aparece em pelo menos 5 registros. Em um desses grupos, os 5 registros têm o mesmo diagnóstico de saúde. Sobre essa base, é correto afirmar que ela
- atende à l-diversidade, pois o grupo tem 5 registros. :: Faltam valores sensíveis variados no grupo.
- atende à privacidade diferencial, pois os dados foram agrupados. :: Não houve ruído calibrado.
- atende a 5-anonimato e, por isso, impede qualquer descoberta. :: O grupo homogêneo permite descobrir o diagnóstico.
- não atende a 5-anonimato, pois o diagnóstico se repete. :: O k-anonimato olha os quase-identificadores, e não o valor sensível.
+ atende a 5-anonimato, mas expõe o diagnóstico do grupo. :: Não se sabe qual é o registro, mas o valor sensível é igual para todos.
E: k-anonimato protege contra achar o registro. A l-diversidade protege o valor sensível.

Q: Uma equipe copia a base de produção, com dados reais de clientes, para o ambiente de testes, onde fornecedores têm acesso amplo. A medida que melhor reduz o risco e preserva a utilidade dos testes é
+ usar dados sintéticos com os mesmos formatos. :: O teste continua possível sem expor pessoas reais.
- pedir aos fornecedores que não consultem os dados pessoais. :: Depende só da boa vontade de quem acessa.
- trocar o nome do banco para esconder a origem dos dados. :: O nome não altera o conteúdo.
- cifrar o disco do servidor de testes e manter os acessos. :: Quem tem acesso ao sistema continua vendo os dados.
- copiar apenas metade dos registros da produção. :: Os dados restantes continuam reais e expostos.
E: Ambiente de teste costuma ter controle mais fraco. Evite levar dado real para lá.

Q: Um aplicativo foi lançado com o compartilhamento de localização ligado. Quem quiser privacidade deve entrar em três telas para desligá-lo. A prática contraria a ideia de privacidade
- por padrão, pois o aplicativo não poderia usar localização. :: O uso pode ser legítimo. O problema é a opção inicial.
+ por padrão, pois a configuração inicial deveria ser a mais protetora. :: O usuário não deveria precisar agir para estar protegido.
- diferencial, pois não há ruído nos dados de localização. :: Trata-se de técnica estatística, alheia ao caso.
- por tokenização, pois a localização deveria virar um código. :: O problema não é a forma de armazenar.
- por anonimização, pois a localização identifica o aparelho. :: O enunciado trata da configuração inicial.
E: Por padrão: sem fazer nada, o usuário já está protegido.

Q: Um sistema de pagamentos substitui o número do cartão por um código aleatório. O número original fica em um cofre separado, e o código não permite calculá-lo. A técnica usada é a
- função hash com sal. :: O resultado é calculado a partir do valor, e não sorteado.
- generalização. :: Ela troca o valor por uma faixa ou categoria.
+ tokenização. :: O código não tem relação matemática com o valor, e a correspondência fica no cofre.
- criptografia simétrica. :: Nela, o valor pode ser recalculado com a chave.
- supressão. :: Ela remove o valor, sem substituto.
E: Token: sorteado e guardado em cofre. Cifra: calculada e revertida com chave.

Q: Um analista aplicou uma função hash sem sal ao CPF e afirmou que a base ficou anônima. A crítica correta é que
- a função hash pode ser revertida com a chave pública. :: Hash não usa chave pública nem é revertida por ela.
- a função hash só funciona com textos, e não com números. :: O CPF pode ser tratado como texto.
- a função hash gera valores diferentes para o mesmo CPF. :: Sem sal, o mesmo CPF gera sempre o mesmo valor.
+ é viável testar todos os CPFs possíveis. :: O conjunto de CPFs é limitado, e o ataque por enumeração é viável.
- o hash aumenta o tamanho do campo e revela o CPF. :: O tamanho não revela o valor original.
E: Poucos valores possíveis tornam o hash simples adivinhável.

Q: Um órgão vai publicar estatísticas de renda por município. Em um município, há só um beneficiário na faixa mais alta. A providência adequada antes da publicação é
- incluir o CPF parcial, para dar transparência. :: Aumenta o risco.
- publicar, pois a tabela não traz nomes. :: Com um único caso, moradores podem identificar a pessoa.
- publicar com aviso de que a reidentificação é proibida. :: O aviso não impede a identificação.
- trocar a faixa de renda por outra escolhida ao acaso. :: Falseia a estatística.
+ agregar faixas ou suprimir a célula com contagem muito baixa. :: Evita que a estatística revele a renda de uma pessoa.
E: Contagem pequena também identifica. Fixe um mínimo por célula.

Q: Sobre proteção de dados em análises e modelos, avalie as afirmativas a seguir.\nI. Um modelo pode reproduzir dados pessoais presentes no seu treino.\nII. Minimizar é coletar todos os dados possíveis e restringir o acesso a eles.\nIII. Dado anonimizado pode voltar a ser pessoal se a reidentificação se tornar viável com esforços razoáveis.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: Minimizar é coletar e usar só o necessário.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: Modelos podem memorizar, e a lei considera a possibilidade de reversão.
- II e III, apenas. :: A II é falsa, e a I é verdadeira.
E: Anonimização é avaliada com os meios disponíveis, que mudam com o tempo.

## Flashcards
F: Dado pseudonimizado é pessoal?
V: Sim. A ligação com a pessoa pode ser refeita.
F: O que são quase-identificadores?
V: Campos que, combinados, podem identificar alguém: CEP, nascimento, sexo.
F: O que o k-anonimato garante?
V: Cada combinação de quase-identificadores aparece em pelo menos k registros.
F: Token ou cifra?
V: Token não se calcula e fica em cofre. Cifra se reverte com a chave.
