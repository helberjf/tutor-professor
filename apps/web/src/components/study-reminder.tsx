'use client';

import { useEffect } from 'react';

import { api } from '@/lib/api';
import { t } from '@/lib/i18n';
import {
  STUDY_REMINDER_CHANGED_EVENT,
  isReminderDue,
  localDateKey,
  readStudyReminderPrefs,
  reminderMessage,
  writeStudyReminderPrefs,
} from '@/lib/study-reminder';

const CHECK_EVERY_MS = 5 * 60 * 1000;

async function showReminder(body: string) {
  const title = t('Hora de estudar');
  const options: NotificationOptions = { body, icon: '/icons/icon-192.png', tag: 'study-reminder', data: { url: '/study' } };
  // On a phone only the service worker may show a notification.
  const registration = 'serviceWorker' in navigator ? await navigator.serviceWorker.getRegistration() : undefined;
  if (registration) {
    await registration.showNotification(title, options);
    return;
  }
  const notification = new Notification(title, options);
  notification.onclick = () => {
    window.focus();
    window.location.assign('/study');
  };
}

/**
 * Checks once in a while, while the app is open, whether the evening has come
 * and today's study is still undone, and says so once a day.
 */
export function StudyReminder() {
  useEffect(() => {
    if (typeof window === 'undefined' || !('Notification' in window)) return;
    let checking = false;

    const check = async () => {
      const prefs = readStudyReminderPrefs();
      if (checking || !isReminderDue(prefs) || Notification.permission !== 'granted') return;
      checking = true;
      try {
        const state = await api.getStudyMotivation();
        const message = reminderMessage(state);
        if (message) await showReminder(message);
        writeStudyReminderPrefs({ ...readStudyReminderPrefs(), lastHandled: localDateKey() });
      } catch {
        /* logged out or offline: try again on the next check */
      } finally {
        checking = false;
      }
    };

    void check();
    const timer = window.setInterval(() => void check(), CHECK_EVERY_MS);
    const onVisible = () => {
      if (document.visibilityState === 'visible') void check();
    };
    document.addEventListener('visibilitychange', onVisible);
    window.addEventListener(STUDY_REMINDER_CHANGED_EVENT, check);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange', onVisible);
      window.removeEventListener(STUDY_REMINDER_CHANGED_EVENT, check);
    };
  }, []);

  return null;
}
