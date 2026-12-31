'use client';

import { useState } from 'react';
import { BookOpen, ClipboardList, GraduationCap, Layers } from 'lucide-react';

import { CodingCurriculum } from '@/components/coding/CodingCurriculum';
import { CurriculumTrackProvider } from '@/components/coding/curriculum-context';
import { ExamList } from '@/components/exam/ExamList';
import type { CurriculumTrack, ProgrammingSubject, StudyDiscipline } from '@/lib/api';
import type { PomodoroMode } from '@/lib/pomodoro';

import type { CodingMode } from '../_lib/study-helpers';
import { PomodoroWidget } from './shared';
import { t } from '@/lib/i18n';
import { useStudyContentScroll } from '@/hooks/use-study-content-scroll';

// ═══════════════════════════════════════════════════════════════════════════════
// CURRICULUM TAB — programming and "Outras matérias"
// ═══════════════════════════════════════════════════════════════════════════════
// Both lists are studied the same way: reading, flashcards, questions and a
// timed simulado. `track` only says which list the screens read and write; the
// LeetCode trainer inside the curriculum shows up for programming alone.
export function CodingTab({
  track = 'programming', discipline = null, codingMode, setCodingMode,
  initialSubjectId, initialTopicId, openAtTop = false, onOpenSubjectChange, onSubjectDeleted,
  pomodoroMode, pomodoroSeconds, pomodoroRunning, todayPomodoroCount,
  notificationPermission, pomodoroMessage,
  onTogglePomodoro, onSwitchPomodoro, onRequestNotifications,
}: {
  track?: CurriculumTrack;
  /** The discipline on screen when the track is general (Francês, Direito...). */
  discipline?: StudyDiscipline | null;
  codingMode: CodingMode;
  setCodingMode: (mode: CodingMode) => void;
  initialSubjectId: number | null;
  initialTopicId: number | null;
  /** The page was just opened: its list loads without moving the screen. */
  openAtTop?: boolean;
  onOpenSubjectChange?: (subject: ProgrammingSubject | null) => void;
  onSubjectDeleted?: () => void;
  pomodoroMode: PomodoroMode; pomodoroSeconds: number; pomodoroRunning: boolean; todayPomodoroCount: number;
  notificationPermission: NotificationPermission | 'unsupported'; pomodoroMessage: string;
  onTogglePomodoro: () => void;
  onSwitchPomodoro: (m: PomodoroMode) => void;
  onRequestNotifications: () => void;
}) {
  const examRef = useStudyContentScroll<HTMLDivElement>('exam', codingMode === 'exam');
  // Choosing a mode is asking for its list, even when the simulado took its place meanwhile.
  const [modeChosen, setModeChosen] = useState(false);
  function chooseMode(mode: CodingMode) {
    setModeChosen(true);
    setCodingMode(mode);
  }
  return (
    <CurriculumTrackProvider
      track={track}
      disciplineId={discipline?.id ?? null}
      disciplineName={discipline?.name ?? ''}
    >
      <div className="grid min-w-0 gap-5 lg:grid-cols-[minmax(0,1fr)_18rem] xl:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="order-2 min-w-0 lg:order-1">
          {/* A 2x2 square on phones, with the icon above the name so four modes take less height than a list. */}
          <section data-testid="study-modes" className="mb-5 grid grid-cols-2 gap-3 lg:grid-cols-4">
            <button
              type="button"
              onClick={() => chooseMode('reading')}
              className={`flex min-h-24 min-w-0 flex-col items-center justify-center gap-2 rounded-2xl border-2 px-2 py-3 text-center shadow-sm transition hover:shadow-md sm:min-h-16 sm:flex-row sm:justify-start sm:gap-3 sm:px-3 sm:text-left lg:gap-2 xl:gap-3 ${
                codingMode === 'reading'
                  ? 'border-primary bg-primary-dark text-white shadow-sm'
                  : 'border-slate-100 bg-white/85 text-slate-600 hover:border-primary/40 hover:bg-white'
              }`}
            >
              <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl lg:h-8 lg:w-8 xl:h-10 xl:w-10 ${codingMode === 'reading' ? 'bg-white/20 text-white' : 'bg-sky-50 text-primary'}`}>
                <BookOpen size={22} />
              </span>
              <span className="min-w-0">
                <span className="block text-sm font-black leading-5 sm:text-base sm:leading-5">{t("Modo leitura")}</span>
                <span className={`mt-0.5 hidden text-xs font-semibold leading-4 sm:block ${codingMode === 'reading' ? 'text-white/80' : 'text-slate-500'}`}>{t("Abrir aulas e tópicos")}</span>
              </span>
            </button>
            <button
              type="button"
              onClick={() => chooseMode('flashcards')}
              className={`flex min-h-24 min-w-0 flex-col items-center justify-center gap-2 rounded-2xl border-2 px-2 py-3 text-center shadow-sm transition hover:shadow-md sm:min-h-16 sm:flex-row sm:justify-start sm:gap-3 sm:px-3 sm:text-left lg:gap-2 xl:gap-3 ${
                codingMode === 'flashcards'
                  ? 'border-violet-500 bg-violet-600 text-white shadow-sm'
                  : 'border-slate-100 bg-white/85 text-slate-600 hover:border-violet-300 hover:bg-white'
              }`}
            >
              <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl lg:h-8 lg:w-8 xl:h-10 xl:w-10 ${codingMode === 'flashcards' ? 'bg-white/20 text-white' : 'bg-violet-50 text-violet-600'}`}>
                <Layers size={22} />
              </span>
              <span className="min-w-0">
                <span className="block text-sm font-black leading-5 sm:text-base sm:leading-5">{t("Modo flashcards")}</span>
                <span className={`mt-0.5 hidden text-xs font-semibold leading-4 sm:block ${codingMode === 'flashcards' ? 'text-white/80' : 'text-slate-500'}`}>{t("Treinar perguntas por matéria")}</span>
              </span>
            </button>
            <button
              type="button"
              onClick={() => chooseMode('questions')}
              className={`flex min-h-24 min-w-0 flex-col items-center justify-center gap-2 rounded-2xl border-2 px-2 py-3 text-center shadow-sm transition hover:shadow-md sm:min-h-16 sm:flex-row sm:justify-start sm:gap-3 sm:px-3 sm:text-left lg:gap-2 xl:gap-3 ${
                codingMode === 'questions'
                  ? 'border-amber-500 bg-amber-700 text-white shadow-sm'
                  : 'border-slate-100 bg-white/85 text-slate-600 hover:border-amber-300 hover:bg-white'
              }`}
            >
              <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl lg:h-8 lg:w-8 xl:h-10 xl:w-10 ${codingMode === 'questions' ? 'bg-white/20 text-white' : 'bg-amber-50 text-amber-600'}`}>
                <ClipboardList size={22} />
              </span>
              <span className="min-w-0">
                <span className="block text-sm font-black leading-5 sm:text-base sm:leading-5">{t("Modo questões")}</span>
                <span className={`mt-0.5 hidden text-xs font-semibold leading-4 sm:block ${codingMode === 'questions' ? 'text-white/80' : 'text-slate-500'}`}>{t("Treinar simulados por tópico")}</span>
              </span>
            </button>
            <button
              type="button"
              onClick={() => chooseMode('exam')}
              className={`flex min-h-24 min-w-0 flex-col items-center justify-center gap-2 rounded-2xl border-2 px-2 py-3 text-center shadow-sm transition hover:shadow-md sm:min-h-16 sm:flex-row sm:justify-start sm:gap-3 sm:px-3 sm:text-left lg:gap-2 xl:gap-3 ${
                codingMode === 'exam'
                  ? 'border-indigo-500 bg-indigo-600 text-white shadow-sm'
                  : 'border-slate-100 bg-white/85 text-slate-600 hover:border-indigo-300 hover:bg-white'
              }`}
            >
              <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl lg:h-8 lg:w-8 xl:h-10 xl:w-10 ${codingMode === 'exam' ? 'bg-white/20 text-white' : 'bg-indigo-50 text-indigo-600'}`}>
                <GraduationCap size={22} />
              </span>
              <span className="min-w-0">
                <span className="block text-sm font-black leading-5 sm:text-base sm:leading-5">{t("Modo simulado")}</span>
                <span className={`mt-0.5 hidden text-xs font-semibold leading-4 sm:block ${codingMode === 'exam' ? 'text-white/80' : 'text-slate-500'}`}>{t("Prova cronometrada com nota no fim")}</span>
              </span>
            </button>
          </section>
          {codingMode === 'exam' ? (
            <div ref={examRef} className="scroll-mt-24">
              <ExamList />
            </div>
          ) : (
            <CodingCurriculum
              focusMode={codingMode}
              initialSubjectId={initialSubjectId}
              initialTopicId={initialTopicId}
              openAtTop={openAtTop && !modeChosen}
              onOpenSubjectChange={onOpenSubjectChange}
              onSubjectDeleted={onSubjectDeleted}
            />
          )}
        </div>
        <aside className="order-1 min-w-0 space-y-6 lg:order-2 lg:sticky lg:top-24 lg:w-72 lg:self-start xl:w-80">
          <PomodoroWidget
            mode={pomodoroMode} seconds={pomodoroSeconds} running={pomodoroRunning}
            todayCount={todayPomodoroCount} notificationPermission={notificationPermission}
            message={pomodoroMessage} onToggle={onTogglePomodoro} onSwitch={onSwitchPomodoro}
            onRequestNotifications={onRequestNotifications}
          />
        </aside>
      </div>
    </CurriculumTrackProvider>
  );

}
