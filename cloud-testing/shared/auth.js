import http from 'k6/http';
import encoding from 'k6/encoding';

/**
 * Auth0 M2M / resource-owner client settings (no user credentials).
 * @param {Record<string, string>} env
 */
export function loadAuth0ClientConfig(env) {
  const domain = (env.AUTH0_DOMAIN || '').trim();
  const clientId = (env.AUTH0_CLIENT_ID || '').trim();
  const clientSecret = (env.AUTH0_CLIENT_SECRET || '').trim();
  const audience = (env.AUTH0_AUDIENCE || '').trim();

  const missing = [];
  if (!domain) missing.push('AUTH0_DOMAIN');
  if (!clientId) missing.push('AUTH0_CLIENT_ID');
  if (!clientSecret) missing.push('AUTH0_CLIENT_SECRET');
  if (!audience) missing.push('AUTH0_AUDIENCE');

  if (missing.length) {
    throw new Error(
      `Missing Auth0 configuration: ${missing.join(', ')}. Set OS environment variables (see .env.example).`,
    );
  }

  return { domain, clientId, clientSecret, audience };
}

/**
 * @param {Record<string, string>} env
 */
export function loadAuthConfig(env) {
  const client = loadAuth0ClientConfig(env);
  const email = (env.AUTH0_TEST_USER_EMAIL || '').trim();
  const password = (env.AUTH0_TEST_USER_PASSWORD || '').trim();

  const missing = [];
  if (!email) missing.push('AUTH0_TEST_USER_EMAIL');
  if (!password) missing.push('AUTH0_TEST_USER_PASSWORD');

  if (missing.length) {
    throw new Error(
      `Missing Auth0 configuration: ${missing.join(', ')}. Set OS environment variables (see .env.example).`,
    );
  }

  return { ...client, email, password };
}

/**
 * @param {ReturnType<typeof loadAuthConfig>} config
 * @returns {string} access token
 */
export function getAccessToken(config) {
  const url = `https://${config.domain}/oauth/token`;
  const body = {
    grant_type: 'password',
    username: config.email,
    password: config.password,
    audience: config.audience,
    client_id: config.clientId,
    client_secret: config.clientSecret,
  };

  const res = http.post(url, body, {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    tags: { benchmark: 'false', name: 'Auth0 token' },
    timeout: '30s',
  });

  if (res.status !== 200) {
    let detail = `HTTP ${res.status}`;
    try {
      const parsed = res.json();
      if (parsed && parsed.error) {
        detail += ` (${parsed.error}: ${parsed.error_description || 'No details'})`;
      }
    } catch {
      /* ignore */
    }
    throw new Error(`Auth0 token request failed: ${detail}`);
  }

  const json = res.json();
  if (!json.access_token) {
    throw new Error('Auth0 token response missing access_token');
  }
  return json.access_token;
}

/**
 * Decode JWT payload without signature verification (gateway validates).
 * @param {string} token
 */
function decodePayload(token) {
  const parts = token.split('.');
  if (parts.length < 2) {
    throw new Error('Malformed JWT');
  }
  const json = JSON.parse(encoding.b64decode(parts[1], 'rawurl', 's'));
  return json;
}

/**
 * @param {string} token
 * @param {{ audience: string, domain: string, minRemainingSeconds?: number }} opts
 */
export function assertTokenUsable(token, opts) {
  const payload = decodePayload(token);
  const issuerHttps = `https://${opts.domain}/`;
  const issuerHttp = `https://${opts.domain}`;

  if (!payload.sub || String(payload.sub).trim() === '') {
    throw new Error('JWT missing sub claim');
  }

  const iss = payload.iss;
  if (iss !== issuerHttps && iss !== issuerHttp && iss !== issuerHttps.replace(/\/$/, '')) {
    throw new Error(`JWT iss mismatch (expected Auth0 domain, got ${iss})`);
  }

  const aud = payload.aud;
  const audList = Array.isArray(aud) ? aud : aud ? [aud] : [];
  if (!audList.includes(opts.audience)) {
    throw new Error('JWT aud does not include configured audience');
  }

  const now = Math.floor(Date.now() / 1000);
  const exp = payload.exp;
  if (typeof exp !== 'number') {
    throw new Error('JWT missing exp');
  }
  const minRemaining = opts.minRemainingSeconds ?? 120;
  if (exp - now < minRemaining) {
    throw new Error(
      `JWT expires in ${exp - now}s; need at least ${minRemaining}s for this run`,
    );
  }

  const hasEmail =
    payload.email || payload['https://garage-project-service/claims/email'];
  const verified =
    payload.email_verified === true ||
    payload['https://garage-project-service/claims/email_verified'] === true;

  if (!hasEmail || !verified) {
    throw new Error(
      'JWT missing verified email claims (check Auth0 Action for Password Grant)',
    );
  }

  return { sub: payload.sub };
}
