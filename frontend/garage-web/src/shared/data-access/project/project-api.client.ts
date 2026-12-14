import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import {
  ComponentRelationshipDto,
  CreateComponentRelationshipRequest,
  CreateDatabaseTableRequest,
  CreateProjectComponentRequest,
  DatabaseTableDto,
  Project,
  ProjectComponentDto,
  ProjectContextResponse,
  ProjectDraft,
  ProjectPage,
} from './project.types';

@Injectable({ providedIn: 'root' })
export class ProjectApiClient {
  private readonly http = inject(HttpClient);

  // Relative URL so the Auth0 interceptor can attach the bearer token. The gateway
  // validates that token and injects X-User-Id; this client does not set that header.
  private readonly baseUrl = '/api/v1/projects';

  createProject(draft: ProjectDraft): Observable<Project> {
    return this.http.post<Project>(this.baseUrl, draft);
  }

  updateProject(projectId: string, draft: ProjectDraft): Observable<Project> {
    return this.http.patch<Project>(`${this.baseUrl}/${encodeURIComponent(projectId)}`, draft);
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

  createComponent(
    projectId: string,
    request: CreateProjectComponentRequest,
  ): Observable<ProjectComponentDto> {
    return this.http.post<ProjectComponentDto>(
      `${this.baseUrl}/${encodeURIComponent(projectId)}/components`,
      request,
    );
  }

  createDatabaseTable(
    projectId: string,
    componentId: string,
    request: CreateDatabaseTableRequest,
  ): Observable<DatabaseTableDto> {
    return this.http.post<DatabaseTableDto>(
      `${this.baseUrl}/${encodeURIComponent(projectId)}/components/${encodeURIComponent(componentId)}/database-tables`,
      request,
    );
  }

  createComponentRelationship(
    projectId: string,
    request: CreateComponentRelationshipRequest,
  ): Observable<ComponentRelationshipDto> {
    return this.http.post<ComponentRelationshipDto>(
      `${this.baseUrl}/${encodeURIComponent(projectId)}/component-relationships`,
      request,
    );
  }

  deleteComponentRelationship(projectId: string, relationshipId: string): Observable<void> {
    return this.http.delete<void>(
      `${this.baseUrl}/${encodeURIComponent(projectId)}/component-relationships/${encodeURIComponent(relationshipId)}`,
    );
  }
}
