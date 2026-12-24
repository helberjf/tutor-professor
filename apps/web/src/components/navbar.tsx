'use client';

import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useEffect, useRef, useState, type MouseEvent } from 'react';
import { Activity, BarChart3, BookMarked, BookOpen, Bot, Brain, CalendarDays, ChevronDown, ClipboardList, CreditCard, GraduationCap, History, Home, Languages, Library, LogIn, LogOut, Menu, NotebookPen, Play, Settings, Target, Timer, Trophy, UserPlus, X, Zap } from 'lucide-react';
import { ThemeToggle } from '@/components/theme-toggle';
import { LanguageToggle } from '@/components/language-toggle';
import { api } from '@/lib/api';
import { t } from '@/lib/i18n';

// Three questions a student has: what do I study now, how am I doing, what else
// is there. Everything that is not one of the first five waits in a group.
const primaryLinks = [
  { href: '/', label: 'Início', icon: Home },
  { href: '/lesson', label: 'Idiomas', icon: Languages },
  { href: '/study?tab=diverse', label: 'Matérias', icon: Library },
  { href: '/quiz', label: 'Questões', icon: ClipboardList },
  { href: '/review', label: 'Revisão', icon: Brain },
  { href: '/exams', label: 'Simulados', icon: Trophy },
];

const moreGroups = [
  { label: 'Acompanhar e planejar', links: [
    { href: '/dashboard', label: 'Dashboard', icon: BarChart3 },
    { href: '/objectives', label: 'Objetivos', icon: Target },
    { href: '/study', label: 'Planejamento', icon: CalendarDays },
    { href: '/study-log', label: 'Controle de estudos', icon: NotebookPen },
    { href: '/activity-log', label: 'Histórico de atividades', icon: Activity },
    { href: '/study#pomodoro', label: 'Pomodoro', icon: Timer },
  ] },
  { label: 'Mais formas de estudar', links: [
    { href: '/chat', label: 'Tutor IA', icon: Bot },
    { href: '/session', label: 'Sessão de estudo', icon: Play },
    { href: '/quick-review', label: 'Revisão rápida', icon: Zap },
    { href: '/grammar', label: 'Gramática', icon: BookOpen },
    { href: '/books', label: 'Livros', icon: BookMarked },
    { href: '/lesson/history', label: 'Histórico de lições', icon: History },
  ] },
];

const accountLink = { href: '/account', label: 'Minha conta', icon: Settings };

// Without an account every study page only answers with the login, so the menu
// offers what a visitor can open.
const visitorLinks = [
  { href: '/', label: 'Início', icon: Home },
  { href: '/planos', label: 'Planos', icon: CreditCard },
];

const authLinks = [
  { href: '/login', label: 'Entrar', icon: LogIn },
  { href: '/register', label: 'Cadastrar', icon: UserPlus },
];

type AuthStatus = 'checking' | 'authenticated' | 'unauthenticated';

export function Navbar() {
  const router = useRouter();
  const pathname = usePathname();
  const [authStatus, setAuthStatus] = useState<AuthStatus>('checking');
  const [firstName, setFirstName] = useState('');
  const menuButton = useRef<HTMLButtonElement>(null);
  const dialogRef = useRef<HTMLDialogElement>(null);

  const isVisitor = authStatus === 'unauthenticated';
  const links = isVisitor ? visitorLinks : [...primaryLinks, accountLink];
  // A page inside a group opens it, so the reader always sees where they are.
  const insideGroup = moreGroups.some(group => group.links.some(link => link.href === pathname));

  function closeMenu() {
    dialogRef.current?.close();
  }

  function followLink(event: MouseEvent<HTMLAnchorElement>, href: string) {
    closeMenu();
    if (pathname !== '/study') return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const destination = new URL(href, window.location.href);
    if (destination.pathname !== '/study' || destination.search === window.location.search) return;
    // The study screen applies its initial tab and bookmark on mount.
    event.preventDefault();
    window.location.assign(destination.href);
  }

  useEffect(() => {
    dialogRef.current?.close();
    let cancelled = false;
    api.getUserMe()
      .then(profile => {
        if (cancelled) return;
        setAuthStatus('authenticated');
        setFirstName(profile.first_name.trim());
      })
      .catch(() => {
        if (cancelled) return;
        setAuthStatus('unauthenticated');
        setFirstName('');
      });
    return () => { cancelled = true; };
  }, [pathname]);

  async function handleLogout() {
    closeMenu();
    setAuthStatus('unauthenticated');
    setFirstName('');
    try { await api.userLogout(); }
    finally {
      router.replace('/login');
      router.refresh();
    }
  }

  return (
    <>
      <header className="app-navbar fixed inset-x-0 top-0 z-40 border-b border-white/70 bg-white/80 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 md:px-6">
          <Link href="/" className="flex min-w-0 items-center gap-3">
            <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-sky-400 via-indigo-500 to-emerald-400">
              <GraduationCap aria-hidden size={22} className="text-white" />
            </span>
            <span className="truncate text-sm font-black text-slate-800 md:text-lg">Tutor and Professor</span>
          </Link>
          <div className="flex items-center gap-2">
            <LanguageToggle compact className="hidden sm:inline-grid" />
            <ThemeToggle compact className="hidden sm:inline-grid" />
            <button
              ref={menuButton}
              type="button"
              aria-label={t('Abrir menu')}
              aria-haspopup="dialog"
              aria-controls="app-menu-panel"
              onClick={() => dialogRef.current?.showModal()}
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-[var(--line-soft)] bg-[var(--surface-strong)] text-primary-dark"
            >
              <Menu aria-hidden size={22} />
            </button>
          </div>
        </div>
      </header>

      <dialog
        ref={dialogRef}
        id="app-menu-panel"
        aria-labelledby="app-menu-title"
        onClose={() => menuButton.current?.focus()}
        onClick={event => { if (event.target === event.currentTarget) closeMenu(); }}
        className="fixed inset-0 m-0 h-dvh max-h-none w-full max-w-none overflow-hidden bg-transparent p-0 backdrop:bg-slate-950/40"
      >
        <div className="dialog-sheet ml-auto flex h-full w-[min(24rem,92vw)] flex-col border-l border-[var(--line-soft)] shadow-2xl">
          <div className="flex shrink-0 items-center justify-between gap-3 border-b border-[var(--line-soft)] px-4 py-3">
            <div className="min-w-0">
              <h2 id="app-menu-title" className="text-lg font-black text-slate-800">{t('Menu')}</h2>
              {firstName && <p className="truncate text-xs font-semibold text-slate-600">{firstName}</p>}
            </div>
            <button type="button" autoFocus onClick={closeMenu} aria-label={t('Fechar menu')} className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl text-primary-dark hover:bg-primary-light">
              <X aria-hidden size={22} />
            </button>
          </div>
          <nav aria-label={t('Navegação principal')} className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 py-3 pb-[calc(1rem+env(safe-area-inset-bottom))]">
            <ul className="space-y-0.5">
              {links.map(({ href, label, icon: Icon }) => {
                const selected = pathname === href.split('?')[0];
                return (
                  <li key={href}>
                    <Link href={href} onClick={event => followLink(event, href)} aria-current={selected ? 'page' : undefined} className={'flex min-h-11 items-center gap-3 rounded-xl px-3 text-sm font-bold ' + (selected ? 'bg-primary-light text-primary-dark' : 'text-slate-800 hover:bg-primary-light')}>
                      <Icon aria-hidden size={18} className="shrink-0" /> {t(label)}
                    </Link>
                  </li>
                );
              })}
            </ul>
            {isVisitor ? null : (
            <details key={pathname} open={insideGroup} className="group mt-3 border-t border-[var(--line-soft)]">
              <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between rounded-xl px-3 text-sm font-black text-slate-800 [&::-webkit-details-marker]:hidden">
                {t('Mais opções')} <ChevronDown aria-hidden size={17} className="transition group-open:rotate-180" />
              </summary>
              {moreGroups.map(group => (
                <section key={group.label} className="mb-4">
                  <h3 className="mb-2 px-1 text-xs font-bold text-slate-600">{t(group.label)}</h3>
                  <ul className="grid grid-cols-2 gap-2">
                    {group.links.map(({ href, label, icon: Icon }) => (
                      <li key={href} className="min-w-0">
                        <Link href={href} onClick={event => followLink(event, href)} className="flex h-full min-h-12 items-center gap-2 rounded-xl border border-[var(--line-soft)] px-2.5 py-2 text-xs font-bold text-slate-800 hover:bg-primary-light">
                          <Icon aria-hidden size={15} className="shrink-0 text-primary-dark" />
                          <span className="min-w-0 break-words">{t(label)}</span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                </section>
              ))}
            </details>
            )}
            {authStatus === 'authenticated' && (
              <button type="button" onClick={() => void handleLogout()} className="mt-2 flex min-h-11 items-center gap-3 rounded-xl px-3 text-sm font-bold text-slate-800 hover:bg-primary-light">
                <LogOut aria-hidden size={18} /> {t('Sair')}
              </button>
            )}
            {authStatus === 'unauthenticated' && authLinks.map(({ href, label, icon: Icon }) => (
              <Link key={href} href={href} onClick={closeMenu} className="flex min-h-11 items-center gap-3 rounded-xl px-3 text-sm font-bold text-slate-800 hover:bg-primary-light">
                <Icon aria-hidden size={18} /> {t(label)}
              </Link>
            ))}
            <div className="mt-3 grid gap-3 border-t border-[var(--line-soft)] pt-4">
              <LanguageToggle className="w-full" />
              <ThemeToggle className="w-full" />
            </div>
          </nav>
        </div>
      </dialog>
    </>
  );
}
