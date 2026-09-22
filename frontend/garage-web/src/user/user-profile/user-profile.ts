import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

import { PageHeader } from '../../shared/components/ui/page-header/page-header';

@Component({
  selector: 'app-user-profile-page',
  imports: [PageHeader, RouterLink],
  template: `
    <app-page-header
      title="Your profile"
      description="Account details and connected services will appear here."
    />
    <a routerLink="/user/preferences">Open preferences</a>
  `,
  styles: `
    a {
      color: var(--color-primary-strong);
    }
  `,
})
export class UserProfilePage {}
