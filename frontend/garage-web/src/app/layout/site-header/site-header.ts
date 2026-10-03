import { Component, HostListener, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { IsActiveMatchOptions, RouterLink, RouterLinkActive } from '@angular/router';
import { AuthService } from '@auth0/auth0-angular';

@Component({
  selector: 'app-site-header',
  imports: [RouterLink, RouterLinkActive],
  templateUrl: './site-header.html',
  styleUrl: './site-header.scss',
})
export class SiteHeader {
  private readonly auth = inject(AuthService);

  // The application runs zoneless, so Auth0's stream is bridged into a signal.
  protected readonly isAuthenticated = toSignal(this.auth.isAuthenticated$, {
    initialValue: false,
  });

  readonly birds = Array.from({ length: 18 });
  readonly menuOpen = signal(false);
  readonly fragmentMatchOptions: IsActiveMatchOptions = {
    paths: 'exact',
    queryParams: 'ignored',
    matrixParams: 'ignored',
    fragment: 'exact',
  };

  toggleMenu(): void {
    this.menuOpen.update((isOpen) => !isOpen);
  }

  signOut(): void {
    this.closeMenu();
    this.auth.logout({ logoutParams: { returnTo: window.location.origin } });
  }

  closeMenu(): void {
    this.menuOpen.set(false);
  }

  @HostListener('document:keydown.escape')
  closeMenuOnEscape(): void {
    this.closeMenu();
  }
}
