/** @typedef {import('../types.js').EndpointDefinition} EndpointDefinition */

/** @type {Record<string, EndpointDefinition>} */
export const userEndpoints = {
  'get-or-create-current-user': {
    method: 'PUT',
    pathTemplate: '/api/v1/users/me',
    body: null,
    expectedStatus: 200,
    validateBody: (body) => {
      if (!body || typeof body !== 'object') return false;
      if (!body.id || !body.email || !body.displayName) return false;
      return body.status === 'ACTIVE';
    },
    rateLimited: false,
  },
};

export const userEndpointKeys = Object.keys(userEndpoints);
