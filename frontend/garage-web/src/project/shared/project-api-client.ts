import { InjectionToken } from '@angular/core';

import { Project, ProjectDraft, ProjectPage } from './project-types';

export interface ProjectApiClient {
  createProject(draft: ProjectDraft): Promise<Project>;
  listProjects(page?: number, size?: number): Promise<ProjectPage>;
  getProjectById(id: string): Promise<Project>;
}

export const PROJECT_API_CLIENT = new InjectionToken<ProjectApiClient>('ProjectApiClient');
