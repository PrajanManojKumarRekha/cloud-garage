/** Providers the Project Service can connect through OAuth. */
export type OAuthProvider = 'github' | 'bitbucket';

export const OAUTH_PROVIDERS: readonly OAuthProvider[] = ['github', 'bitbucket'];

export interface AuthorizationUrlResponse {
  authorizationUrl: string;
}

export interface LinkedRepository {
  id: string;
  name: string;
  url: string;
  provider: OAuthProvider;
  defaultBranch: string;
}
