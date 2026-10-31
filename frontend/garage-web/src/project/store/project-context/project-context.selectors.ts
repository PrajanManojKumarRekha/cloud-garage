import { createSelector } from '@ngrx/store';
import { DatabaseTableDto, RepositoryDto } from '../../../shared/data-access/project/project.types';
import {
  ArchitectureGraph,
  EMPTY_ARCHITECTURE_GRAPH,
  mapArchitectureGraph,
} from '../../utils/architecture-graph.mapper';
import { projectContextFeature } from './project-context.reducer';

export interface RepositorySummary {
  primary: RepositoryDto | null;
  additionalCount: number;
}

export interface ArchitectureCounts {
  components: number;
  relationships: number;
}

export const selectRepositorySummary = createSelector(
  projectContextFeature.selectContext,
  (context): RepositorySummary | null =>
    context && {
      primary: context.repositories[0] ?? null,
      additionalCount: Math.max(0, context.repositories.length - 1),
    },
);

export const selectArchitectureGraph = createSelector(
  projectContextFeature.selectContext,
  (context): ArchitectureGraph =>
    context
      ? mapArchitectureGraph(context.components, context.relationships)
      : EMPTY_ARCHITECTURE_GRAPH,
);

export const selectProjectComponents = createSelector(
  projectContextFeature.selectContext,
  (context) => context?.components ?? [],
);

export const selectProjectDatabaseTables = createSelector(
  projectContextFeature.selectContext,
  (context): DatabaseTableDto[] => context?.databaseMetadata ?? [],
);

export const selectArchitectureCounts = createSelector(
  projectContextFeature.selectContext,
  (context): ArchitectureCounts | null =>
    context && {
      components: context.components.length,
      relationships: context.relationships.length,
    },
);

export const selectProjectRepositories = createSelector(
  projectContextFeature.selectContext,
  (context): RepositoryDto[] => context?.repositories ?? [],
);
