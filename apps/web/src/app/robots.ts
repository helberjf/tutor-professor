import type { MetadataRoute } from 'next';

import { SITE_URL } from '@/lib/site';

export default function robots(): MetadataRoute.Robots {
  return {
    rules: {
      userAgent: '*',
      allow: '/',
      // Everything behind the login: a crawler only ever sees a spinner there.
      disallow: ['/account', '/admin', '/api/', '/connect', '/onboarding', '/session', '/login/google'],
    },
    sitemap: `${SITE_URL}/sitemap.xml`,
  };
}
