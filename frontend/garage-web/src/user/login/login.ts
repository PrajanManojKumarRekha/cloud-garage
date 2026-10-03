import { Component, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { AuthService } from '@auth0/auth0-angular';

const POST_LOGIN_ROUTE = '/projects';

@Component({
  selector: 'app-login-page',
  imports: [RouterLink],
  templateUrl: './login.html',
  styleUrl: './login.scss',
})
export class LoginPage {
  private readonly auth = inject(AuthService);

  // The application runs zoneless, so Auth0's observables are bridged into signals.
  protected readonly isLoading = toSignal(this.auth.isLoading$, { initialValue: true });
  protected readonly isAuthenticated = toSignal(this.auth.isAuthenticated$, {
    initialValue: false,
  });
  protected readonly user = toSignal(this.auth.user$, { initialValue: null });
  protected readonly error = toSignal(this.auth.error$, { initialValue: null });

  signIn(): void {
    this.auth.loginWithRedirect({ appState: { target: POST_LOGIN_ROUTE } });
  }

  signUp(): void {
    this.auth.loginWithRedirect({
      appState: { target: POST_LOGIN_ROUTE },
      authorizationParams: { screen_hint: 'signup' },
    });
  }

  signOut(): void {
    this.auth.logout({ logoutParams: { returnTo: window.location.origin } });
  }
}
