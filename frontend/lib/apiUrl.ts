const configuredApiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
const apiBaseUrl = /^https?:\/\//i.test(configuredApiUrl)
  ? configuredApiUrl.replace(/\/+$/, '')
  : `https://${configuredApiUrl.replace(/\/+$/, '')}`;

export function apiUrl(path: string): string {
  return `${apiBaseUrl}/${path.replace(/^\/+/, '')}`;
}
