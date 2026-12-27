# 06. URLs pré-assinadas: acesso com prazo no S3 e no CloudFront

## Mapa da aula
A DVA-C03 acrescentou uma habilidade sobre URLs que dão acesso seguro e por tempo limitado. Nesta aula:

• por que não passar arquivos pela sua API;
• URLs pré-assinadas do S3 para baixar e enviar;
• validade, permissões e credenciais;
• presigned POST e controle de tamanho;
• URLs e cookies assinados do CloudFront;
• como escolher entre S3 e CloudFront;
• diagnóstico de erros.

## O problema que elas resolvem
Um bucket deve ficar privado, mas o usuário precisa baixar uma nota fiscal ou enviar uma foto. Há caminhos ruins:

• tornar o objeto público: qualquer pessoa acessa, sem prazo;
• colocar uma chave da AWS no navegador: a chave pode ser copiada;
• passar o arquivo pela Lambda: aumenta custo e tempo, e o limite de carga da função atrapalha.

Com uma URL assinada, a sua API autentica o usuário, confere se ele pode acessar aquele arquivo e devolve um endereço temporário. A transferência ocorre direto com o S3 ou o CloudFront.

## Como funciona a URL pré-assinada do S3
A URL contém a operação, o bucket, a chave do objeto, o prazo e uma assinatura feita com as credenciais de quem a gerou.

Pontos centrais:

• A URL tem as permissões de quem assinou. Se essa role não pode ler o objeto, a URL não funciona.
• Gerar a URL não chama o S3. O SDK a calcula localmente, mesmo que o objeto não exista ou falte permissão. O erro só aparece no uso.
• Quem tem a URL pode usá-la até o fim do prazo, quantas vezes quiser. Ela não é de uso único.
• A assinatura vale para uma operação e um objeto. Uma URL de GET não serve para PUT.

## Gerar uma URL para baixar
No SDK v3, use getSignedUrl do pacote @aws-sdk/s3-request-presigner. O prazo padrão é de 900 segundos.

Monte a chave do objeto a partir do usuário autenticado. Se o código aceitar qualquer chave enviada pelo cliente, um usuário poderá pedir o arquivo de outro.

```typescript
import { GetObjectCommand, S3Client } from "@aws-sdk/client-s3";
import { getSignedUrl } from "@aws-sdk/s3-request-presigner";

const s3 = new S3Client({});

export async function urlDaNota(usuarioId: string, notaId: string): Promise<string> {
  if (!/^[0-9]+$/.test(notaId)) throw new Error("Nota inválida");
  const comando = new GetObjectCommand({
    Bucket: process.env.BUCKET!,
    Key: `notas/${usuarioId}/${notaId}.pdf`,
  });
  return getSignedUrl(s3, comando, { expiresIn: 300 });
}
```

## Quanto tempo a URL vale
O prazo máximo com Signature Version 4 é de 7 dias pelo SDK ou pela CLI. Pelo console, o máximo é de 12 horas.

A URL também para de funcionar quando a credencial que a assinou expira. Uma função Lambda usa credenciais temporárias. Por isso, uma URL pedida com 7 dias pode falhar bem antes.

Use o menor prazo que atende ao caso: minutos para um download imediato. O S3 verifica o prazo no início da requisição. Um download que começou antes do fim pode continuar, mas uma nova tentativa depois do prazo falha.

Para cancelar uma URL antes da hora, retire a permissão de quem assinou ou o acesso ao objeto. Não existe um botão para revogar uma única URL.

## Enviar arquivos
Para upload, há duas opções:

• PUT pré-assinado: simples, para um objeto de até 5 GB. O cliente deve enviar os mesmos cabeçalhos que foram assinados. No SDK v3, o Content-Type só entra na assinatura se você o incluir em signableHeaders.
• Presigned POST: usa um formulário e uma política com condições. Uma delas é content-length-range, que limita o tamanho do arquivo.

Se o requisito é impedir arquivos acima de um tamanho, o presigned POST atende diretamente. Para arquivos muito grandes, use multipart upload, com uma URL para cada parte.

No navegador, configure o CORS do bucket com a origem, o método e os cabeçalhos usados. O CORS não dá permissão: ele só informa ao navegador que a origem é aceita.

```typescript
import { S3Client } from "@aws-sdk/client-s3";
import { createPresignedPost } from "@aws-sdk/s3-presigned-post";
import { randomUUID } from "node:crypto";

const s3 = new S3Client({});

export function prepararUpload(usuarioId: string) {
  return createPresignedPost(s3, {
    Bucket: process.env.BUCKET!,
    Key: `fotos/${usuarioId}/${randomUUID()}.jpg`,
    Conditions: [
      ["content-length-range", 1, 5 * 1024 * 1024],
      ["eq", "$Content-Type", "image/jpeg"],
    ],
    Fields: { "Content-Type": "image/jpeg" },
    Expires: 300,
  });
}
```

## URL assinada do CloudFront
O CloudFront tem seu próprio mecanismo, com um par de chaves:

1. Você cria um par de chaves e envia a chave pública ao CloudFront.
2. A chave pública entra em um key group, associado ao comportamento de cache da distribuição.
3. A aplicação assina a URL com a chave privada, guardada no Secrets Manager.
4. O CloudFront valida a assinatura antes de entregar o conteúdo.

A política pode ser simples (canned), só com a data de expiração, ou personalizada (custom). A personalizada aceita data de início, endereço IP e curingas no caminho.

Diferente do S3, a assinatura não usa credenciais do IAM. Assim, a validade não depende da duração da sessão de uma role.

```typescript
import { getSignedUrl } from "@aws-sdk/cloudfront-signer";

export function urlDoVideo(videoId: string, chavePrivada: string): string {
  return getSignedUrl({
    url: `https://videos.exemplo.com/aulas/${encodeURIComponent(videoId)}.mp4`,
    keyPairId: process.env.CHAVE_PUBLICA_ID!,
    privateKey: chavePrivada,
    dateLessThan: new Date(Date.now() + 60 * 60 * 1000).toISOString(),
  });
}
```

## URL assinada ou cookie assinado?
• URL assinada: melhor para um arquivo, ou para clientes que não aceitam cookies.
• Cookies assinados: melhores para muitos arquivos, como os segmentos de um vídeo ou uma área de assinantes, sem mudar as URLs atuais.

Nos dois casos, bloqueie o acesso direto ao bucket. Use Origin Access Control (OAC) e uma bucket policy que permita somente a distribuição. Sem isso, alguém poderia contornar o CloudFront e buscar o arquivo no S3.

## S3 ou CloudFront?
Escolha a URL pré-assinada do S3 quando:

• o acesso é ocasional ou o objetivo é upload;
• não há necessidade de cache global.

Escolha o CloudFront quando:

• os usuários estão em várias regiões do mundo;
• o mesmo conteúdo é baixado muitas vezes;
• você precisa de domínio próprio, restrição por IP ou cookies.

Não coloque uma URL pré-assinada do S3 como solução de cache: ela aponta para o bucket, e não para a distribuição.

## Diagnóstico
• AccessDenied ao usar a URL: a role que assinou não tem a permissão, falta acesso à chave do KMS ou existe uma negação na bucket policy.
• Request has expired: o prazo terminou, ou o relógio de quem assinou estava errado.
• ExpiredToken: a credencial temporária terminou antes do prazo pedido.
• SignatureDoesNotMatch: método, cabeçalho, Região ou URL diferente do que foi assinado.
• Erro de CORS só no navegador: falta a regra do bucket para a origem ou o método.
• 403 do CloudFront: key pair errado, data vencida ou política que não combina com a URL.

## Boas práticas
• Autentique e autorize antes de gerar a URL.
• Use prazos curtos e chaves de objeto criadas pelo servidor.
• Não registre a URL completa em logs: a assinatura dá acesso.
• Dê à role somente a ação e o prefixo necessários.
• Exija HTTPS na bucket policy.
• Use a condição s3:signatureAge para recusar assinaturas mais antigas do que um limite.
• Verifique o arquivo depois do upload, porque o Content-Type é informado pelo cliente.

## Pegadinhas frequentes
• URL pré-assinada não torna o objeto público e não é de uso único.
• A validade termina no menor prazo entre a URL e a credencial.
• Gerar a URL sem erro não prova que há permissão.
• CORS não substitui autorização.
• Limite de tamanho do upload: presigned POST.
• O CloudFront assina com par de chaves, e não com credenciais do IAM.
• URL assinada do CloudFront sem OAC deixa um caminho aberto se o bucket for acessível.

## Resumo para revisão
• S3: getSignedUrl; até 7 dias; permissões de quem assina.
• PUT: até 5 GB. POST: condições, como content-length-range.
• CloudFront: key group, política canned ou custom, URL ou cookie.
• Muitos arquivos: cookies assinados.
• Proteja a origem com OAC.
• SignatureDoesNotMatch: algo na requisição difere do que foi assinado.

## Questões

Q: Uma função Lambda gera uma URL pré-assinada do S3 com validade de 7 dias. No dia seguinte, os usuários recebem ExpiredToken. Qual é a causa?
- O S3 limita URLs pré-assinadas de download a 15 minutos em todos os casos.
+ As credenciais temporárias da role que assinou a URL expiraram.
- O objeto mudou de classe de armazenamento e perdeu a assinatura.
- O bucket precisa ser público para URLs com mais de um dia.
E: A URL vale até o fim do prazo ou da credencial, o que ocorrer primeiro. O máximo com Signature Version 4 é de 7 dias, e 15 minutos é apenas o padrão do SDK.

Q: Um site permite enviar fotos direto ao S3. O requisito é que o próprio S3 recuse arquivos acima de 5 MB. O que usar?
- URL pré-assinada de PUT, com o limite escrito no nome do objeto.
- Uma regra de CORS com o tamanho máximo permitido para a origem.
- Uma verificação em JavaScript no navegador, antes de iniciar o envio.
+ Presigned POST com a condição content-length-range.
E: A política do presigned POST é validada pelo S3. CORS não trata de tamanho, a verificação no navegador pode ser contornada, e o nome do objeto não impõe limite.

Q: Uma plataforma de cursos entrega vídeos divididos em centenas de segmentos pelo CloudFront. Só assinantes podem assistir, e as URLs dos segmentos não devem mudar. O que é mais adequado?
+ Cookies assinados do CloudFront, com um key group no comportamento de cache.
- Uma URL pré-assinada do S3 para cada segmento, gerada a cada pedido do player.
- Objetos públicos no S3, com nomes longos e difíceis de adivinhar.
- Uma chave de acesso do IAM no player, com permissão de leitura no bucket.
E: O cookie autoriza vários arquivos sem mudar os endereços. URLs por segmento exigiriam alterar a lista, nomes difíceis não são controle de acesso, e chaves no cliente podem ser copiadas.

Q: O código gera a URL pré-assinada sem erro, mas o download devolve AccessDenied. O objeto existe e a URL está no prazo. O que verificar primeiro?
- Se a função que gerou a URL tem concorrência provisionada suficiente.
- Se o usuário final tem um usuário do IAM na conta da empresa.
+ Se a role que assinou tem s3:GetObject no objeto e acesso à chave do KMS.
- Se o navegador guardou a resposta anterior no cache local.
E: A URL usa as permissões de quem assinou, e a geração não as verifica. O usuário final não precisa de identidade na AWS.

Q: Um cliente recebe SignatureDoesNotMatch ao enviar um arquivo com uma URL de PUT. A URL foi assinada com Content-Type image/png, e o cliente envia image/jpeg. Qual é a correção?
- Aumentar o prazo da URL para o máximo de 7 dias.
+ Enviar o mesmo Content-Type usado na assinatura ou assinar com o tipo correto.
- Tornar o bucket público durante o envio e fechá-lo depois.
- Acrescentar a permissão s3:GetObject à role que assinou a URL.
E: Os cabeçalhos assinados precisam ser iguais na requisição. O prazo e a permissão de leitura não mudam a assinatura.

Q: Uma empresa usa URLs assinadas do CloudFront, mas descobriu que os mesmos arquivos abrem pelo endereço do bucket. O que deve fazer?
- Reduzir o TTL do cache da distribuição para zero segundos.
- Trocar a política canned por uma custom com a mesma data.
- Renomear os objetos do bucket sempre que um usuário sair.
+ Bloquear o acesso público e liberar o bucket só para a distribuição, com OAC.
E: A assinatura do CloudFront só protege o caminho da distribuição. OAC com a bucket policy fecha o acesso direto. TTL e tipo de política não afetam o S3.

Q: Uma URL de acesso a um relatório deve funcionar somente a partir do IP do escritório e começar a valer amanhã às 8h. Qual opção atende?
+ URL assinada do CloudFront com política personalizada (custom).
- URL assinada do CloudFront com política simples (canned) e prazo de um dia.
- Regra de CORS do bucket com o endereço IP do escritório.
- URL pré-assinada do S3 com o horário inicial no nome do arquivo.
E: A política custom aceita data de início e IP. A canned traz apenas a expiração. CORS trata de origens no navegador, e o nome do arquivo não impõe regras.

Q: Uma API recebe a chave do objeto no corpo da requisição e devolve uma URL pré-assinada para ela. Os usuários estão autenticados. Qual é o risco?
- A URL passa a valer para todos os objetos do bucket ao mesmo tempo.
- O S3 recusa chaves de objeto que foram informadas por clientes.
+ Um usuário pode pedir a chave de um arquivo que pertence a outro.
- A assinatura fica inválida quando dois usuários pedem a mesma chave.
E: Autenticar não basta: é preciso autorizar o acesso ao objeto. Monte a chave com o usuário da sessão ou confira o dono antes de assinar.

Q: Um endereço pré-assinado foi enviado por engano para a pessoa errada, com prazo de 6 horas. Como interromper o acesso?
- Gerar outra URL para o mesmo objeto, o que cancela a primeira.
+ Retirar a permissão de quem assinou ou o acesso ao objeto.
- Pedir ao S3 a revogação dessa URL pelo identificador da assinatura.
- Esvaziar o cache do CloudFront, mesmo sem distribuição associada.
E: Não há revogação de uma URL isolada. A URL deixa de funcionar quando a permissão ou o objeto não está mais disponível. Gerar outra não afeta a anterior.

Q: Usuários de vários continentes baixam o mesmo instalador privado, e o custo e a latência estão altos. As URLs atuais são pré-assinadas do S3. Qual mudança ajuda mais?
- Aumentar o prazo das URLs do S3, para que o S3 guarde o arquivo em cache.
- Passar o arquivo por uma função Lambda em cada continente.
- Tornar o bucket público e ativar o versionamento dos objetos.
+ Distribuir pelo CloudFront, com URLs assinadas e OAC no bucket.
E: O CloudFront entrega o conteúdo a partir de locais próximos e mantém o controle de acesso. O prazo da URL não cria cache, e tornar o bucket público expõe o arquivo.

## Flashcards

F: Que permissões tem uma URL pré-assinada do S3?
V: As da identidade que a assinou, para uma operação e um objeto.

F: Qual é o prazo máximo de uma URL pré-assinada do S3 com SDK ou CLI?
V: 7 dias, com Signature Version 4. Ela termina antes se a credencial que assinou expirar.

F: Uma URL pré-assinada é de uso único?
V: Não. Quem a possui pode usá-la várias vezes até o fim do prazo.

F: PUT pré-assinado vs. presigned POST
V: PUT: envio simples, até 5 GB. POST: formulário com condições, como o limite de tamanho.

F: Como limitar o tamanho de um upload direto ao S3?
V: Com presigned POST e a condição content-length-range.

F: O que causa SignatureDoesNotMatch?
V: Uma diferença entre a requisição e o que foi assinado: método, cabeçalhos, Região ou URL.

F: Com o que o CloudFront valida uma URL assinada?
V: Com a chave pública de um key group. A aplicação assina com a chave privada.

F: Política canned vs. custom no CloudFront
V: Canned: só a data de expiração. Custom: também data de início, IP e curingas.

F: Quando usar cookies assinados?
V: Para liberar muitos arquivos sem mudar as URLs, como os segmentos de um vídeo.

F: Como impedir o acesso direto ao bucket atrás do CloudFront?
V: Bloqueie o acesso público e use Origin Access Control, com uma bucket policy restrita à distribuição.
