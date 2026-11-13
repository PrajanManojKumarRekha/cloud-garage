/**
 * @typedef {object} EndpointDefinition
 * @property {string} method
 * @property {string} pathTemplate
 * @property {string[]} [pathParams]
 * @property {object|null} [body]
 * @property {number} expectedStatus
 * @property {(body: object, ctx: object) => boolean} [validateBody]
 * @property {boolean} [rateLimited]
 */

export {};
