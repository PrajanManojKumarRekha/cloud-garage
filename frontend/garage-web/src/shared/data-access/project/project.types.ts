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

// Context contract for GET /api/v1/projects/{id}/context, proposed in
// issues/project-dashboard-prd.md and pending backend confirmation (SCRUM-81 / SCRUM-96).

export const COMPONENT_TYPES = [
  'APPLICATION',
  'MODULE',
  'SERVICE',
  'FRONTEND',
  'GATEWAY',
  'WORKER',
  'DATABASE',
  'CACHE',
  'QUEUE',
  'EXTERNAL_SERVICE',
  'FUNCTION',
] as const;

export type ComponentType = (typeof COMPONENT_TYPES)[number];

export const RELATIONSHIP_TYPES = [
  'CALLS',
  'DEPENDS_ON',
  'READS_FROM',
  'WRITES_TO',
  'PUBLISHES_TO',
  'SUBSCRIBES_TO',
] as const;

export type RelationshipType = (typeof RELATIONSHIP_TYPES)[number];

export type RepositoryProvider = 'github' | 'gitlab' | 'bitbucket';

export type EnvironmentType = 'production' | 'staging' | 'development' | 'other';

export type CloudProvider = 'aws' | 'azure' | 'gcp' | 'on_prem' | 'other';

export type IntegrationType = 'source_control' | 'logs' | 'metrics' | 'traces' | 'cloud' | 'other';

export type IntegrationStatus = 'active' | 'inactive' | 'error';

export interface RepositoryDto {
  id: string;
  name: string;
  repositoryUrl: string;
  provider: RepositoryProvider;
  defaultBranch: string;
}

export interface ProjectComponentDto {
  id: string;
  repositoryId: string | null;
  name: string;
  componentType: ComponentType | string;
  description: string | null;
  technology: string | null;
  sourcePath: string | null;
}

/**
 * POST /api/v1/projects/{projectId}/components.
 * `repositoryId` links the component to a saved GitHub or Bitbucket repository.
 * The Project Service lower-cases `componentType`.
 */
export interface CreateProjectComponentRequest {
  repositoryId: string | null;
  name: string;
  componentType: string;
  description: string | null;
  technology: string | null;
  sourcePath: string | null;
}

/** POST /api/v1/projects/{projectId}/components/{componentId}/database-tables */
export interface CreateDatabaseTableRequest {
  tableName: string;
  schemaName: string | null;
  description: string | null;
  columns?: DatabaseColumnDto[];
  foreignKeys?: DatabaseForeignKeyDto[];
}

export interface ComponentRelationshipDto {
  id: string;
  sourceComponentId: string;
  targetComponentId: string;
  relationshipType: RelationshipType | string;
}

/** POST /api/v1/projects/{projectId}/component-relationships */
export interface CreateComponentRelationshipRequest {
  sourceComponentId: string;
  targetComponentId: string;
  relationshipType: RelationshipType;
}

export interface EnvironmentDto {
  id: string;
  name: string;
  environmentType: EnvironmentType;
  cloudProvider: CloudProvider | null;
}

export interface IntegrationDto {
  id: string;
  integrationType: IntegrationType;
  provider: string;
  externalResourceId: string | null;
  status: IntegrationStatus;
}

export interface DatabaseColumnDto {
  name: string;
  dataType: string;
  nullable: boolean;
  primaryKey: boolean;
}

export interface DatabaseForeignKeyDto {
  name: string | null;
  columns: string[];
  referencedSchema: string | null;
  referencedTable: string;
  referencedColumns: string[];
}

export interface DatabaseIndexDto {
  name: string;
  columns: string[];
  unique: boolean;
}

export interface DatabaseTableDto {
  id: string;
  databaseComponentId: string;
  tableName: string;
  schemaName: string | null;
  description: string | null;
  columns: DatabaseColumnDto[];
  foreignKeys: DatabaseForeignKeyDto[];
  indexes: DatabaseIndexDto[];
  /** ISO-8601 timestamp. */
  createdAt: string;
  /** ISO-8601 timestamp. */
  updatedAt: string;
}

export interface ProjectContextResponse {
  project: Project;
  repositories: RepositoryDto[];
  components: ProjectComponentDto[];
  relationships: ComponentRelationshipDto[];
  environments: EnvironmentDto[];
  integrations: IntegrationDto[];
  databaseMetadata: DatabaseTableDto[];
}
