import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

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

  getProjectContext(id: string): Observable<ProjectContextResponse> {
    return this.api.getProjectContext(id);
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
