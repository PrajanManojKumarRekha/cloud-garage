import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from '@auth0/auth0-angular';
import { map, take } from 'rxjs';

/**
 * Keeps signed-out visitors out of the project pages, sending them to the Garage sign-in page
 * and remembering where they were headed so sign-in can return them there.
 *
 * `isAuthenticated$` does not emit until the Auth0 SDK has finished restoring a stored session,
 * so reloading a project page does not bounce a signed-in user back to sign-in.
 */
export const authenticatedGuard: CanActivateFn = (_route, state) => {
  const router = inject(Router);

  return inject(AuthService).isAuthenticated$.pipe(
    take(1),
    map(
      (isAuthenticated) =>
        isAuthenticated ||
        router.createUrlTree(['/login'], { queryParams: { returnUrl: state.url } }),
    ),
  );
};
