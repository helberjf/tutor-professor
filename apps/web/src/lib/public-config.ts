'use client';

import { useEffect, useState } from 'react';

import { api, type PublicConfig } from '@/lib/api';

let shared: Promise<PublicConfig> | null = null;

/**
 * What this deployment offers (Google, demo, payments), asked once per visit.
 *
 * Null until the API answers, and it stays null when it does not: a screen then
 * hides the option, because a missing button is better than one that fails.
 */
export function usePublicConfig(): PublicConfig | null {
  const [config, setConfig] = useState<PublicConfig | null>(null);

  useEffect(() => {
    let cancelled = false;
    shared ??= api.getPublicConfig();
    shared
      .then((value) => {
        if (!cancelled) setConfig(value);
      })
      .catch(() => {
        // Forget the failure, so the next screen asks again.
        shared = null;
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return config;
}
