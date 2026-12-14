import { inject, Injectable } from '@angular/core';
import { catchError, forkJoin, map, Observable, of } from 'rxjs';

import { IntegrationApiClient } from '../integration/integration-api.client';
import { ProjectApiClient } from './project-api.client';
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
export class ProjectService {
  private readonly api = inject(ProjectApiClient);
  private readonly integrations = inject(IntegrationApiClient);

  createProject(draft: ProjectDraft): Observable<Project> {
    return this.api.createProject(draft);
  }

  updateProject(projectId: string, draft: ProjectDraft): Observable<Project> {
    return this.api.updateProject(projectId, draft);
  }

  listProjects(page = 0): Observable<ProjectPage> {
    return this.api.listProjects(page);
  }

  getProjectById(id: string): Observable<Project> {
    return this.api.getProjectById(id);
  }

  /**
   * Project Service no longer knows linked repositories (SCRUM-115), so they come from Repository
   * Integration Service. If that call fails the project still loads, just without repositories.
   */
  getProjectContext(id: string): Observable<ProjectContextResponse> {
    return forkJoin({
      context: this.api.getProjectContext(id),
      repositories: this.integrations.listRepositories(id).pipe(catchError(() => of([]))),
    }).pipe(map(({ context, repositories }) => ({ ...context, repositories })));
  }

  createComponent(
    projectId: string,
    request: CreateProjectComponentRequest,
  ): Observable<ProjectComponentDto> {
    return this.api.createComponent(projectId, request);
  }

  createDatabaseTable(
    projectId: string,
    componentId: string,
    request: CreateDatabaseTableRequest,
  ): Observable<DatabaseTableDto> {
    return this.api.createDatabaseTable(projectId, componentId, request);
  }

  createComponentRelationship(
    projectId: string,
    request: CreateComponentRelationshipRequest,
  ): Observable<ComponentRelationshipDto> {
    return this.api.createComponentRelationship(projectId, request);
  }

  deleteComponentRelationship(projectId: string, relationshipId: string): Observable<void> {
    return this.api.deleteComponentRelationship(projectId, relationshipId);
  }
}
