import { HttpErrorResponse } from '@angular/common/http';
import { DestroyRef, inject, Injectable } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Store } from '@ngrx/store';
import { AuthService } from '@auth0/auth0-angular';
import {
  BehaviorSubject,
  combineLatest,
  distinctUntilChanged,
  filter,
  map,
  Observable,
  take,
} from 'rxjs';

import { userProfileActions } from '../store/user-profile/user-profile.actions';
import { USER_API_CLIENT } from './user-api-client';

export type GarageUserInitializationStatus = 'idle' | 'loading' | 'ready' | 'error';

export interface GarageUserInitializationError {
  message: string;
  retryable: boolean;
}

@Injectable({ providedIn: 'root' })
export class GarageUserInitializer {
  private readonly auth = inject(AuthService);
  private readonly api = inject(USER_API_CLIENT);
  private readonly store = inject(Store);
  private readonly destroyRef = inject(DestroyRef);

  private readonly statusSubject = new BehaviorSubject<GarageUserInitializationStatus>('idle');
  private readonly errorSubject = new BehaviorSubject<GarageUserInitializationError | null>(null);
  private authenticated = false;
  private attemptedForSession = false;
  private sessionVersion = 0;

  readonly status$ = this.statusSubject.asObservable().pipe(distinctUntilChanged());
  readonly error$ = this.errorSubject.asObservable().pipe(distinctUntilChanged());

  constructor() {
    combineLatest([this.auth.isLoading$, this.auth.isAuthenticated$])
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(([isLoading, isAuthenticated]) => {
        if (isLoading) return;

        this.authenticated = isAuthenticated;
        if (!isAuthenticated) {
          this.clear();
          return;
        }

        this.initialize();
      });
  }

  waitUntilReady(): Observable<boolean> {
    this.initialize();
    return this.status$.pipe(
      filter((status) => status === 'ready' || status === 'error'),
      take(1),
      map((status) => status === 'ready'),
    );
  }

  retry(): void {
    if (!this.authenticated || this.statusSubject.value === 'loading') return;
    this.attemptedForSession = false;
    this.initialize();
  }

  clear(): void {
    this.sessionVersion += 1;
    this.attemptedForSession = false;
    this.statusSubject.next('idle');
    this.errorSubject.next(null);
    this.store.dispatch(userProfileActions.cleared());
  }

  private initialize(): void {
    if (!this.authenticated || this.attemptedForSession) return;

    this.attemptedForSession = true;
    this.statusSubject.next('loading');
    this.errorSubject.next(null);
    this.store.dispatch(userProfileActions.loadRequested());
    const provisioningSession = this.sessionVersion;

    this.api
      .provisionCurrentUser()
      .pipe(take(1), takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (user) => {
          if (!this.authenticated || provisioningSession !== this.sessionVersion) return;
          this.store.dispatch(userProfileActions.loadSucceeded({ user }));
          this.statusSubject.next('ready');
        },
        error: (error: unknown) => {
          if (!this.authenticated || provisioningSession !== this.sessionVersion) return;
          const initializationError = this.toInitializationError(error);
          this.store.dispatch(userProfileActions.failed({ error: initializationError.message }));
          this.errorSubject.next(initializationError);
          this.statusSubject.next('error');
        },
      });
  }

  private toInitializationError(error: unknown): GarageUserInitializationError {
    if (error instanceof HttpErrorResponse && error.status === 422) {
      return {
        message:
          'Your Auth0 profile is missing a verified email required to create your Garage account.',
        retryable: false,
      };
    }
    if (error instanceof HttpErrorResponse && error.status === 401) {
      return {
        message: 'Your session could not be verified. Please sign out and sign in again.',
        retryable: false,
      };
    }
    return {
      message: 'Garage account services are temporarily unavailable. Please try again.',
      retryable: true,
    };
  }
}
