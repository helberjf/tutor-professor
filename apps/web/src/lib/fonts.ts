import { Inter } from 'next/font/google';

// Downloaded at build time and served by this site: the browser never calls
// Google, which the Content-Security-Policy would block anyway.

/** The interface asked for Inter everywhere but nothing delivered it. */
export const inter = Inter({ subsets: ['latin'], display: 'swap' });
