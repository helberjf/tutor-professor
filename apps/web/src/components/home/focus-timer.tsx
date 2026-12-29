'use client';

import { useState } from 'react';
import { ChevronRight, Pause, Play } from 'lucide-react';

import { useFocusTimer } from '@/hooks/use-focus-timer';
import { t } from '@/lib/i18n';
import { BREAK_SECONDS, FOCUS_SECONDS, formatTimer, getSessionFocusSeconds } from '@/lib/pomodoro';

/** The focus timer in one thin line: what it is, the clock, start or pause, and the other mode. */
export function HomeFocusTimer() {
  const { state, change, storageError } = useFocusTimer();
  const [saved, setSaved] = useState(false);
  const onBreak = state?.mode === 'break';
  const paused = Boolean(state?.sessionId && !state.running);
  const action = state?.running ? t('Pausar') : paused ? t('Retomar') : t('Iniciar');
  const Icon = state?.running ? Pause : Play;
  const other = onBreak ? t('Mudar para foco') : t('Mudar para pausa');

  return (
    <section data-home-focus-timer aria-label={t('Foco')} className="home-focus">
      <span className="home-focus-mode">{onBreak ? t('Pausa') : t('Foco')}</span>
      <strong className="tabular-nums">{formatTimer(state ? state.seconds : onBreak ? BREAK_SECONDS : FOCUS_SECONDS)}</strong>
      <button
        type="button"
        disabled={!state}
        aria-label={`${action} ${onBreak ? t('Pausa') : 'Pomodoro'}`}
        onClick={() => { if (change('toggle')) setSaved(false); }}
        className="home-focus-button"
      >
        <Icon size={16} aria-hidden /> <span className="max-[359px]:hidden">{action}</span>
      </button>
      <button
        type="button"
        disabled={!state}
        aria-label={other}
        title={other}
        onClick={() => {
          // Leaving a focus halfway keeps the minutes already done.
          const focused = state ? getSessionFocusSeconds(state) > 0 : false;
          if (change('switch')) setSaved(focused);
        }}
        className="home-focus-button"
      >
        <ChevronRight size={20} aria-hidden />
      </button>
      {/* The bulb of FocusTracker docks here; floating, it would cover the first buttons on a phone. */}
      <div id="focus-bulb-slot" data-opens="down" className="empty:hidden" />
      <span role="status" className="sr-only">{saved ? t('Tempo de foco registrado.') : ''}</span>
      {storageError && <p role="alert" className="home-small basis-full pb-2">{t('Não foi possível salvar o Pomodoro neste navegador.')}</p>}
    </section>
  );
}
