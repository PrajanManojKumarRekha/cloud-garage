import { HttpClient } from '@angular/common/http';
import { inject, Injectable, InjectionToken } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { environment } from '../../environments/environment';

import { ProjectApiClient } from './project-api-client';
import { Project, ProjectDraft, ProjectPage } from './project-types';

// Injectable configuration lets tests verify both development and production behavior.
export const PROJECT_IDENTITY_CONFIG = new InjectionToken<{
  production: boolean;
  mockProjectOwnerId: string | null;
}>('Project identity configuration', { providedIn: 'root', factory: () => environment });

@Injectable({
  providedIn: 'root',
})
export class HttpProjectApiClient implements ProjectApiClient {
  private readonly http = inject(HttpClient);
  private readonly identity = inject(PROJECT_IDENTITY_CONFIG);

  // The base route for projects via the API gateway / backend service
  private readonly baseUrl = '/api/v1/projects';

  async createProject(draft: ProjectDraft): Promise<Project> {
    const ownerId = this.identity.mockProjectOwnerId;
    if (this.identity.production || !ownerId) {
      throw new Error('Project creation is unavailable until user identity is configured.');
    }
    return firstValueFrom(
      this.http.post<Project>(this.baseUrl, draft, { headers: { 'X-User-Id': ownerId } }),
    );
  }

  async listProjects(page = 0, size = 20): Promise<ProjectPage> {
    return firstValueFrom(
      this.http.get<ProjectPage>(this.baseUrl, {
        params: { page, size, sort: 'name,asc' },
      }),
    );
  }

  async getProjectById(id: string): Promise<Project> {
    return firstValueFrom(this.http.get<Project>(`${this.baseUrl}/${id}`));
  }
}
