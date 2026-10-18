import { Component, input } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';

export type SidebarIcon = 'grid' | 'pulse' | 'clock' | 'gear';

export interface SidebarLink {
  kind: 'link';
  label: string;
  link: unknown[] | string;
  /** Match only the exact URL, so a parent link is not active on its child pages. */
  exact?: boolean;
  icon?: SidebarIcon;
}

export interface SidebarDivider {
  kind: 'divider';
}

export type SidebarEntry = SidebarLink | SidebarDivider;

@Component({
  selector: 'app-sidebar',
  imports: [RouterLink, RouterLinkActive],
  templateUrl: './sidebar.html',
  styleUrl: './sidebar.scss',
})
export class Sidebar {
  readonly label = input.required<string>();
  readonly heading = input<string | null>(null);
  readonly entries = input.required<readonly SidebarEntry[]>();
}
