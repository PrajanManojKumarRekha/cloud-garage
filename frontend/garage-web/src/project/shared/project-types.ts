export type ArchitectureType = 'monolith' | 'microservices' | 'serverless' | 'hybrid' | 'unknown';

export interface Project {
  id: string;
  name: string;
  description: string;
  architectureType: ArchitectureType;
}

export interface ProjectPage {
  content: Project[];
  page: number;
  size: number;
  totalElements: number;
  totalPages: number;
  last: boolean;
}

// Existing form input; SCRUM-7 will align creation with the new backend contract.
export interface ProjectDraft {
  name: string;
  description: string;
  repositoryUrl: string;
}
