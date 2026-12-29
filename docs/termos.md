# Termos de Uso — rascunho

> **Rascunho técnico, não documento jurídico pronto.** Descreve o que o serviço
> realmente faz para que um advogado escreva a versão válida. Campos entre
> `[colchetes]` precisam ser preenchidos.

**Prestador:** definido na publicação, pelas variáveis `NEXT_PUBLIC_LEGAL_*`
**Última atualização:** 28 de dezembro de 2026

---

## 1. Quem pode usar

O serviço é contratado por uma pessoa maior de 18 anos, que pode estudar na
própria conta e também criar perfis para outras pessoas sob a sua
responsabilidade.

**A data de nascimento é pedida ao criar o perfil de estudante, logo depois do
cadastro, e fica editável na área da conta.**
É ela que define se um perfil é de um menor de 18 anos — o aplicativo não pergunta
"é criança?", ele calcula a partir da data, e a faixa acompanha o aniversário
sozinha.

### 1.1 Perfil de menor de idade — uso acompanhado

Quando a data de nascimento indicar menos de 18 anos:

- o titular da conta declara ser o **responsável legal** por essa pessoa;
- **o uso do aplicativo deve ser acompanhado por um adulto responsável.** O menor
  não tem conta, senha ou e-mail próprios: estuda dentro da conta do responsável,
  que responde por ela;
- o conteúdo gerado é produzido para a faixa de idade do perfil, e o responsável
  continua sendo quem confere o que foi gerado (item 4);
- essa condição é mostrada no próprio aplicativo, no cadastro e na área da conta,
  e não depende de o responsável ter lido este documento.

## 2. Conta

- Um e-mail por conta. Você é responsável por manter a senha em segredo.
- Novos cadastros podem aguardar aprovação do administrador ou apenas a
  confirmação do e-mail, conforme a configuração do serviço.
- Podemos suspender uma conta que viole estes termos, com aviso quando possível.

## 3. Planos, pagamento e teste

- Os planos, preços e limites vigentes aparecem em `/planos`.
- O teste gratuito dura 14 dias, não pede cartão e termina sozinho. Ao
  terminar, a conta volta ao plano gratuito: **os dados continuam lá**, com os
  limites desse plano.
- Cobrança recorrente mensal pelo Mercado Pago, renovada automaticamente até o cancelamento.
- Cancelamento a qualquer momento, com efeito ao fim do período já pago. Não há
  reembolso proporcional de período em curso, salvo o direito de arrependimento
  de 7 dias previsto no art. 49 do Código de Defesa do Consumidor.
- Reajuste de preço é avisado com [30] dias de antecedência.

## 4. Uso da inteligência artificial

- O conteúdo gerado por IA pode conter erros. **Ele é material de estudo, não
  fonte de verdade**, e deve ser conferido antes de virar estudo definitivo.
  Quando o perfil for de um menor de idade, essa conferência cabe ao responsável.
- Cada plano inclui uma franquia diária de gerações, que não acumula. Você também pode usar a sua
  própria chave de API, sem consumir a franquia.
- É proibido usar o serviço para gerar conteúdo ilegal ou ofensivo, ou conteúdo
  impróprio para a faixa de idade do perfil que vai recebê-lo.

## 5. O que você não pode fazer

- Compartilhar uma conta entre pessoas ou famílias diferentes para burlar limites
  de plano.
- Tentar acessar dados de outra conta, sondar falhas sem autorização, ou
  automatizar acesso de forma a degradar o serviço.
- Revender o acesso sem contrato específico.

## 6. Conteúdo

- O conteúdo que você cria (matérias, anotações, perfis) é seu. Você nos dá
  licença de armazená-lo e processá-lo apenas para prestar o serviço.
- O conteúdo próprio do aplicativo é nosso ou licenciado.
- Uma disciplina só fica pública por escolha de um adulto. Publicar autoriza outras
  contas de adultos a ver e copiar aulas, questões e flashcards dentro do
  aplicativo, sem o nome do autor. Voltar a deixar privada vale na hora, mas não
  desfaz cópias já feitas. Perfis de menores não publicam nem acessam o repositório.
- Conteúdo público pode ser denunciado, ocultado durante a análise e retirado.

## 7. Disponibilidade

O serviço é oferecido "como está", sem garantia de disponibilidade
ininterrupta. Fazemos backups diários, mas você é responsável por exportar seus
dados se precisar de uma cópia própria — a exportação está na área da conta.

## 8. Limitação de responsabilidade

Na máxima extensão permitida pela legislação brasileira, nossa
responsabilidade fica limitada ao valor pago pelo serviço nos últimos [12]
meses. Nada aqui limita direitos que o Código de Defesa do Consumidor garante.

## 9. Encerramento

Você pode apagar a conta a qualquer momento pela área da conta. A exclusão é
irreversível e remove os perfis de estudante e todo o histórico.

## 10. Foro e lei aplicável

Lei brasileira. Foro do domicílio do consumidor.

---

## Pendências antes de publicar

- [ ] Revisão por advogado.
- [ ] Definir `NEXT_PUBLIC_LEGAL_*` e `NEXT_PUBLIC_SUPPORT_EMAIL` na Vercel. Sem
      elas, as páginas avisam que a versão é preliminar.
- [x] Publicar junto com a [Política de Privacidade](privacidade.md) (`/termos` e
      `/privacidade`) e exigir o aceite no cadastro, registrando data e versão.
- [ ] Mudou o texto da página? Mude também `TERMS_VERSION` na API.
