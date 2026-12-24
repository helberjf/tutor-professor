import { normalizeCodeLanguage, tokenizeCode, type CodeTokenKind } from './syntax-highlighter';

interface SyntaxCodeBlockProps {
  code: string;
  language?: string | null;
  /** Margins and the like. A size, padding or radius goes in its own prop below. */
  className?: string;
  textSize?: string;
  padding?: string;
  rounded?: string;
}

const TOKEN_CLASS: Record<CodeTokenKind, string> = {
  plain: 'text-slate-100',
  keyword: 'text-[#ff7b72]',
  type: 'text-[#ffa657]',
  function: 'text-[#d2a8ff]',
  number: 'text-[#79c0ff]',
  string: 'text-[#a5d6ff]',
  comment: 'text-[#8b949e] italic',
  operator: 'text-[#ff7b72]',
  punctuation: 'text-[#c9d1d9]',
};

export function SyntaxCodeBlock({
  code,
  language,
  className = '',
  textSize = 'text-xs',
  padding = 'p-4',
  rounded = 'rounded-2xl',
}: SyntaxCodeBlockProps) {
  const normalizedLanguage = normalizeCodeLanguage(language);
  const tokens = tokenizeCode(code, normalizedLanguage);

  return (
    <pre
      // One class per property: two conflicting Tailwind classes in one string
      // resolve by stylesheet order rather than by intent.
      className={`max-w-full overflow-x-hidden whitespace-pre-wrap break-words ${rounded} border border-slate-800 bg-[#0d1117] ${padding} font-mono ${textSize} leading-relaxed text-slate-100 shadow-inner [overflow-wrap:anywhere] ${className}`}
      data-language={normalizedLanguage}
    >
      <code>
        {tokens.map((token) => (
          <span key={`${token.offset}-${token.kind}`} className={TOKEN_CLASS[token.kind]}>
            {token.value}
          </span>
        ))}
      </code>
    </pre>
  );
}
