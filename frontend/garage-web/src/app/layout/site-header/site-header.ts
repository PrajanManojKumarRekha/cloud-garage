import { Component, HostListener, inject, signal } from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import {
  ActivatedRoute,
  IsActiveMatchOptions,
  NavigationEnd,
  Router,
  RouterLink,
  RouterLinkActive,
} from '@angular/router';
import { AuthService } from '@auth0/auth0-angular';
import { filter } from 'rxjs';

@Component({
  selector: 'app-site-header',
  imports: [RouterLink, RouterLinkActive],
  templateUrl: './site-header.html',
  styleUrl: './site-header.scss',
})
export class SiteHeader {
  private readonly auth = inject(AuthService);
  private readonly route = inject(ActivatedRoute);

  // The application runs zoneless, so Auth0's stream is bridged into a signal.
  protected readonly isAuthenticated = toSignal(this.auth.isAuthenticated$, {
    initialValue: false,
  });
  protected readonly showPromotion = signal(this.readShowPromotion());

  readonly starTracks = [0, 1] as const;
  // Hand-placed, mostly tiny dots with a few sparkles, so the field reads as organic.
  readonly stars = [
    { x: 4, y: 30, size: 2, opacity: 0.3, color: '#9a86b4', sparkle: false },
    { x: 8, y: 19, size: 2, opacity: 0.22, color: '#9a86b4', sparkle: false },
    { x: 47, y: 23, size: 2, opacity: 0.24, color: '#9a86b4', sparkle: false },
    { x: 75, y: 8, size: 2, opacity: 0.26, color: '#b49bcf', sparkle: false },
    { x: 13, y: 9, size: 2, opacity: 0.45, color: '#b49bcf', sparkle: false },
    { x: 22, y: 24, size: 7, opacity: 0.55, color: '#c9a7ee', sparkle: true },
    { x: 31, y: 37, size: 2, opacity: 0.25, color: '#9a86b4', sparkle: false },
    { x: 40, y: 14, size: 3, opacity: 0.35, color: '#b49bcf', sparkle: false },
    { x: 52, y: 32, size: 2, opacity: 0.4, color: '#b49bcf', sparkle: false },
    { x: 61, y: 7, size: 5, opacity: 0.4, color: '#b49bcf', sparkle: true },
    { x: 70, y: 21, size: 2, opacity: 0.3, color: '#9a86b4', sparkle: false },
    { x: 79, y: 36, size: 3, opacity: 0.45, color: '#c9a7ee', sparkle: false },
    { x: 87, y: 12, size: 2, opacity: 0.25, color: '#9a86b4', sparkle: false },
    { x: 94, y: 27, size: 8, opacity: 0.6, color: '#d8c4f2', sparkle: true },
  ];
  readonly menuOpen = signal(false);
  readonly fragmentMatchOptions: IsActiveMatchOptions = {
    paths: 'exact',
    queryParams: 'ignored',
    matrixParams: 'ignored',
    fragment: 'exact',
  };

  constructor() {
    inject(Router)
      .events.pipe(
        filter((event): event is NavigationEnd => event instanceof NavigationEnd),
        takeUntilDestroyed(),
      )
      .subscribe(() => this.showPromotion.set(this.readShowPromotion()));
  }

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

  private readShowPromotion(): boolean {
    let current = this.route.snapshot;
    while (current.firstChild) {
      current = current.firstChild;
    }
    return current.data['showPromotion'] === true;
  }
}
