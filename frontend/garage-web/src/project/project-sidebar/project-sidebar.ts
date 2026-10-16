import { Component, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute } from '@angular/router';
import { map } from 'rxjs';

import { Sidebar, SidebarEntry } from '../../shared/components/ui/sidebar/sidebar';

@Component({
  selector: 'app-project-sidebar',
  imports: [Sidebar],
  template: `<app-sidebar label="Project navigation" [entries]="entries()" />`,
})
export class ProjectSidebar {
  private readonly projectId = toSignal(
    inject(ActivatedRoute).paramMap.pipe(map((params) => params.get('projectId') ?? '')),
    { initialValue: '' },
  );

  protected readonly entries = computed<SidebarEntry[]>(() => {
    const base = ['/projects', this.projectId()];
    return [
      { kind: 'link', label: 'Overview', link: base, exact: true, icon: 'grid' },
      {
        kind: 'link',
        label: 'Predeployment',
        link: [...base, 'diagnoses'],
        icon: 'pulse',
      },
      { kind: 'divider' },
      { kind: 'link', label: 'Settings', link: [...base, 'settings'], icon: 'gear' },
    ];
  });
}
