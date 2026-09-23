import { InjectionToken } from '@angular/core';

import { Project, ProjectDraft } from './project-types';

export interface ProjectApiClient {
    createProject(draft: ProjectDraft): Promise<Project>;
    getProjectById(id: string): Promise<Project>;
}

export const PROJECT_API_CLIENT = new InjectionToken<ProjectApiClient>('ProjectApiClient');