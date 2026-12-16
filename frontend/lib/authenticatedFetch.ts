const apiBaseUrl = 'http://localhost:8000';

type RefreshedTokens = {
  access?: string;
  refresh?: string;
};

function clearSession() {
  localStorage.removeItem('accessToken');
  localStorage.removeItem('refreshToken');
  localStorage.removeItem('firstName');
  localStorage.removeItem('lastName');
}

export async function authenticatedFetch(
  url: string,
  options: RequestInit = {},
): Promise<Response> {
  const accessToken = localStorage.getItem('accessToken');
  if (!accessToken) {
    throw new Error('Please log in to continue.');
  }

  const sendRequest = (token: string) => {
    const headers = new Headers(options.headers);
    headers.set('Authorization', `Bearer ${token}`);
    return fetch(url, { ...options, headers });
  };

  const response = await sendRequest(accessToken);
  if (response.status !== 401) {
    return response;
  }

  const refreshToken = localStorage.getItem('refreshToken');
  if (!refreshToken) {
    clearSession();
    window.location.assign('/login');
    return response;
  }

  const refreshResponse = await fetch(`${apiBaseUrl}/token/refresh/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh: refreshToken }),
  });
  if (!refreshResponse.ok) {
    clearSession();
    window.location.assign('/login');
    return response;
  }

  const tokens: RefreshedTokens = await refreshResponse.json();
  if (!tokens.access) {
    clearSession();
    window.location.assign('/login');
    return response;
  }

  localStorage.setItem('accessToken', tokens.access);
  if (tokens.refresh) {
    localStorage.setItem('refreshToken', tokens.refresh);
  }

  const retryResponse = await sendRequest(tokens.access);
  if (retryResponse.status === 401) {
    clearSession();
    window.location.assign('/login');
  }
  return retryResponse;
}
