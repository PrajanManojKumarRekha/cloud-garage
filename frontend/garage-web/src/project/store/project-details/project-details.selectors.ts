import { createSelector } from '@ngrx/store';
import {
  COMPONENT_TYPES,
  ComponentRelationshipDto,
  ComponentType,
  DatabaseTableDto,
  Project,
  ProjectComponentDto,
  RepositoryDto,
} from '../../../shared/data-access/project/project.types';
import {
  ArchitectureGraph,
  EMPTY_ARCHITECTURE_GRAPH,
  mapArchitectureGraph,
} from '../../utils/architecture-graph.mapper';
import { projectDetailsFeature } from './project-details.reducer';

export interface RepositorySummary {
  primary: RepositoryDto | null;
  additionalCount: number;
}

export interface ArchitectureCounts {
  components: number;
  relationships: number;
}

export interface OutgoingRelationship {
  id: string;
  relationshipType: ComponentRelationshipDto['relationshipType'];
  /** `null` when the target is not among the loaded project components. */
  target: ProjectComponentDto | null;
}

const selectDetails = projectDetailsFeature.selectDetails;

export const selectProject = createSelector(
  selectDetails,
  (details): Project | null => details?.project ?? null,
);

export const selectProjectComponents = createSelector(
  selectDetails,
  (details): ProjectComponentDto[] => details?.components ?? [],
);

export const selectProjectDatabaseTables = createSelector(
  selectDetails,
  (details): DatabaseTableDto[] => details?.databaseMetadata ?? [],
);

export const selectDatabaseComponents = createSelector(selectProjectComponents, (components) =>
  components.filter((component) => isDatabaseComponentType(component.componentType)),
);

export const selectProjectRelationships = createSelector(
  selectDetails,
  (details): ComponentRelationshipDto[] => details?.relationships ?? [],
);

/** Outgoing relationships keyed by source component ID, with the target component resolved. */
export const selectOutgoingRelationshipsByComponent = createSelector(
  selectProjectRelationships,
  selectProjectComponents,
  (relationships, components): Record<string, OutgoingRelationship[]> => {
    const componentsById = new Map(components.map((component) => [component.id, component]));
    const bySource: Record<string, OutgoingRelationship[]> = {};
    for (const relationship of relationships) {
      (bySource[relationship.sourceComponentId] ??= []).push({
        id: relationship.id,
        relationshipType: relationship.relationshipType,
        target: componentsById.get(relationship.targetComponentId) ?? null,
      });
    }
    return bySource;
  },
);

export const selectArchitectureGraph = createSelector(
  selectDetails,
  (details): ArchitectureGraph =>
    details
      ? mapArchitectureGraph(details.components, details.relationships)
      : EMPTY_ARCHITECTURE_GRAPH,
);

export const selectProjectRepositories = createSelector(
  selectDetails,
  (details): RepositoryDto[] => details?.repositories ?? [],
);

export const selectRepositorySummary = createSelector(
  selectDetails,
  (details): RepositorySummary | null =>
    details && {
      primary: details.repositories[0] ?? null,
      additionalCount: Math.max(0, details.repositories.length - 1),
    },
);

export const selectArchitectureCounts = createSelector(
  selectDetails,
  (details): ArchitectureCounts | null =>
    details && {
      components: details.components.length,
      relationships: details.relationships.length,
    },
);

export const selectComponentAddStatus = projectDetailsFeature.selectComponentAddStatus;
export const selectComponentAddError = projectDetailsFeature.selectComponentAddError;
export const selectDatabaseTableAddStatus = projectDetailsFeature.selectDatabaseTableAddStatus;
export const selectDatabaseTableAddError = projectDetailsFeature.selectDatabaseTableAddError;
export const selectRelationshipAddStatus = projectDetailsFeature.selectRelationshipAddStatus;
export const selectRelationshipAddError = projectDetailsFeature.selectRelationshipAddError;
export const selectRelationshipDeletingIds = projectDetailsFeature.selectRelationshipDeletingIds;
export const selectRelationshipDeleteError = projectDetailsFeature.selectRelationshipDeleteError;

function isDatabaseComponentType(type: ProjectComponentDto['componentType']): boolean {
  if (typeof type !== 'string') return false;
  const normalized = type.toUpperCase().replace(/-/g, '_');
  return normalized === 'DATABASE' || type.toLowerCase() === 'database';
}

export function isKnownComponentType(value: unknown): value is ComponentType {
  return typeof value === 'string' && COMPONENT_TYPES.includes(value as ComponentType);
}
