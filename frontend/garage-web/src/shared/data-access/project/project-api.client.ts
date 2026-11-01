import { HttpClient } from '@angular/common/http';
import { inject, Injectable, InjectionToken } from '@angular/core';
import { Observable, throwError } from 'rxjs';

import { environment } from '../../../environments/environment';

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
    return this.withOwnerHeader(
      'Project creation is unavailable until user identity is configured.',
      (ownerId) =>
        this.http.post<Project>(this.baseUrl, draft, { headers: { 'X-User-Id': ownerId } }),
    );
  }

  updateProject(projectId: string, draft: ProjectDraft): Observable<Project> {
    return this.withOwnerHeader(
      'Project editing is unavailable until user identity is configured.',
      (ownerId) =>
        this.http.patch<Project>(`${this.baseUrl}/${encodeURIComponent(projectId)}`, draft, {
          headers: { 'X-User-Id': ownerId },
        }),
    );
  }

  private withOwnerHeader<T>(
    unavailableMessage: string,
    request: (ownerId: string) => Observable<T>,
  ): Observable<T> {
    const ownerId = this.identity.mockProjectOwnerId;
    if (this.identity.production || !ownerId) {
      return throwError(() => new Error(unavailableMessage));
    }
    return request(ownerId);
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
    return this.withOwnerHeader(
      'Component creation is unavailable until user identity is configured.',
      (ownerId) =>
        this.http.post<ProjectComponentDto>(
          `${this.baseUrl}/${encodeURIComponent(projectId)}/components`,
          request,
          { headers: { 'X-User-Id': ownerId } },
        ),
    );
  }

  createDatabaseTable(
    projectId: string,
    componentId: string,
    request: CreateDatabaseTableRequest,
  ): Observable<DatabaseTableDto> {
    return this.withOwnerHeader(
      'Database table creation is unavailable until user identity is configured.',
      (ownerId) =>
        this.http.post<DatabaseTableDto>(
          `${this.baseUrl}/${encodeURIComponent(projectId)}/components/${encodeURIComponent(componentId)}/database-tables`,
          request,
          { headers: { 'X-User-Id': ownerId } },
        ),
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
