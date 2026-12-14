import { Component, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { AuthService } from '@auth0/auth0-angular';
import { GarageUserInitializer } from '../shared/garage-user-initializer';

const DEFAULT_POST_LOGIN_ROUTE = '/projects';

@Component({
  selector: 'app-login-page',
  imports: [RouterLink],
  templateUrl: './login.html',
  styleUrl: './login.scss',
})
export class LoginPage {
  private readonly auth = inject(AuthService);
  private readonly route = inject(ActivatedRoute);
  private readonly garageUser = inject(GarageUserInitializer);

  // The application runs zoneless, so Auth0's observables are bridged into signals.
  protected readonly isLoading = toSignal(this.auth.isLoading$, { initialValue: true });
  protected readonly isAuthenticated = toSignal(this.auth.isAuthenticated$, {
    initialValue: false,
  });
  protected readonly user = toSignal(this.auth.user$, { initialValue: null });
  protected readonly error = toSignal(this.auth.error$, { initialValue: null });
  protected readonly garageUserError = toSignal(this.garageUser.error$, { initialValue: null });

  /**
   * Where the guard was taking the visitor before sign-in interrupted them. Only in-app paths are
   * accepted, so a crafted `returnUrl` cannot turn the sign-in link into an off-site redirect.
   */
  private postLoginTarget(): string {
    const returnUrl = this.route.snapshot.queryParamMap.get('returnUrl');
    return returnUrl?.startsWith('/') && !returnUrl.startsWith('//')
      ? returnUrl
      : DEFAULT_POST_LOGIN_ROUTE;
  }

  signIn(): void {
    this.auth.loginWithRedirect({ appState: { target: this.postLoginTarget() } });
  }

  signUp(): void {
    this.auth.loginWithRedirect({
      appState: { target: this.postLoginTarget() },
      authorizationParams: { screen_hint: 'signup' },
    });
  }

  signOut(): void {
    this.auth.logout({ logoutParams: { returnTo: window.location.origin } });
  }

  retryGarageUserInitialization(): void {
    this.garageUser.retry();
  }
}
