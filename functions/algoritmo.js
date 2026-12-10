export async function onRequest(context) {
  const { request, env } = context;
  const url = new URL(request.url);

  const auth = request.headers.get('Authorization');
  const expectedUser = env.DASHBOARD_USER || 'admin';
  const expectedPass = env.DASHBOARD_PASS || 'Yucata85';

  if (!auth) {
    return new Response('Acceso restringido', {
      status: 401,
      headers: { 'WWW-Authenticate': 'Basic realm="Login SOMA"' }
    });
  }

  let decoded;
  try {
    decoded = atob(auth.slice(6));
  } catch {
    return new Response('Acceso restringido', { status: 401, headers: { 'WWW-Authenticate': 'Basic realm="Login SOMA"' } });
  }
  const [user, pass] = decoded.split(':');
  if (user !== expectedUser || pass !== expectedPass) {
    return new Response('Acceso restringido', { status: 401, headers: { 'WWW-Authenticate': 'Basic realm="Login SOMA"' } });
  }

  const assetUrl = new URL(url);
  assetUrl.pathname = '/web/algoritmo_soma.html';
  const assetRequest = new Request(assetUrl.toString(), request);
  return env.ASSETS.fetch(assetRequest);
}
