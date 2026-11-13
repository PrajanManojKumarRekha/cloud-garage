/** @typedef {import('../types.js').EndpointDefinition} EndpointDefinition */

/** @type {Record<string, EndpointDefinition>} */
export const projectEndpoints = {
  'get-project-context': {
    method: 'GET',
    pathTemplate: '/api/v1/projects/{projectId}/context',
    pathParams: ['projectId'],
    expectedStatus: 200,
    validateBody: (body, ctx) => {
      if (!body || typeof body !== 'object') return false;
      if (!body.project || typeof body.project !== 'object') return false;
      if (ctx.projectId && String(body.project.id) !== String(ctx.projectId)) {
        return false;
      }
      const arrays = [
        'repositories',
        'components',
        'relationships',
        'environments',
        'integrations',
        'databaseMetadata',
      ];
      return arrays.every((k) => Array.isArray(body[k]));
    },
    rateLimited: true,
  },
};

export const projectEndpointKeys = Object.keys(projectEndpoints);
