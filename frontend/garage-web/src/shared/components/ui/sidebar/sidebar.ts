import { Component, inject, input } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { NavigationEnd, Router, RouterLink } from '@angular/router';
import { filter, map, startWith } from 'rxjs';

export type SidebarIcon = 'grid' | 'pulse' | 'gear';

export interface SidebarLink {
  kind: 'link';
  label: string;
  link: unknown[] | string;
  /** Match only the exact URL, so a parent link is not active on its child pages. */
  exact?: boolean;
  /** Match this route for active styling while keeping `link` as the navigation destination. */
  activeLink?: string;
  icon?: SidebarIcon;
}

export interface SidebarDivider {
  kind: 'divider';
}

export type SidebarEntry = SidebarLink | SidebarDivider;

@Component({
  selector: 'app-sidebar',
  imports: [RouterLink],
  templateUrl: './sidebar.html',
  styleUrl: './sidebar.scss',
})
export class Sidebar {
  private readonly router = inject(Router);
  private readonly navigationUrl = toSignal(
    this.router.events.pipe(
      filter((event): event is NavigationEnd => event instanceof NavigationEnd),
      map((event) => event.urlAfterRedirects),
      startWith(this.router.url),
    ),
    { initialValue: this.router.url },
  );

  readonly label = input.required<string>();
  readonly heading = input<string | null>(null);
  readonly entries = input.required<readonly SidebarEntry[]>();

  protected isActive(entry: SidebarLink): boolean {
    // Keep active styling reactive when the shell and its sidebar are reused across routes.
    this.navigationUrl();
    const activeLink = entry.activeLink ?? entry.link;
    const urlTree =
      typeof activeLink === 'string'
        ? this.router.parseUrl(activeLink)
        : this.router.createUrlTree(activeLink);
    return this.router.isActive(urlTree, entry.exact ?? false);
  }
}
