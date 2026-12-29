import type { Metadata } from 'next';
import Link from 'next/link';

import { LegalPage } from '@/components/legal-page';

export const metadata: Metadata = {
  title: 'Termos de uso | Tutor and Professor',
  description: 'As regras de uso do Tutor and Professor.',
  alternates: { canonical: '/termos' },
};

// The text behind TERMS_VERSION in the API. Changing what it says means changing
// that version too, so the record of who accepted what stays true.
export default function TermsPage() {
  return (
    <LegalPage title="Termos de uso" updated="28 de dezembro de 2026">
      <h2>1. Quem pode usar</h2>
      <p>A conta é de uma pessoa maior de 18 anos, que pode estudar nela e criar perfis para outras pessoas sob a sua responsabilidade.</p>
      <p>A data de nascimento informada no primeiro acesso define se um perfil é de um menor de 18 anos. Nesse caso, o titular declara ser o responsável legal por essa pessoa e se compromete a acompanhar o uso do aplicativo. O menor não tem conta, senha nem e-mail próprios.</p>
      <h2>2. Conta</h2>
      <ul>
        <li>Cada conta usa um e-mail. Informe dados verdadeiros e mantenha a sua senha em segredo.</li>
        <li>Se você suspeitar que outra pessoa entrou na sua conta, troque a senha e avise pelo e-mail de contato.</li>
        <li>Um cadastro novo pode depender da confirmação do e-mail ou da aprovação do administrador.</li>
        <li>Podemos suspender uma conta em caso de fraude, uso indevido, risco à segurança, falta de pagamento ou violação destes termos. Avisamos antes quando possível, com oportunidade de baixar os dados.</li>
      </ul>
      <h2>3. Planos, teste e pagamento</h2>
      <ul>
        <li>Os preços e limites em vigor estão na página de <Link className="font-bold text-primary-dark underline" href="/planos">planos</Link>.</li>
        <li>O teste gratuito dura 14 dias, não pede cartão e termina sozinho. Depois dele, a conta volta ao plano gratuito e os seus dados continuam disponíveis.</li>
        <li>A assinatura é mensal e se renova até ser cancelada. O pagamento é processado pelo Mercado Pago.</li>
        <li>Você cancela quando quiser, na área da conta. O plano continua valendo até o fim do período já pago.</li>
        <li>Você pode desistir da contratação em até 7 dias e receber todo o valor de volta, como garante o art. 49 do Código de Defesa do Consumidor. Basta pedir pelo e-mail de contato; a devolução é feita pelo mesmo meio de pagamento.</li>
        <li>Depois dos 7 dias, não há devolução proporcional do período em curso, salvo quando a lei determinar.</li>
        <li>Uma mudança de preço é avisada com pelo menos 30 dias de antecedência.</li>
      </ul>
      <h2>4. Inteligência artificial</h2>
      <p>O conteúdo criado por IA pode conter erros. Ele é material de apoio e deve ser conferido antes de ser tratado como definitivo. No perfil de um menor de idade, essa conferência cabe ao responsável.</p>
      <p>Cada plano tem um limite diário de criações com IA. Não use o serviço para gerar conteúdo ilegal, ofensivo ou impróprio para a idade do perfil.</p>
      <h2>5. O que não é permitido</h2>
      <ul>
        <li>Dividir uma conta entre pessoas sem vínculo para fugir dos limites do plano.</li>
        <li>Tentar acessar dados de outra conta ou prejudicar o funcionamento do serviço.</li>
        <li>Criar contas por meios automáticos, com dados de outra pessoa ou para repetir o teste gratuito.</li>
        <li>Revender o acesso sem contrato.</li>
        <li>Publicar conteúdo ilegal, ofensivo, discriminatório ou sexual, dados pessoais de qualquer pessoa ou material copiado sem autorização.</li>
      </ul>
      <h2>6. Conteúdo</h2>
      <p>O que você cria é seu. Você nos autoriza a guardar e processar esse conteúdo apenas para prestar o serviço. O conteúdo próprio do aplicativo é nosso ou licenciado.</p>
      <p>Aulas, questões e flashcards que a IA cria a partir só do nome de uma matéria e de um tópico podem ser reaproveitados para outras contas que pedirem o mesmo tema, sem indicar quem pediu primeiro. O que usa instruções suas não é reaproveitado.</p>
      <h3 id="disciplinas-abertas">Disciplinas públicas</h3>
      <ul>
        <li>Uma disciplina só fica pública se você escolher. Sem a sua escolha, ela é privada.</li>
        <li>Ao publicar, você autoriza, sem custo, que outras contas de adultos vejam e copiem dentro do aplicativo o nome, a descrição, as aulas, as questões e os flashcards. O seu nome não aparece.</li>
        <li>Anotações, resumos, respostas, progresso e instruções para a IA nunca são publicados.</li>
        <li>Você pode voltar a deixar privada quando quiser. Ela sai do repositório na hora, mas quem já copiou fica com a cópia.</li>
        <li>Só deixe pública uma disciplina que você pode compartilhar. Você responde pelo conteúdo que publicar.</li>
        <li>O perfil de um menor de idade não pode publicar nem acessar o repositório.</li>
        <li>Não revisamos o que outros estudantes publicam. Confira antes de usar para estudar.</li>
        <li>Qualquer conta pode denunciar um conteúdo. Podemos tirá-lo do ar enquanto analisamos e retirá-lo de vez se violar estes termos. Se discordar, escreva para o e-mail de contato.</li>
      </ul>
      <h2>7. Disponibilidade e responsabilidade</h2>
      <p>Trabalhamos para manter o serviço no ar, mas podem ocorrer manutenções e interrupções, inclusive por falha dos provedores de hospedagem, banco de dados, e-mail, pagamento e IA de que ele depende. Se algo não funcionar, avise pelo e-mail de contato para podermos corrigir.</p>
      <p>Você pode baixar uma cópia dos seus dados a qualquer momento na área da conta. Nada nestes termos limita os direitos garantidos pelo Código de Defesa do Consumidor.</p>
      <h2>8. Encerramento</h2>
      <p>Você pode apagar a conta na área da conta. A exclusão remove os perfis e o histórico, cancela a assinatura e não pode ser desfeita.</p>
      <h2>9. Avisos e mudanças</h2>
      <p>Os avisos sobre a conta, a cobrança e estes termos são enviados ao e-mail cadastrado ou mostrados no aplicativo. Avisaremos antes de mudanças relevantes. No cadastro, registramos a data e a versão dos termos aceitos.</p>
      <h2>10. Disposições gerais</h2>
      <p>Se uma cláusula for considerada inválida, as demais continuam valendo. Deixar de exigir o cumprimento de uma regra em algum momento não significa abrir mão dela.</p>
      <h2>11. Lei e foro</h2>
      <p>Vale a lei brasileira, com foro no domicílio do consumidor.</p>
    </LegalPage>
  );
}
