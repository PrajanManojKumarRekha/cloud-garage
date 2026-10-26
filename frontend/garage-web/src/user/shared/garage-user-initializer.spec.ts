import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { Store } from '@ngrx/store';
import { AuthService } from '@auth0/auth0-angular';
import { BehaviorSubject, of, Subject, throwError } from 'rxjs';

import { userProfileActions } from '../store/user-profile/user-profile.actions';
import { GarageUserInitializer } from './garage-user-initializer';
import { USER_API_CLIENT } from './user-api-client';

describe('GarageUserInitializer', () => {
  const user = { id: 'garage-user-id', email: 'user@example.com', displayName: 'Garage User' };
  let isLoading$: BehaviorSubject<boolean>;
  let isAuthenticated$: BehaviorSubject<boolean>;
  let provisionCurrentUser: ReturnType<typeof vi.fn>;
  let dispatch: ReturnType<typeof vi.fn>;
  let initializer: GarageUserInitializer;

  beforeEach(() => {
    isLoading$ = new BehaviorSubject(true);
    isAuthenticated$ = new BehaviorSubject(false);
    provisionCurrentUser = vi.fn().mockReturnValue(of(user));
    dispatch = vi.fn();

    TestBed.configureTestingModule({
      providers: [
        GarageUserInitializer,
        { provide: AuthService, useValue: { isLoading$, isAuthenticated$ } },
        {
          provide: USER_API_CLIENT,
          useValue: { provisionCurrentUser },
        },
        { provide: Store, useValue: { dispatch } },
      ],
    });
    initializer = TestBed.inject(GarageUserInitializer);
  });

  it('waits for Auth0 and does not provision while logged out', () => {
    isLoading$.next(false);
    expect(provisionCurrentUser).not.toHaveBeenCalled();

    isLoading$.next(true);
    isAuthenticated$.next(true);
    expect(provisionCurrentUser).not.toHaveBeenCalled();

    isLoading$.next(false);
    isAuthenticated$.next(false);

    expect(provisionCurrentUser).toHaveBeenCalledTimes(1);
  });

  it('provisions once for repeated authenticated emissions and stores the user', () => {
    provisionCurrentUser.mockReturnValue(of(user));

    isLoading$.next(false);
    isAuthenticated$.next(true);
    isAuthenticated$.next(true);

    expect(provisionCurrentUser).toHaveBeenCalledTimes(1);
    expect(dispatch).toHaveBeenCalledWith(userProfileActions.loadSucceeded({ user }));
  });

  it('keeps readiness pending until provisioning succeeds', () => {
    const response = new Subject<typeof user>();
    provisionCurrentUser.mockReturnValue(response);
    const ready = vi.fn();

    isLoading$.next(false);
    isAuthenticated$.next(true);
    initializer.waitUntilReady().subscribe(ready);

    expect(ready).not.toHaveBeenCalled();
    response.next(user);
    response.complete();
    expect(ready).toHaveBeenCalledWith(true);
  });

  it('retries after a temporary service failure', () => {
    provisionCurrentUser
      .mockReturnValueOnce(
        throwError(() => new HttpErrorResponse({ status: 503, statusText: 'Unavailable' })),
      )
      .mockReturnValueOnce(of(user));

    isLoading$.next(false);
    isAuthenticated$.next(true);
    initializer.retry();

    expect(provisionCurrentUser).toHaveBeenCalledTimes(2);
    expect(dispatch).toHaveBeenLastCalledWith(userProfileActions.loadSucceeded({ user }));
  });

  it('explains missing verified profile claims', () => {
    provisionCurrentUser.mockReturnValue(
      throwError(() => new HttpErrorResponse({ status: 422, statusText: 'Unprocessable' })),
    );
    const error = vi.fn();
    initializer.error$.subscribe(error);

    isLoading$.next(false);
    isAuthenticated$.next(true);

    expect(error).toHaveBeenLastCalledWith({
      message:
        'Your Auth0 profile is missing a verified email required to create your Garage account.',
      retryable: false,
    });
  });

  it('clears the Garage user on logout', () => {
    provisionCurrentUser.mockReturnValue(of(user));
    isLoading$.next(false);
    isAuthenticated$.next(true);
    dispatch.mockClear();

    isAuthenticated$.next(false);

    expect(dispatch).toHaveBeenCalledWith(userProfileActions.cleared());
  });
});
