export const environment = {
  production: true,
  // Temporary project owner until the user identity contract is implemented.
  mockProjectOwnerId: null as string | null,
  auth0: {
    domain: 'TODO_TENANT.eu.auth0.com',
    clientId: 'TODO_CLIENT_ID',
    audience: 'TODO_API_IDENTIFIER', // remove if no API was created
    connection: 'Username-Password-Authentication',
  },
};
