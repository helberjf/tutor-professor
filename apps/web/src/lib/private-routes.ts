const PRIVATE_PATH_PREFIXES = [
  '/account',
  '/activity-log',
  '/admin',
  '/books',
  '/chat',
  '/dashboard',
  '/diverse',
  '/exams',
  '/grammar',
  '/lesson',
  '/objectives',
  '/onboarding',
  '/parents',
  '/quick-review',
  '/quiz',
  '/review',
  '/session',
  '/study',
  '/study-log',
  '/words',
];

function normalizePathname(path: string) {
  const [pathname] = path.split(/[?#]/, 1);
  if (!pathname || pathname === '/') {
    return '/';
  }
  return pathname.endsWith('/') && pathname.length > 1 ? pathname.slice(0, -1) : pathname;
}

export function isPrivateAppPath(path: string) {
  const pathname = normalizePathname(path);
  return PRIVATE_PATH_PREFIXES.some((prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`));
}
