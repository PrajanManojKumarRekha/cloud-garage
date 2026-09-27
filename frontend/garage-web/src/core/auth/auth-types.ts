export interface AuthUser {
  id: string;
  email: string | null;
  name: string | null;
  picture: string | null;
}

export interface AuthSession {
  accessToken: string;
  /** Epoch milliseconds at which the access token stops being valid. */
  expiresAt: number;
  user: AuthUser;
}

/** A failure from Auth0 reduced to a message that is safe to show to the user. */
export class AuthError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'AuthError';
  }
}
