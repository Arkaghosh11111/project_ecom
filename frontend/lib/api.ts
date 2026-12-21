const configuredApiUrl = process.env.NEXT_PUBLIC_API_URL;
const fallbackApiUrl =
  process.env.NODE_ENV === 'production'
    ? 'https://streetwear-backend-agjb.onrender.com'
    : 'http://localhost:8000';

export const API_BASE_URL = configuredApiUrl
  ? configuredApiUrl.startsWith('http')
    ? configuredApiUrl
    : `https://${configuredApiUrl}`
  : fallbackApiUrl;
