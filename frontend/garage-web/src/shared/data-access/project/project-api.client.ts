import { HttpClient } from '@angular/common/http';
import { inject, Injectable, InjectionToken } from '@angular/core';
import { Observable, throwError } from 'rxjs';

import { environment } from '../../../environments/environment';

import { Project, ProjectContextResponse, ProjectDraft, ProjectPage } from './project.types';

// Injectable configuration lets tests verify both development and production behavior.
export const PROJECT_IDENTITY_CONFIG = new InjectionToken<{
  production: boolean;
  mockProjectOwnerId: string | null;
}>('Project identity configuration', { providedIn: 'root', factory: () => environment });

@Injectable({ providedIn: 'root' })
export class ProjectApiClient {
  private readonly http = inject(HttpClient);
  private readonly identity = inject(PROJECT_IDENTITY_CONFIG);

  // The base route for projects via the API gateway / backend service
  private readonly baseUrl = '/api/v1/projects';

  createProject(draft: ProjectDraft): Observable<Project> {
    const ownerId = this.identity.mockProjectOwnerId;
    if (this.identity.production || !ownerId) {
      return throwError(
        () => new Error('Project creation is unavailable until user identity is configured.'),
      );
    }
    return this.http.post<Project>(this.baseUrl, draft, { headers: { 'X-User-Id': ownerId } });
  }

  listProjects(page = 0, size = 20): Observable<ProjectPage> {
    return this.http.get<ProjectPage>(this.baseUrl, {
      params: { page, size, sort: 'name,asc' },
    });
  }

  getProjectById(id: string): Observable<Project> {
    return this.http.get<Project>(`${this.baseUrl}/${encodeURIComponent(id)}`);
  }

  getProjectContext(id: string): Observable<ProjectContextResponse> {
    return this.http.get<ProjectContextResponse>(
      `${this.baseUrl}/${encodeURIComponent(id)}/context`,
    );
  }
}
