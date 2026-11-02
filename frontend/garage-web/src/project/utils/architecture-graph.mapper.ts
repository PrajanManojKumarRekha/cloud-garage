import {
  ComponentRelationshipDto,
  ComponentType,
  ProjectComponentDto,
  RelationshipType,
} from '../../shared/data-access/project/project.types';

export interface ArchitectureNode {
  id: string;
  label: string;
  /** `null` when the backend sent a value outside `ComponentType`. */
  type: ComponentType | null;
  typeLabel: string;
  fallback: boolean;
}

export interface ArchitectureEdge {
  id: string;
  source: string;
  target: string;
  label: string;
}

export interface ArchitectureGraph {
  nodes: ArchitectureNode[];
  edges: ArchitectureEdge[];
}

export const EMPTY_ARCHITECTURE_GRAPH: ArchitectureGraph = { nodes: [], edges: [] };

const COMPONENT_TYPE_LABELS: Record<ComponentType, string> = {
  APPLICATION: 'Application',
  MODULE: 'Module',
  SERVICE: 'Service',
  FRONTEND: 'Frontend',
  GATEWAY: 'Gateway',
  WORKER: 'Worker',
  DATABASE: 'Database',
  CACHE: 'Cache',
  QUEUE: 'Queue',
  EXTERNAL_SERVICE: 'External service',
  FUNCTION: 'Function',
};

type LegacyRelationshipType = 'http' | 'grpc' | 'depends_on' | 'publishes_to' | 'other';

const RELATIONSHIP_LABELS: Record<RelationshipType | LegacyRelationshipType, string> = {
  CALLS: 'Calls',
  DEPENDS_ON: 'Depends on',
  READS_FROM: 'Reads from',
  WRITES_TO: 'Writes to',
  PUBLISHES_TO: 'Publishes to',
  SUBSCRIBES_TO: 'Subscribes to',
  http: 'HTTP',
  grpc: 'gRPC',
  depends_on: 'Depends on',
  publishes_to: 'Publishes to',
  other: 'Other',
};

const FALLBACK_COMPONENT_LABEL = 'Component';
const FALLBACK_RELATIONSHIP_LABEL = 'Related to';

function humanize(value: string): string {
  const words = value.trim().replace(/[_-]+/g, ' ').toLowerCase();
  return words ? words[0].toUpperCase() + words.slice(1) : '';
}

function isKnown<T extends string>(labels: Record<T, string>, value: unknown): value is T {
  return typeof value === 'string' && Object.hasOwn(labels, value);
}

function toNode(component: ProjectComponentDto): ArchitectureNode {
  const rawType: unknown = component.componentType;
  if (isKnown(COMPONENT_TYPE_LABELS, rawType)) {
    return {
      id: component.id,
      label: component.name,
      type: rawType,
      typeLabel: COMPONENT_TYPE_LABELS[rawType],
      fallback: false,
    };
  }
  return {
    id: component.id,
    label: component.name,
    type: null,
    typeLabel: (typeof rawType === 'string' && humanize(rawType)) || FALLBACK_COMPONENT_LABEL,
    fallback: true,
  };
}

function relationshipLabel(type: unknown): string {
  if (isKnown(RELATIONSHIP_LABELS, type)) return RELATIONSHIP_LABELS[type];
  return (typeof type === 'string' && humanize(type)) || FALLBACK_RELATIONSHIP_LABEL;
}

export function mapArchitectureGraph(
  components: readonly ProjectComponentDto[],
  relationships: readonly ComponentRelationshipDto[],
): ArchitectureGraph {
  const nodes = new Map<string, ArchitectureNode>();
  for (const component of components) {
    if (!nodes.has(component.id)) nodes.set(component.id, toNode(component));
  }

  const edges = relationships
    .filter(
      (relationship) =>
        nodes.has(relationship.sourceComponentId) && nodes.has(relationship.targetComponentId),
    )
    .map((relationship): ArchitectureEdge => ({
      id: relationship.id,
      source: relationship.sourceComponentId,
      target: relationship.targetComponentId,
      label: relationshipLabel(relationship.relationshipType),
    }));

  return { nodes: [...nodes.values()], edges };
}
