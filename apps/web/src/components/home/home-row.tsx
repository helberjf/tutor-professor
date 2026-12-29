import Link from 'next/link';
import type { ReactNode } from 'react';
import { ChevronRight } from 'lucide-react';

/** One line of a list: an icon, a name, what it is, an optional number and a chevron. */
export function HomeRow({ href, title, detail, meta, icon }: {
  href: string;
  title: ReactNode;
  detail?: ReactNode;
  meta?: ReactNode;
  icon?: ReactNode;
}) {
  return (
    <li>
      <Link href={href} className="home-row">
        {icon}
        <span className="home-row-text">
          <span className="home-row-main">
            <span className="home-row-name" title={typeof title === 'string' ? title : undefined}>{title}</span>
            {detail ? <small>{detail}</small> : null}
          </span>
          {meta ? <span className="home-row-meta">{meta}</span> : null}
        </span>
        <ChevronRight size={16} aria-hidden />
      </Link>
    </li>
  );
}
