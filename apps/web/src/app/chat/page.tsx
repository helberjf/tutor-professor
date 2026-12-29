'use client';

import { FormEvent, useEffect, useState } from 'react';
import Link from 'next/link';
import { ArrowLeft, Bot, Loader2, Send, Volume2, WifiOff } from 'lucide-react';

import { ApiError, api, type ChatMessage } from '@/lib/api';
import { playAudioWithFallback } from '@/lib/browser-speech';
import { useRequireAuth } from '@/hooks/use-require-auth';
import { useStudyLanguage } from '@/hooks/use-study-language';
import { t, tf } from '@/lib/i18n';
import { studyLanguageInSentence } from '@/lib/study-language';

type ChatBubble = ChatMessage & {
  audioUrl?: string | null;
};

const SUGGESTIONS = [
  'Oi!',
  "Como se diz azul em {language}?",
  "Podemos praticar cores?",
];

function greetingFor(language: string): ChatBubble {
  return {
    role: 'assistant',
    content: tf("Oi! Me peça uma frase em {language} e vamos praticar juntos.", { language }),
  };
}

export default function ChatPage() {
  const authState = useRequireAuth();
  // The tutor speaks the language chosen at signup, so the greeting and the
  // suggestions name it instead of always saying English.
  const language = studyLanguageInSentence(useStudyLanguage());
  const [messages, setMessages] = useState<ChatBubble[]>(() => [greetingFor(language)]);

  // The language arrives after the first render; swap the greeting while it is
  // still the only message, never once the conversation has started.
  useEffect(() => {
    setMessages((current) =>
      current.length === 1 && current[0].role === 'assistant' ? [greetingFor(language)] : current,
    );
  }, [language]);
  const [draft, setDraft] = useState('');
  const [sending, setSending] = useState(false);
  const [playingIndex, setPlayingIndex] = useState<number | null>(null);
  const [audioSpeed, setAudioSpeed] = useState<0.5 | 0.75 | 1.0>(1.0);
  const [error, setError] = useState<ApiError | null>(null);

  async function playAudio(index: number, url: string | null | undefined, text: string, speed = audioSpeed) {
    setPlayingIndex(index);
    try {
      await playAudioWithFallback(url ? api.getAudioUrl(url) : null, text, speed);
    } finally {
      setPlayingIndex(null);
    }
  }

  async function handleSend(text: string) {
    const trimmed = text.trim();
    if (!trimmed || sending) {
      return;
    }

    const nextUserMessage: ChatBubble = { role: 'user', content: trimmed };
    const history = messages.slice(-6).map(({ role, content }) => ({ role, content }));

    setMessages((current) => [...current, nextUserMessage]);
    setDraft('');
    setSending(true);
    setError(null);

    try {
      const response = await api.chat(trimmed, history);
      const assistantMessage: ChatBubble = {
        role: 'assistant',
        content: response.response,
        audioUrl: response.audio_url,
      };

      setMessages((current) => [...current, assistantMessage]);
    } catch (err) {
      const nextError = err instanceof ApiError ? err : new ApiError(t("Não foi possível enviar a mensagem do chat."));
      setError(nextError);
      setMessages((current) => current.filter((message, index) => !(index === current.length - 1 && message.role === 'user' && message.content === trimmed)));
    } finally {
      setSending(false);
    }
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await handleSend(draft);
  }

  if (authState.status === 'loading' || authState.status === 'unauthenticated') {
    return (
      <main className="flex min-h-screen items-center justify-center px-4">
        <div className="text-center text-slate-400">
          <Loader2 size={32} className="mx-auto mb-3 animate-spin" />
          <p className="font-semibold">{t("Verificando acesso...")}</p>
        </div>
      </main>
    );
  }
  if (authState.status === 'server_missing') {
    return (
      <main className="flex min-h-screen items-center justify-center px-4">
        <div className="text-center">
          <WifiOff size={32} className="mx-auto mb-3 text-slate-400" />
          <p className="font-bold text-slate-700">{t("Servidor não disponível")}</p>
          <p className="mt-1 text-sm text-slate-500">{t("O sistema está temporariamente indisponível.")}</p>
          <Link href="/offline" className="mt-4 inline-flex min-h-11 items-center font-bold text-primary-dark underline">{t("Ver status")}</Link>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen px-4 py-6 md:px-10 md:py-12">
      <div className="mx-auto max-w-5xl">
        <div className="mb-6 flex items-center justify-between gap-4">
          <Link href="/" className="inline-flex items-center gap-2 text-lg font-bold text-primary-dark hover:text-primary">
            <ArrowLeft size={22} /> {t("Voltar")}
          </Link>
          <p className="app-tag">{t("Chat com o tutor")}</p>
        </div>

        <div className="grid gap-6 lg:grid-cols-[0.8fr,1.2fr]">
          <section className="app-surface border-rose-200 p-5 md:p-8">
            <div className="inline-flex rounded-[1.5rem] bg-rose-50 p-4">
              <Bot className="text-brand-pink" size={34} />
            </div>
            <h1 className="mt-4 text-3xl font-black text-slate-800 md:mt-5 md:text-4xl">{t("Converse com o tutor")}</h1>
            <p className="mt-4 text-lg leading-8 text-slate-600 md:text-xl md:leading-9">
              {t("Mantenha o chat curto, seguro e divertido. Peça uma frase, um significado ou uma ideia de prática.")}
            </p>
            <div className="mt-8 space-y-3">
              {SUGGESTIONS.map((suggestion) => (
                <button
                  key={suggestion}
                  onClick={() => void handleSend(tf(suggestion, { language }))}
                    className="w-full rounded-[1.25rem] border-2 border-slate-200 bg-white px-4 py-3 text-left text-base font-bold text-slate-700 transition hover:border-primary hover:bg-primary-light md:text-lg"
                >
                  {tf(suggestion, { language })}
                </button>
              ))}
            </div>
            <div className="mt-6 flex flex-col gap-2">
              <span className="text-sm font-bold text-slate-700">{t("Velocidade do áudio")}</span>
              <div className="flex gap-3">
                {([0.5, 0.75, 1.0] as const).map((speed) => (
                  <button
                    key={speed}
                    type="button"
                    onClick={() => setAudioSpeed(speed)}
                    aria-pressed={audioSpeed === speed}
                    className={`min-h-11 min-w-14 rounded-full px-4 text-sm font-bold transition ${
                      audioSpeed === speed
                        ? 'bg-primary-dark text-white'
                        : 'border border-slate-300 text-slate-700 hover:border-primary hover:text-primary-dark'
                    }`}
                  >
                    {speed}x
                  </button>
                ))}
              </div>
            </div>
            {error?.isUnconfigured ? (
              <div className="mt-8 rounded-[1.5rem] border-2 border-primary bg-primary-light/40 p-5">
                <div className="flex items-center gap-3 text-primary-dark">
                  <WifiOff size={26} />
                  <p className="text-xl font-black">{t("Conecte o tutor primeiro.")}</p>
                </div>
                <p className="mt-3 text-lg leading-8 text-slate-600">
                  {t("O chat está temporariamente indisponível. Tente novamente em instantes.")}
                </p>
                <Link href="/offline" className="mt-3 inline-flex min-h-11 items-center font-bold text-primary-dark underline">
                  {t("Abrir configuração de conexão")}
                </Link>
              </div>
            ) : error?.isOffline ? (
              <div className="mt-8 rounded-[1.5rem] border-2 border-brand-orange bg-orange-50 p-5">
                <div className="flex items-center gap-3 text-brand-orange">
                  <WifiOff size={26} />
                  <p className="text-xl font-black">{t("O backend está offline agora.")}</p>
                </div>
                <p className="mt-3 text-lg leading-8 text-slate-600">
                  {t("Não foi possível acessar o chat agora. Tente novamente em instantes.")}
                </p>
                <Link href="/offline" className="mt-3 inline-flex min-h-11 items-center font-bold text-primary-dark underline">
                  {t("Abrir configuração de conexão")}
                </Link>
              </div>
            ) : null}
          </section>

          <section className="app-surface border-primary/40 p-4 md:p-6">
            <div className="flex h-[65vh] flex-col">
              <div className="flex-1 space-y-4 overflow-y-auto px-2 py-2">
                {messages.map((message, index) => (
                  <div
                    key={`${message.role}-${index}-${message.content}`}
                    className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
                  >
                    <div
                      className={`max-w-[85%] rounded-[1.75rem] px-5 py-4 shadow-sm ${
                        message.role === 'user'
                          ? 'bg-primary-dark text-white'
                          : 'bg-slate-100 text-slate-800'
                      }`}
                    >
                      <div className="flex items-start gap-2">
                        <p className="flex-1 text-base leading-7 md:text-lg md:leading-8">{message.content}</p>
                        {message.role === 'assistant' && (
                          <button
                            onClick={() => void playAudio(index, message.audioUrl, message.content)}
                            disabled={playingIndex !== null}
                            aria-label={t("Ouvir")}
                            title={t("Ouvir")}
                            className="-my-1 flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-white/80 text-primary-dark shadow-sm transition hover:bg-white disabled:opacity-50"
                          >
                            {playingIndex === index ? <Loader2 size={18} className="animate-spin" /> : <Volume2 size={18} />}
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              <form onSubmit={onSubmit} className="mt-4 flex flex-col gap-3 border-t border-slate-100 px-2 pt-4 sm:flex-row">
                <input
                  aria-label={t("Peça uma frase ou diga oi")}
                  type="text"
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                  className="min-h-[3.5rem] min-w-0 flex-1 rounded-full border-2 border-slate-200 bg-white px-5 text-lg text-slate-700 outline-none transition focus:border-primary"
                  placeholder={t("Peça uma frase ou diga oi...")}
                  maxLength={300}
                />
                <button type="submit" disabled={sending || !draft.trim()}
                  title={draft.trim() ? undefined : t("Escreva a mensagem para enviar.")}
                  className="app-button bg-primary-dark hover:bg-primary-dark">
                  {sending ? t('Enviando') : t('Enviar')}
                  <Send className="ml-2" size={18} />
                </button>
              </form>
            </div>
          </section>
        </div>
      </div>
    </main>
  );
}
