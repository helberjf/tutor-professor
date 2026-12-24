import { api } from '@/lib/api';

/** Tells the API's log that a screen broke. The path goes without its query string. */
export function reportScreenError(error: Error & { digest?: string }): void {
  void api.reportClientError({
    message: `${error.name}: ${error.message}`.slice(0, 300),
    path: window.location.pathname.slice(0, 200),
    digest: error.digest?.slice(0, 80),
  });
}
