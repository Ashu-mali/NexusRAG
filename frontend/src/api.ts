const base = '/api/v1';
export class ApiError extends Error {
  constructor(message: string, public status: number) {super(message);}
}
export function expireSession(token: string) {
  if (token) window.dispatchEvent(new CustomEvent<string>('nexus-session-expired', {detail: token}));
}
export async function checkedFetch(path: string, token: string, options: RequestInit = {}): Promise<Response> {
  const headers = new Headers(options.headers);
  if (token) headers.set('Authorization', `Bearer ${token}`);
  const response = await fetch(base + path, {...options, headers});
  if (response.ok) return response;
  if (response.status === 401 && token) expireSession(token);
  let message = response.status === 401 && token ? 'Your session expired. Please sign in again.' : `Request failed (${response.status})`;
  try {
    const payload = await response.json();
    if (typeof payload.detail === 'string' && !(response.status === 401 && token)) message = payload.detail;
    else if (Array.isArray(payload.detail)) message = payload.detail.map((x: {msg?:string})=>x.msg || 'Invalid input').join('; ');
  } catch { /* non-JSON error response */ }
  throw new ApiError(message,response.status);
}
export async function api<T>(path: string, token: string, options: RequestInit = {}): Promise<T> {
  return (await checkedFetch(path,token,options)).json() as Promise<T>;
}
export const json = (data: unknown): RequestInit => ({
  method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)
});
export function jwtExpiry(token: string): number | null {
  try {
    const part=token.split('.')[1].replace(/-/g,'+').replace(/_/g,'/');
    const payload=JSON.parse(atob(part.padEnd(Math.ceil(part.length/4)*4,'=')));
    return typeof payload.exp==='number' && Number.isFinite(payload.exp) ? payload.exp*1000 : null;
  } catch { return null; }
}
