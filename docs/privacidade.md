# Política de Privacidade — rascunho

> **Este é um rascunho técnico, não um documento jurídico pronto.** Ele descreve
> com precisão o que o software realmente faz hoje, para que um advogado possa
> transformá-lo em uma política válida. A versão curta está publicada em
> `/privacidade`; antes de vender, os campos entre
> `[colchetes]` precisam ser preenchidos e o texto precisa de revisão jurídica,
> especialmente quanto às contas que criam perfis de menores de idade.

**Controlador:** [razão social, CNPJ, endereço]
**Encarregado (DPO):** [nome e e-mail de contato]
**Última atualização:** [data]

---

## 1. O que este serviço é

O Tutor and Professor é um aplicativo de estudo. A conta pertence a uma pessoa
adulta, que pode estudar na própria conta e também criar perfis para outras
pessoas sob a sua responsabilidade — inclusive menores de idade.

**A conta é sempre do adulto.** Um perfil de estudante não cria conta, não tem
senha e não recebe e-mail: ele existe dentro da conta do titular. Quando o perfil
é de um menor de idade, valem também as seções escritas para esse caso.

## 2. Dados que coletamos

**Do responsável (titular da conta)**

| Dado | Por quê | Base legal sugerida |
|---|---|---|
| Nome e sobrenome | Identificar a conta | Execução de contrato |
| E-mail | Login, verificação, redefinição de senha | Execução de contrato |
| CPF (apenas como hash, só em contas criadas até dezembro de 2026) | Evitava contas duplicadas; não é mais pedido | Execução de contrato |
| Data, hora e versão dos termos aceitos | Provar o aceite | Execução de contrato |
| Senha (hash PBKDF2-HMAC-SHA256, 260.000 iterações, salt por senha) | Autenticação | Execução de contrato |
| Data e hora de acessos, IP da requisição (em log) | Segurança e limite de abuso | Legítimo interesse |
| Chave de API de IA, se você fornecer (criptografada) | Usar seu próprio provedor de IA | Execução de contrato |

**Do perfil de estudante**

| Dado | Por quê |
|---|---|
| Primeiro nome ou apelido | Personalizar as lições |
| Data de nascimento | Definir a faixa de idade do conteúdo e saber se o perfil é de um menor de idade (ver Termos, item 1.1) |
| Idioma de origem e idioma-alvo | Escolher o conteúdo |
| Respostas, acertos, erros e datas de estudo | Repetição espaçada e relatório de progresso |

Não pedimos endereço, escola, telefone ou foto de ninguém. **Quando o perfil for de uma criança ou adolescente, recomendamos usar
apenas o primeiro nome ou um apelido.**

## 3. Consentimento do responsável

O cadastro é feito por um adulto. A data de nascimento informada ao criar o perfil é o
que diz se o perfil é de um menor de idade; quando for, o titular declara ser o
responsável legal por essa pessoa e que **o uso será acompanhado por um adulto**,
como está nos Termos de Uso (item 1.1). Registramos a data e a hora desse aceite
junto com a conta.

## 4. Inteligência artificial

Parte do conteúdo é gerada por um provedor de IA externo ([nome do provedor]).

- O que é enviado ao provedor: o tema ou assunto de estudo, o nível, o idioma, a
  faixa de idade, os textos escritos no chat e, quando a pessoa pede uma análise,
  as anotações e os resultados de estudo.
- O que o aplicativo **não** envia: o nome do estudante, a data de nascimento, o
  e-mail do titular ou qualquer identificador da conta.
- Se você configurar a sua própria chave de API, as chamadas saem sob a sua
  conta no provedor e passam a seguir a política dele.
- Temos [acordo de tratamento de dados / DPA] com o provedor e o treinamento de
  modelos sobre os dados enviados está [desativado — confirmar e documentar].

## 5. Áudio

A leitura em voz alta é gerada por um serviço de síntese de voz e o arquivo fica
em cache no servidor. Os links de áudio são assinados e expiram em poucas horas.
Nenhum áudio do estudante é gravado: o aplicativo não usa o microfone.

## 6. Com quem compartilhamos

- Provedor de IA (item 4).
- Provedor de hospedagem ([nome]) e de e-mail transacional ([nome]).
- Gateway de pagamento, quando houver assinatura paga: ele recebe nome, e-mail e
  dados de cobrança. **Não armazenamos número de cartão em nenhum momento.**
- Autoridades, quando houver obrigação legal.

Não vendemos dados e não usamos os dados de estudo para publicidade — em nenhuma
conta, e muito menos nos perfis de menores de idade.

## 7. Por quanto tempo guardamos

- Enquanto a conta existir.
- Após o cancelamento: [X dias] para permitir recuperação, e depois exclusão.
- Após pedido de exclusão: apagamos imediatamente os dados da conta e dos
  perfis. Backups em rotação ainda contêm os dados por até [Y dias] e são
  sobrescritos no ciclo normal.
- Registros exigidos por lei (por exemplo, logs de acesso pelo Marco Civil da
  Internet) são mantidos pelo prazo legal.

## 8. Seus direitos (LGPD, art. 18)

Você pode, a qualquer momento e sem falar com ninguém:

- **Obter uma cópia dos seus dados** — área da conta, ou `GET /api/account/export`.
- **Apagar a conta e tudo que está sob ela** — área da conta, ou
  `POST /api/account/delete`. É irreversível e pede a senha novamente.
- **Corrigir dados** — a área da conta permite editar nome, perfil e preferências.
- **Encerrar sessões** em todos os aparelhos.

Para qualquer outro pedido: [e-mail do encarregado]. Prazo de resposta: 15 dias.

## 9. Segurança

- Todo o tráfego passa por HTTPS.
- Senhas nunca são armazenadas em texto claro.
- Chaves de API de IA são criptografadas com uma chave dedicada, separada da que
  assina as sessões.
- Cada conta enxerga apenas os próprios dados; isso é verificado por testes
  automatizados a cada alteração do código.
- Tentativas repetidas de senha bloqueiam o acesso temporariamente.

## 10. Fora do Brasil

Os provedores de IA, hospedagem e e-mail podem processar dados fora do Brasil.
[Descrever as salvaguardas: cláusulas contratuais, região do provedor.]

## 11. Mudanças nesta política

Avisaremos por e-mail antes de mudanças relevantes.

---

## Pendências antes de publicar

- [ ] Revisão por advogado com prática em LGPD, incluindo o caso das contas que
      criam perfis de menores de idade.
- [ ] Preencher todos os `[colchetes]`.
- [ ] Confirmar e anexar o DPA do provedor de IA e a desativação de treinamento.
- [ ] Definir os prazos de retenção `[X]` e `[Y]`.
- [ ] Se houver venda fora do Brasil: avaliar COPPA (EUA) e GDPR-K (UE), que têm
      exigências diferentes desta política.
