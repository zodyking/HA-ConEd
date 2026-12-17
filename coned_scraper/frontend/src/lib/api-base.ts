/**
 * Returns the API base URL for fetch calls.
 * Under HA ingress (subpath), derives from current location so relative requests resolve correctly.
 * Android WebView often omits the trailing slash; prefer <base href> when the server set it.
 */
export function getApiBase(): string {
  if (typeof window === 'undefined') {
    return '/api'
  }
  const baseHref = document.querySelector('base[href]')?.getAttribute('href')
  if (baseHref && baseHref !== './') {
    try {
      const apiPath = new URL('api', new URL(baseHref, window.location.href)).pathname
      return apiPath.replace(/\/$/, '') || '/api'
    } catch {
      /* fall through */
    }
  }
  const pathname = window.location.pathname.replace(/\/$/, '')
  if (!pathname || pathname === '/' || pathname === '/index' || pathname === '/index.html') {
    return '/api'
  }
  return pathname + '/api'
}
