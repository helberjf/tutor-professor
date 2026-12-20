import type { ProgrammingTopic } from '@/lib/api';
import { parseDeepeningMarkdown, type DeepeningInline } from './deepening-markdown';

function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]!);
}

function inline(parts: DeepeningInline[]): string {
  return parts.map((part) => {
    const text = escapeHtml(part.value);
    const tag = { strong: 'strong', emphasis: 'em', code: 'code', text: '' }[part.type];
    return tag ? `<${tag}>${text}</${tag}>` : text;
  }).join('');
}

function markdown(text: string): string {
  return parseDeepeningMarkdown(text).map((block) => {
    if (block.type === 'code') return code(block.code);
    if (block.type === 'list') {
      const tag = block.ordered ? 'ol' : 'ul';
      return `<${tag}>${block.items.map((item) => `<li>${inline(item)}</li>`).join('')}</${tag}>`;
    }
    const tag = block.type === 'heading' ? `h${Math.min(6, block.level + 2)}` : 'p';
    return `<${tag}>${inline(block.content)}</${tag}>`;
  }).join('');
}

function code(text: string): string {
  return `<pre><code>${escapeHtml(text)}</code></pre>`;
}

/** Self-contained document: no app chrome, remote assets, or executable lesson HTML. */
export function buildSubjectPrintHtml(subjectName: string, topics: ProgrammingTopic[]): string {
  const ordered = [...topics].sort((a, b) => a.order_index - b.order_index || a.id - b.id);
  const missing = ordered.filter((topic) => !topic.ai_content).length;
  const content = ordered.map((topic, index) => {
    const lesson = topic.ai_content;
    const sections = lesson ? (lesson.sections ?? []).map((section) => `<section><h3>${escapeHtml(section.title)}</h3>${markdown(section.body)}${section.code_example ? code(section.code_example) : ''}</section>`).join('') : '<p>Conteúdo ainda não gerado para este tópico.</p>';
    const quiz = lesson?.quiz?.length ? `<h3 class="group-heading">Quiz</h3>${lesson.quiz.map((question, questionIndex) => `<section class="study-card"><h4>${questionIndex + 1}. ${escapeHtml(question.question)}</h4><ol type="A">${question.options.map((option) => `<li>${escapeHtml(option)}</li>`).join('')}</ol><p><strong>Resposta correta:</strong> ${escapeHtml(question.correct_option)}</p>${markdown(question.explanation)}</section>`).join('')}` : '';
    const cards = lesson?.flashcards?.length ? `<h3 class="group-heading">Flashcards da aula</h3>${lesson.flashcards.map((card) => `<section class="study-card"><h4>${escapeHtml(card.front)}</h4>${markdown(card.back)}${card.code_example ? code(card.code_example) : ''}</section>`).join('')}` : '';
    return `<article id="topic-${topic.id}"${lesson ? '' : ' class="pending-topic"'}><h2><span class="chapter-number">${index + 1}.</span> ${escapeHtml(topic.title)}</h2>${sections}${quiz}${cards}${topic.notes ? `<section class="study-card notes"><h3>Minhas anotações</h3>${markdown(topic.notes)}</section>` : ''}</article>`;
  }).join('');
  return `<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>${escapeHtml(subjectName)} — Matéria completa</title><style>
    @page {
      size: A4; margin: 18mm;
      @bottom-left { content: "Tutor & Professor"; font: 8pt Arial, sans-serif; color: #52677d; }
      @bottom-right { content: counter(page) " / " counter(pages); font: 8pt Arial, sans-serif; color: #52677d; }
    }
    * { box-sizing: border-box; }
    body { margin: 0 auto; padding: 32px; max-width: 900px; color: #243244; background: #fff; font: 11pt/1.6 Arial, sans-serif; overflow-wrap: anywhere; }
    header { border-top: 4px solid #243f5b; padding-top: 20px; }
    .eyebrow { margin: 0 0 12px; color: #52677d; font-size: 9pt; font-weight: bold; letter-spacing: 2px; text-transform: uppercase; }
    h1, h2, h3, h4, h5, h6 { line-height: 1.3; break-after: avoid; color: #172c41; }
    h1 { margin: 0 0 14px; font: bold 30pt/1.15 Georgia, serif; letter-spacing: -0.5px; }
    h2 { font-size: 21pt; margin: 28px 0 20px; padding-bottom: 12px; border-bottom: 1px solid #bac6d1; }
    h3 { font-size: 14pt; margin: 24px 0 10px; } h4 { font-size: 11pt; margin: 0 0 8px; }
    p { margin: 10px 0; } li { margin: 4px 0; }
    .metadata { color: #52677d; font-size: 10pt; }
    .notice { margin-top: 18px; border-left: 3px solid #8798a9; padding: 8px 14px; font-size: 10pt; }
    .chapter-number { color: #52677d; }
    p, li { orphans: 3; widows: 3; }
    pre { white-space: pre-wrap; overflow-wrap: anywhere; padding: 14px 16px; border: 1px solid #c9d2dc; border-radius: 4px; background: #f5f7f9; font-size: 9pt; line-height: 1.5; }
    code { font-family: Consolas, monospace; }
    article { margin-top: 40px; }
    nav { margin: 24px 0 32px; padding: 16px 0; border-top: 1px solid #dbe1e7; border-bottom: 1px solid #dbe1e7; }
    nav h2 { border: 0; margin: 0 0 12px; padding: 0; font-size: 12pt; }
    nav ol { padding-left: 22px; margin: 0; }
    nav a { color: inherit; text-decoration: none; }
    .group-heading { font-size: 11pt; text-transform: uppercase; letter-spacing: 1px; color: #52677d; }
    .study-card { break-inside: avoid-page; border: 1px solid #dbe1e7; border-radius: 4px; padding: 14px 16px; margin: 12px 0; }
    .study-card > :first-child { margin-top: 0; } .study-card > :last-child { margin-bottom: 0; }
    .notes { border-left: 3px solid #8798a9; } .notes h3 { font-size: 11pt; }
    article.pending-topic { margin-top: 16px; padding: 12px 16px; border: 1px dashed #bac6d1; border-radius: 4px; }
    .pending-topic h2 { font-size: 13pt; border: 0; margin: 0 0 4px; padding: 0; }
    .pending-topic p { font-size: 10pt; margin: 0; }
    .toolbar { padding: 16px 20px; background: #f1f5f9; border-radius: 8px; margin-bottom: 28px; }
    .toolbar p { font-size: 10pt; margin-bottom: 0; }
    button { border: 0; border-radius: 6px; background: #243f5b; color: #fff; padding: 12px 20px; cursor: pointer; font: bold 10pt Arial, sans-serif; }
    button:focus-visible { outline: 3px solid #6699cc; outline-offset: 3px; }
    @media (max-width: 480px) { body { padding: 20px; } h1 { font-size: 24pt; } }
    @media print { body { max-width: none; padding: 0; color: #111; } .toolbar { display: none; } article { break-before: page; margin-top: 0; } article:first-of-type { break-before: auto; margin-top: 28px; } article.pending-topic { break-before: auto; margin-top: 16px; break-inside: avoid-page; } article > h2 { margin-top: 0; } }
  </style></head><body><div class="toolbar"><button id="print-button" type="button">Imprimir / Salvar em PDF</button><p>Na janela de impressão, escolha a impressora ou “Salvar como PDF”.</p></div><header><p class="eyebrow">Tutor &amp; Professor · Caderno de estudos</p><h1>${escapeHtml(subjectName)}</h1><p class="metadata">Matéria completa · ${ordered.length} tópicos · Aulas, exercícios e anotações</p>${missing ? `<p class="notice"><strong>Atenção:</strong> ${missing} tópico(s) ainda sem conteúdo gerado. Eles estão identificados neste documento.</p>` : ''}</header><nav aria-label="Sumário"><h2>Sumário</h2><ol>${ordered.map((topic) => `<li><a href="#topic-${topic.id}">${escapeHtml(topic.title)}</a></li>`).join('')}</ol></nav>${content}</body></html>`;
}

/** Keep the document in the current tab so printing never depends on popups. */
export function printSubject(subjectName: string, topics: ProgrammingTopic[]): void {
  const html = buildSubjectPrintHtml(subjectName, topics);
  // Repeated clicks must not leave multiple readers or stale print documents.
  document.querySelector<HTMLDialogElement>('[data-subject-print]')?.close();
  const dialog = document.createElement('dialog');
  dialog.dataset.subjectPrint = 'true';
  dialog.setAttribute('aria-label', 'Prévia de impressão da matéria');
  dialog.style.cssText = 'position:fixed;inset:0;margin:auto;padding:0;border:0;border-radius:12px;width:96vw;max-width:1000px;height:94dvh;max-height:94dvh;background:white;color:#172c41;overflow:hidden;';
  const bar = document.createElement('div');
  bar.style.cssText = 'display:flex;justify-content:space-between;align-items:center;gap:16px;padding:12px 16px;border-bottom:1px solid #dbe1e7;font:600 14px Arial,sans-serif;';
  const label = document.createElement('span');
  label.textContent = 'Prévia de impressão';
  const close = document.createElement('button');
  close.type = 'button';
  close.textContent = 'Voltar à matéria';
  close.style.cssText = 'padding:10px 14px;border:1px solid #bac6d1;border-radius:6px;background:white;color:#172c41;cursor:pointer;font:600 14px Arial,sans-serif;';
  close.addEventListener('click', () => dialog.close());
  bar.append(label, close);
  const frame = document.createElement('iframe');
  frame.title = 'Matéria completa para impressão';
  frame.style.cssText = 'display:block;border:0;width:100%;height:calc(100% - 65px);background:white;color-scheme:light;';
  frame.addEventListener('load', () => {
    const preview = frame.contentWindow;
    if (!preview || !frame.contentDocument) return;
    frame.contentDocument.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') {
        event.preventDefault();
        dialog.close();
      }
    });
    const print = () => {
      if (!dialog.open || !frame.isConnected) return;
      preview.focus();
      preview.print();
    };
    frame.contentDocument.getElementById('print-button')?.addEventListener('click', print);
    preview.requestAnimationFrame(() => preview.requestAnimationFrame(print));
  }, { once: true });
  frame.srcdoc = html;
  dialog.append(bar, frame);
  const previousFocus = document.activeElement;
  dialog.addEventListener('close', () => {
    dialog.remove();
    if (previousFocus instanceof HTMLElement && previousFocus.isConnected) previousFocus.focus();
  }, { once: true });
  document.body.append(dialog);
  dialog.showModal();
}
