import { InjectionToken } from '@angular/core';

import { RegisterUserRequest, User } from './user-types';

export interface UserApiClient {
  register(request: RegisterUserRequest): Promise<User>;
  getCurrentUser(): Promise<User>;
}

export const USER_API_CLIENT = new InjectionToken<UserApiClient>('UserApiClient');
