'use client';

import Link from 'next/link';
import { usePathname, useRouter, useSearchParams } from 'next/navigation';
import { Suspense, useEffect, useRef, useState, type MouseEvent } from 'react';
import { Activity, BarChart3, BookA, BookMarked, BookOpen, Bot, Brain, CalendarDays, HelpCircle, ClipboardList, CreditCard, History, Home, Languages, Library, LogIn, LogOut, Menu, NotebookPen, Play, Settings, Target, Timer, Trophy, UserPlus, X, Zap } from 'lucide-react';
import { BrandLogo } from '@/components/brand-logo';
import { ThemeToggle } from '@/components/theme-toggle';
import { LanguageToggle } from '@/components/language-toggle';
import { getStoredActiveChildId } from '@/lib/active-child';
import { api } from '@/lib/api';
import { t, tf } from '@/lib/i18n';
import { languageScreenName, type LanguageScreen } from '@/lib/study-language';

// A screen of the studied language has no label here: its name carries the language.
type MenuLink = { hint?: string; icon: typeof Home } & ({ href: string; label: string } | { href: LanguageScreen; label?: undefined });

// The five places studying happens. On a wide screen they are always in view.
const primaryLinks: MenuLink[] = [
  { href: '/', label: 'Início', icon: Home },
  { href: '/study?tab=diverse', label: 'Matérias', icon: Library },
  { href: '/quiz', icon: ClipboardList },
  { href: '/review', icon: Brain },
  { href: '/exams', label: 'Simulados', icon: Trophy },
];

const studyLinks: MenuLink[] = [
  ...primaryLinks,
  { href: '/lesson', label: 'Idiomas', icon: Languages },
  { href: '/words', label: 'Minhas palavras', icon: BookA },
  { href: '/session', label: 'Treino do dia', hint: 'revisões e questões, uma por vez', icon: Play },
  { href: '/quick-review', icon: Zap },
  { href: '/chat', icon: Bot },
  { href: '/grammar', icon: BookOpen },
  { href: '/books', icon: BookMarked },
  { href: '/study', label: 'Planejamento', icon: CalendarDays },
  { href: '/study#pomodoro', label: 'Pomodoro', icon: Timer },
  { href: '/study-log', label: 'Controle de estudos', icon: NotebookPen },
  { href: '/objectives', label: 'Objetivos', icon: Target },
  { href: '/dashboard', label: 'Meu progresso', icon: BarChart3 },
  { href: '/activity-log', label: 'Histórico de atividades', icon: Activity },
  { href: '/lesson/history', icon: History },
];

const helpLink = { href: '/ajuda', label: 'Ajuda', icon: HelpCircle };
const plansLink = { href: '/planos', label: 'Planos', icon: CreditCard };

const accountLinks: MenuLink[] = [
  { href: '/account', label: 'Minha conta', icon: Settings },
  plansLink,
  helpLink,
];

const studentGroups = [
  { label: 'Estudar', links: studyLinks },
  { label: 'Conta', links: accountLinks },
];

// Without an account every study page only answers with the login, so the menu
// offers what a visitor can open.
const visitorGroups: Array<{ label: string; links: MenuLink[] }> = [
  { label: 'Conhecer', links: [{ href: '/', label: 'Início', icon: Home }, plansLink, helpLink] },
];

const authLinks = [
  { href: '/login', label: 'Entrar', icon: LogIn },
  { href: '/register', label: 'Cadastrar', icon: UserPlus },
];

/**
 * Tells the header which tab of /study is open. Apart from the header because
 * reading the address suspends while the page is prerendered.
 */
function StudyTabReader({ onChange }: { onChange: (tab: string | null) => void }) {
  const tab = useSearchParams().get('tab');
  useEffect(() => { onChange(tab); }, [tab, onChange]);
  return null;
}

type AuthStatus = 'checking' | 'authenticated' | 'unauthenticated';

export function Navbar() {
  const router = useRouter();
  const pathname = usePathname();
  const [authStatus, setAuthStatus] = useState<AuthStatus>('checking');
  const [firstName, setFirstName] = useState('');
  const [studyLanguage, setStudyLanguage] = useState<string | null>(null);
  // undefined until the browser has read the address.
  const [studyTab, setStudyTab] = useState<string | null | undefined>(undefined);
  const menuButton = useRef<HTMLButtonElement>(null);
  const dialogRef = useRef<HTMLDialogElement>(null);

  const isVisitor = authStatus === 'unauthenticated';
  const isStudent = authStatus === 'authenticated';
  const groups = isVisitor ? visitorGroups : studentGroups;

  // "/study" is both Matérias and Planejamento; the tab in the address tells
  // them apart.
  function isCurrent(href: string) {
    const [path, query] = href.split(/[?#]/);
    if (path !== pathname || href.includes('#')) return false;
    if (path !== '/study') return true;
    if (studyTab === undefined) return false;
    return query ? studyTab === 'diverse' || studyTab === 'coding' : !studyTab;
  }

  function nameOf(link: MenuLink) {
    return link.label === undefined ? languageScreenName(link.href, studyLanguage) : t(link.label);
  }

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
        setFirstName((current) => current || profile.first_name.trim());
      })
      .catch(() => {
        if (cancelled) return;
        setAuthStatus('unauthenticated');
        setFirstName('');
      });
    return () => { cancelled = true; };
  }, [pathname]);

  // Who is studying on this device, chosen in the account area.
  useEffect(() => {
    if (!isStudent) return;
    let cancelled = false;
    api.listParentChildren()
      .then(children => {
        const active = children.find(child => child.id === getStoredActiveChildId()) ?? children[0];
        if (cancelled || !active) return;
        if (active.name) setFirstName(active.name.trim());
        setStudyLanguage(active.target_language);
      })
      // The account holder's name stays when the list does not come.
      .catch(() => undefined);
    return () => { cancelled = true; };
  }, [isStudent, pathname]);

  async function handleLogout() {
    closeMenu();
    setAuthStatus('unauthenticated');
    setFirstName('');
    try {
      await api.userLogout();
    } catch {
      // The session is already dropped on this device; a server that refuses or
      // does not answer (the demo, a lost connection) must not hold anybody here.
    }
    router.replace('/login');
    router.refresh();
  }

  return (
    <>
      <Suspense fallback={null}><StudyTabReader onChange={setStudyTab} /></Suspense>
      <header className="app-navbar fixed inset-x-0 top-0 z-40 border-b backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-3 px-4 md:px-8">
          <Link href="/" aria-label="Tutor Professor" className="app-brand">
            <BrandLogo light={pathname === '/'} />
            <span aria-hidden="true">Tutor <span>Professor</span></span>
          </Link>
          {isStudent && (
            <nav aria-label={t('Atalhos de estudo')} className="hidden items-center gap-1 lg:flex">
              {primaryLinks.map((link) => (
                <Link
                  key={link.href}
                  href={link.href}
                  onClick={event => followLink(event, link.href)}
                  aria-current={isCurrent(link.href) ? 'page' : undefined}
                  className="app-navbar-link"
                >
                  {nameOf(link)}
                </Link>
              ))}
            </nav>
          )}
          <div className="flex min-w-0 items-center gap-2">
            {isStudent && firstName && (
              <Link
                href="/account"
                aria-label={tf('Estudando agora: {name}. Abrir a conta', { name: firstName })}
                className="app-navbar-pill"
              >
                <span className="truncate">{firstName.split(/\s+/)[0]}</span>
              </Link>
            )}
            <button
              ref={menuButton}
              type="button"
              aria-label={t('Abrir menu')}
              aria-haspopup="dialog"
              aria-controls="app-menu-panel"
              onClick={() => dialogRef.current?.showModal()}
              className="app-navbar-menu"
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
            {groups.map((group, index) => (
              <section key={group.label} aria-labelledby={`menu-grupo-${index}`} className={index ? 'mt-4 border-t border-[var(--line-soft)] pt-4' : ''}>
                <h3 id={`menu-grupo-${index}`} className="px-3 text-sm font-bold text-slate-600">{t(group.label)}</h3>
                <ul className="mt-1 grid grid-cols-2 gap-1">
                  {group.links.map((link) => {
                    const { href, hint, icon: Icon } = link;
                    const selected = isCurrent(href);
                    return (
                      <li key={href} className="min-w-0">
                        <Link href={href} onClick={event => followLink(event, href)} aria-current={selected ? 'page' : undefined} className={'flex h-full min-h-12 items-center gap-2 rounded-xl px-3 py-1 text-sm font-bold active:scale-[0.98] ' + (selected ? 'bg-primary-light text-primary-dark' : 'text-slate-800 hover:bg-primary-light')}>
                          <Icon aria-hidden size={18} strokeWidth={1.75} className="shrink-0" />
                          <span className="min-w-0 break-words leading-tight">
                            {nameOf(link)}
                            {hint ? <span className="block text-xs font-medium text-slate-600">{t(hint)}</span> : null}
                          </span>
                        </Link>
                      </li>
                    );
                  })}
                </ul>
              </section>
            ))}
            {authStatus === 'authenticated' && (
              <button type="button" onClick={() => void handleLogout()} className="mt-1 flex min-h-12 w-full items-center gap-2 rounded-xl px-3 text-sm font-bold text-slate-800 hover:bg-primary-light">
                <LogOut aria-hidden size={18} /> {t('Sair')}
              </button>
            )}
            {authStatus === 'unauthenticated' && authLinks.map(({ href, label, icon: Icon }) => (
              <Link key={href} href={href} onClick={closeMenu} className="flex min-h-12 items-center gap-2 rounded-xl px-3 text-sm font-bold text-slate-800 hover:bg-primary-light">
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
