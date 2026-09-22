import { Component, inject } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';

import { PageHeader } from '../../shared/components/ui/page-header/page-header';

@Component({
  selector: 'app-project-details-page',
  imports: [PageHeader, RouterLink],
  template: `
    <app-page-header
      title="Project details"
      description="Diagnosis results and project configuration will live here."
    />
    <section class="card">
      <p>Project ID</p>
      <strong>{{ projectId }}</strong>
      <a routerLink="/projects/new">Create another project</a>
    </section>
  `,
  styles: `
    .card {
      background: var(--color-surface);
      border: 1px solid var(--color-border);
      border-radius: 1rem;
      display: grid;
      gap: 0.5rem;
      max-width: 42rem;
      padding: 2rem;
    }
    p {
      color: var(--color-text-muted);
      margin: 0;
    }
    a {
      color: var(--color-primary-strong);
      margin-top: 1rem;
    }
  `,
})
export class ProjectDetailsPage {
  private readonly route = inject(ActivatedRoute);

  protected readonly projectId = this.route.snapshot.paramMap.get('projectId') ?? 'Unknown';
}
