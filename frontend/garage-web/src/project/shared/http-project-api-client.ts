import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { ProjectApiClient } from './project-api-client';
import { Project, ProjectDraft, ProjectPage } from './project-types';

@Injectable({
  providedIn: 'root',
})
export class HttpProjectApiClient implements ProjectApiClient {
  private readonly http = inject(HttpClient);

  // The base route for projects via the API gateway / backend service
  private readonly baseUrl = '/api/v1/projects';

  async createProject(draft: ProjectDraft): Promise<Project> {
    return firstValueFrom(this.http.post<Project>(this.baseUrl, draft));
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
