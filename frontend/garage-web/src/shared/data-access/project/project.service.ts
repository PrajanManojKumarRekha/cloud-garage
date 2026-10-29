import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { ProjectApiClient } from './project-api.client';
import { Project, ProjectContextResponse, ProjectDraft, ProjectPage } from './project.types';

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
}
