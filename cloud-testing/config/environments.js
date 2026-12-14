/** @typedef {{ name: string, baseUrl: string }} Environment */

const DEV_LOCAL = {
  name: 'dev-local',
  baseUrl: 'http://localhost:8080',
};

/**
 * @param {Record<string, string>} env - k6 __ENV
 * @returns {Environment}
 */
export function resolveEnvironment(env) {
  const name = (env.TARGET_ENV || '').trim();
  if (!name) {
    throw new Error('TARGET_ENV is required (dev-local | dev-cloud)');
  }

  if (name === 'dev-local') {
    return DEV_LOCAL;
  }

  if (name === 'dev-cloud') {
    const baseUrl = (env.DEV_CLOUD_BASE_URL || '').trim().replace(/\/+$/, '');
    if (!baseUrl) {
      throw new Error('DEV_CLOUD_BASE_URL is required when TARGET_ENV=dev-cloud');
    }
    if (!baseUrl.startsWith('https://')) {
      throw new Error('DEV_CLOUD_BASE_URL must use HTTPS');
    }
    if (env.CONFIRM_SHARED_ENV !== 'true') {
      throw new Error(
        'dev-cloud targets a shared environment. Set CONFIRM_SHARED_ENV=true to run.',
      );
    }
    return { name: 'dev-cloud', baseUrl };
  }

  throw new Error(`Unknown TARGET_ENV: ${name}. Use dev-local or dev-cloud`);
}
