const configuredApiUrl = process.env.NEXT_PUBLIC_API_URL;

export const API_BASE_URL = configuredApiUrl
  ? configuredApiUrl.startsWith('http')
    ? configuredApiUrl
    : `https://${configuredApiUrl}`
  : 'http://localhost:8000';
