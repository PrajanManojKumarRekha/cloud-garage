export const environment = {
  production: false,
  // Temporary project owner until the user identity contract is implemented.
  mockProjectOwnerId: '00000000-0000-4000-8000-000000000010' as string | null,
  auth0: {
    domain: 'dev-o6bi0egy5euafjnh.us.auth0.com',
    clientId: 'fAJFG3JhyzLeixmd6xbnPW9L05E4x83g',
    audience: 'https://garage-project-service',
  },
};
