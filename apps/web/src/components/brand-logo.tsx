import { GraduationCap } from 'lucide-react';

/**
 * The app's mark. With `light`, a reflection keeps running along its
 * edge, faster under the pointer. Only the
 * home asks for it: on the pages where people read and answer, nothing moves.
 */
export function BrandLogo({ light = false }: { light?: boolean }) {
  return (
    <span className="brand-logo bg-gradient-to-br from-sky-400 via-indigo-500 to-emerald-400" data-light={light || undefined} aria-hidden="true">
      <GraduationCap size={22} className="text-white" />
    </span>
  );
}
