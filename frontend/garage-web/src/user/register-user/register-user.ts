import { Component } from '@angular/core';

import { PageHeader } from '../../shared/components/ui/page-header/page-header';

@Component({
  selector: 'app-register-user-page',
  imports: [PageHeader],
  template: `
    <app-page-header
      title="Create your account"
      description="User registration will be connected here when authentication is configured."
    />
  `,
})
export class RegisterUserPage {}
