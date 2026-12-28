# 06. Computação em nuvem para dados
@ 3 Nuvem: modelos de serviço e implantação; armazenamento; bancos e serviços analíticos gerenciados; serverless, elasticidade, custos, continuidade, portabilidade e conformidade.

## Modelos de serviço
• IaaS: máquina virtual. O cliente cuida do sistema operacional para cima.
• PaaS: plataforma pronta. O cliente cuida da aplicação e dos dados.
• SaaS: aplicação pronta. O cliente cuida do uso, dos acessos e dos dados.

Responsabilidade compartilhada: dados e acessos são sempre do cliente.

## Implantação e armazenamento
• Pública, privada, comunitária e híbrida.
• Objeto: arquivos por chave, barato, ideal para data lake. Bloco: disco de máquina. Arquivo: pasta compartilhada.
• Classes frias: guardar é barato, e recuperar custa mais e demora.

## Conceitos que caem
• Escalabilidade: capacidade de crescer. Elasticidade: cresce e diminui sozinha, conforme a demanda.
• Serverless: há servidor, mas o provedor cuida. Paga pelo uso. Pode ter partida a frio.
• Multi-AZ: cópia em outra zona, com troca automática. Réplica de leitura: melhora a leitura.
• Aprisionamento (lock-in): formatos abertos e contêineres reduzem.
• Conformidade: local dos dados, criptografia e trilha de auditoria.

## Questões
Q: Em um banco de dados gerenciado do tipo PaaS, é responsabilidade do órgão contratante
- cuidar da energia e da refrigeração das salas. :: É tarefa do provedor.
- trocar os discos com defeito do centro de dados. :: É tarefa do provedor.
- atualizar o programa que cria as máquinas virtuais. :: O hipervisor é do provedor.
- aplicar correções no sistema operacional do servidor. :: É tarefa do provedor no PaaS.
+ definir quem acessa os dados e com quais permissões. :: Dados e acessos ficam sempre com o cliente.
E: O provedor cuida da nuvem. O cliente cuida do que põe nela.

Q: Um serviço analítico usa 4 servidores durante a noite e 40 no fechamento do mês, e volta a 4 sem ação da equipe. A característica é a
- escalabilidade vertical, que aumenta uma máquina. :: Mudou o número de servidores.
+ elasticidade, que ajusta os recursos à demanda. :: Aumenta e reduz de forma automática.
- portabilidade, que permite trocar de provedor. :: Não houve troca de provedor.
- redundância, que mantém cópias em outra região. :: Não se trata de cópias.
- alta disponibilidade, que evita paradas por falha. :: O motivo é a demanda, e não a falha.
E: Elástico estica e volta.

Q: Um órgão ativou uma réplica de leitura em modo assíncrono e acredita estar protegido contra a perda de qualquer gravação. A avaliação correta é que
- há perda, pois a réplica apaga os dados antigos. :: Ela não tem essa função.
- não há perda, pois toda réplica é síncrona. :: O enunciado diz que é assíncrona.
- há perda total, pois a réplica guarda só índices. :: Ela guarda os dados.
+ pode haver perda, pois a réplica pode estar atrasada. :: As últimas gravações podem não ter chegado.
- não há perda, pois a réplica aceita gravações. :: Em regra, ela só aceita leitura.
E: Alta disponibilidade pede cópia síncrona e troca automática.

Q: Documentos precisam ser guardados por 10 anos e são consultados cerca de uma vez por ano. A opção de menor custo adequada é
- o armazenamento em bloco de alto desempenho. :: Caro para dados pouco acessados.
- o banco em memória com réplicas em três zonas. :: Muito caro para esse uso.
+ o armazenamento de objetos em classe fria. :: Guarda barata para acesso raro.
- o armazenamento de objetos em classe de acesso frequente. :: Paga por um desempenho desnecessário.
- o disco da máquina virtual, sem cópia de segurança. :: Risco de perda e custo maior.
E: Confira o custo e o prazo da recuperação antes de escolher.

Q: Uma função serverless valida arquivos que chegam poucas vezes ao dia. Em relação a uma máquina ligada o tempo todo, ela oferece
+ cobrança pelo uso, com possível atraso na primeira execução. :: Sem uso, em regra, não há custo de execução. A partida a frio é a contrapartida.
- cobrança fixa por mês, com resposta sempre imediata. :: A cobrança é por uso, e pode haver partida a frio.
- controle total do sistema operacional pela equipe. :: O controle é do provedor.
- execução sem servidor físico, com código na rede. :: Há servidores, cuidados pelo provedor.
- execução sem limite de tempo e de memória. :: As funções têm limites.
E: Serverless: sem servidor para você cuidar.

Q: Para reduzir a dependência de um único provedor de nuvem em um projeto analítico, a escolha mais eficaz é
+ usar formatos abertos e contêineres. :: Dados e aplicações podem ser levados com menos esforço.
- assinar contrato mais longo com o provedor. :: Prolonga a dependência.
- guardar as senhas em mais de uma planilha. :: Cria risco de segurança e não ajuda.
- aumentar o número de zonas usadas no provedor. :: Melhora a disponibilidade no mesmo provedor.
- usar só serviços exclusivos do provedor atual. :: Aumenta a dependência.
E: Portabilidade se decide no desenho.

Q: Órgãos de saúde de vários estados usam uma mesma infraestrutura de nuvem, criada para requisitos legais comuns a eles. O modelo de implantação é
- híbrido, pois os órgãos ficam em estados diferentes. :: Localização não define o modelo.
- público, pois mais de um órgão usa a infraestrutura. :: A nuvem pública é aberta ao público em geral.
- multinuvem, pois há vários usuários da infraestrutura. :: Multinuvem é o uso de vários provedores.
+ comunitário, pois atende organizações com interesses comuns. :: É a definição desse modelo.
- privado, pois os requisitos legais são restritos. :: A privada atende uma só organização.
E: Uma organização: privada. Um grupo com o mesmo fim: comunitária.

Q: Sobre nuvem, avalie as afirmativas a seguir.\nI. No IaaS, o cliente é responsável pelo sistema operacional da máquina virtual.\nII. No SaaS, o cliente deixa de ter responsabilidade sobre os dados.\nIII. Recursos esquecidos ligados são causa comum de custo desnecessário.\nEstá correto o que se afirma em
- I, apenas. :: A III também é verdadeira.
- II, apenas. :: A responsabilidade pelos dados permanece.
- I e II, apenas. :: A II é falsa.
+ I e III, apenas. :: Divisão do IaaS e controle de gastos.
- II e III, apenas. :: A II é falsa.
E: Contratar o serviço não transfere o dever de proteger os dados.

## Flashcards
F: IaaS, PaaS e SaaS?
V: Máquina virtual; plataforma; aplicação pronta.
F: Escalabilidade ou elasticidade?
V: Capacidade de crescer; ajuste automático para mais e para menos.
F: O que é sempre do cliente?
V: Dados e controle de acesso.
F: Como reduzir o aprisionamento?
V: Formatos abertos, contêineres e padrões.
