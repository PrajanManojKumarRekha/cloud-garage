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

export interface ProjectDraft {
  name: string;
  description: string;
  architectureType: ArchitectureType;
}
