import { Component } from '@angular/core';

import { PageHeader } from '../../shared/components/ui/page-header/page-header';

@Component({
  selector: 'app-user-preferences-page',
  imports: [PageHeader],
  template: `
    <app-page-header
      title="Preferences"
      description="Notification, appearance, and diagnosis defaults will be managed here."
    />
  `,
})
export class UserPreferencesPage {}
