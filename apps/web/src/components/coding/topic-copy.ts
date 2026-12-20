import type { AIQuizQuestion, TopicAIContent } from '@/lib/api';
import { t } from '@/lib/i18n';

// Plain text, so it pastes cleanly into notes; code keeps a Markdown fence.
export function buildCopyableSection(section: TopicAIContent['sections'][number], language: string): string {
  const parts = [section.title, section.body];
  if (section.code_example) {
    parts.push(`\`\`\`${language.toLowerCase()}\n${section.code_example}\n\`\`\``);
  }
  return parts.join('\n\n');
}

export function buildCopyableQuestion(question: AIQuizQuestion): string {
  return [
    question.question,
    question.options.map((option) => `- ${option}`).join('\n'),
    `${t("Resposta correta")}: ${question.correct_option}`,
    question.explanation,
  ].join('\n\n');
}

/** The whole lesson: title, every section and the quiz with its answers. */
export function buildCopyableTopic(title: string, content: TopicAIContent, language: string): string {
  return [
    title,
    ...content.sections.map((section) => buildCopyableSection(section, language)),
    ...content.quiz.map((question, index) => `${t("Questão")} ${index + 1}: ${buildCopyableQuestion(question)}`),
  ].join('\n\n');
}
