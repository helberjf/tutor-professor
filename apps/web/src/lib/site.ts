/** Who answers for the service. Filled in by the deployment, never guessed. */
export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || 'https://tutorprofessor.vercel.app').replace(/\/$/, '');
export const SUPPORT_EMAIL = (process.env.NEXT_PUBLIC_SUPPORT_EMAIL || '').trim();
export const LEGAL_NAME = (process.env.NEXT_PUBLIC_LEGAL_NAME || '').trim();
export const LEGAL_DOCUMENT = (process.env.NEXT_PUBLIC_LEGAL_DOCUMENT || '').trim();
export const LEGAL_ADDRESS = (process.env.NEXT_PUBLIC_LEGAL_ADDRESS || '').trim();

/** The provider details the law asks for. Until they exist the legal pages say so. */
export const LEGAL_DETAILS_READY = Boolean(LEGAL_NAME && LEGAL_DOCUMENT && SUPPORT_EMAIL);
