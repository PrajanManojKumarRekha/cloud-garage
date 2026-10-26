import { HttpClient } from '@angular/common/http';
import { inject, Injectable, InjectionToken } from '@angular/core';
import { Observable } from 'rxjs';

import { RegisterUserRequest, User } from './user-types';

export interface UserApiClient {
  register(request: RegisterUserRequest): Observable<User>;
  getCurrentUser(): Observable<User>;
  provisionCurrentUser(): Observable<User>;
}

export const USER_API_CLIENT = new InjectionToken<UserApiClient>('UserApiClient');

@Injectable({ providedIn: 'root' })
export class HttpUserApiClient implements UserApiClient {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = '/api/v1/users';

  register(request: RegisterUserRequest): Observable<User> {
    return this.http.post<User>(this.baseUrl, request);
  }

  getCurrentUser(): Observable<User> {
    return this.http.get<User>(`${this.baseUrl}/me`);
  }

  provisionCurrentUser(): Observable<User> {
    return this.http.put<User>(`${this.baseUrl}/me`, null);
  }
}
