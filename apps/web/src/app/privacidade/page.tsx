import type { Metadata } from 'next';

import { LegalPage } from '@/components/legal-page';

export const metadata: Metadata = {
  title: 'Política de privacidade | Tutor and Professor',
  description: 'Quais dados o Tutor and Professor guarda, por quê e como apagar.',
  alternates: { canonical: '/privacidade' },
};

export default function PrivacyPage() {
  return (
    <LegalPage title="Política de privacidade" updated="28 de dezembro de 2026">
      <h2>1. Dados que guardamos</h2>
      <p>Da pessoa titular da conta:</p>
      <ul>
        <li>nome, sobrenome e e-mail, para identificar a conta e permitir o acesso;</li>
        <li>senha, guardada apenas de forma embaralhada e irreversível;</li>
        <li>data, hora e endereço IP dos acessos, para segurança;</li>
        <li>data e versão dos termos aceitos;</li>
        <li>disciplinas que você escolheu publicar, com a data, e denúncias que você enviar;</li>
        <li>situação da assinatura, quando houver;</li>
        <li>chave de IA própria, se você cadastrar uma, guardada com criptografia.</li>
      </ul>
      <p>De cada perfil de estudante: primeiro nome ou apelido, data de nascimento, idiomas, conteúdo de estudo, respostas e datas de estudo. A data de nascimento define a faixa de idade do conteúdo e se o perfil é de um menor de idade.</p>
      <p>Não pedimos CPF, endereço, escola, telefone ou foto para estudar. Contas antigas podem ter um código irreversível derivado do CPF.</p>
      <h2>2. Menores de idade</h2>
      <p>O perfil de um menor de idade fica dentro da conta de um adulto, que declara ser o responsável legal e acompanhar o uso. Recomendamos usar só o primeiro nome ou um apelido. Esse perfil não pode publicar disciplinas nem acessar o que outros estudantes publicam.</p>
      <h2>3. Inteligência artificial</h2>
      <p>Parte do conteúdo é criada por provedores externos de IA, como o Google Gemini. Enviamos o que é preciso para criar o material: tema, nível, idioma, faixa de idade, os textos que você escreve no chat e, quando você pede uma análise, as suas anotações e resultados de estudo. Seu nome, e-mail e data de nascimento não são enviados pelo aplicativo. Não escreva dados pessoais nesses campos.</p>
      <p>Se você cadastrar uma chave própria, as chamadas seguem a política do provedor escolhido.</p>
      <h2>4. Áudio</h2>
      <p>A leitura em voz alta é gerada a partir do texto da lição. O aplicativo não usa o microfone e não grava a sua voz.</p>
      <h2>5. Com quem compartilhamos</h2>
      <ul>
        <li>provedores de hospedagem (Vercel), banco de dados (Supabase), envio de e-mail (Resend) e IA, para o serviço funcionar;</li>
        <li>Mercado Pago, quando você assina um plano. Os dados de pagamento são informados a ele e nunca chegam até nós;</li>
        <li>autoridades, quando a lei obrigar.</li>
      </ul>
      <p>Se você deixar uma disciplina pública, outras contas de adultos veem e copiam o nome, a descrição, as aulas, as questões e os flashcards dela, sem o seu nome. Anotações, respostas e progresso não são mostrados. O aplicativo tenta barrar nome, e-mail, telefone e CPF, mas essa verificação é automática e pode falhar: não escreva dados pessoais no que for publicar.</p>
      <p>Aulas que a IA cria só a partir do nome da matéria e do tópico podem ser reaproveitadas por outras contas, sem indicar quem as pediu.</p>
      <p>Quem denuncia um conteúdo não é identificado para o autor.</p>
      <p>Esses provedores podem processar dados fora do Brasil. Não vendemos dados nem usamos o seu estudo para publicidade.</p>
      <h2>6. Por quanto tempo</h2>
      <p>Guardamos os dados enquanto a conta existir. Quando você a apaga, os dados da conta e dos perfis são removidos do aplicativo na hora, inclusive as disciplinas públicas. As cópias que outras contas já fizeram continuam com elas, sem ligação com você. Cópias de segurança e registros exigidos por lei podem permanecer pelo prazo necessário.</p>
      <h2>7. Seus direitos</h2>
      <p>Na área da conta você pode baixar uma cópia dos seus dados, corrigir informações, encerrar sessões abertas e apagar a conta. Para outros pedidos previstos na LGPD, use o canal de contato indicado no início desta página.</p>
      <h2>8. Neste aparelho</h2>
      <p>O navegador guarda a sua sessão, o tema, o idioma e o ponto em que você parou. Não usamos cookies de publicidade.</p>
      <h2>9. Segurança</h2>
      <p>Usamos conexão criptografada, separação dos dados por conta e controle de acesso. Nenhum sistema é totalmente imune. Se ocorrer um incidente que possa causar risco ou dano relevante, avisaremos as pessoas afetadas e a Autoridade Nacional de Proteção de Dados, como a LGPD exige.</p>
      <h2>10. Mudanças</h2>
      <p>Avisaremos antes de mudanças relevantes nesta política.</p>
    </LegalPage>
  );
}
