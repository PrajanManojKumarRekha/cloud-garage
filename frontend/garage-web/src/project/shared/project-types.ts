export interface Project {
  id: string;
  name: string;
  description: string;
  repositoryUrl: string;
}

export type ProjectDraft = Omit<Project, 'id'>;
