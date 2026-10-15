import {
  COMPONENT_TYPES,
  ComponentRelationshipDto,
  ComponentType,
  ProjectComponentDto,
} from '../../shared/data-access/project/project.types';
import { mapArchitectureGraph } from './architecture-graph.mapper';

function component(id: string, componentType: string = 'SERVICE'): ProjectComponentDto {
  return {
    id,
    repositoryId: null,
    name: `${id} name`,
    componentType: componentType as ComponentType,
    description: null,
    technology: null,
    sourcePath: null,
  };
}

function relationship(
  id: string,
  source: string,
  target: string,
  relationshipType: string = 'http',
): ComponentRelationshipDto {
  return {
    id,
    sourceComponentId: source,
    targetComponentId: target,
    relationshipType: relationshipType as ComponentRelationshipDto['relationshipType'],
  };
}

describe('mapArchitectureGraph', () => {
  it('returns an empty graph for an empty context', () => {
    expect(mapArchitectureGraph([], [])).toEqual({ nodes: [], edges: [] });
  });

  it('gives each of the 11 component types a distinct label without the fallback style', () => {
    const { nodes } = mapArchitectureGraph(
      COMPONENT_TYPES.map((type) => component(type, type)),
      [],
    );

    expect(nodes.map((node) => node.type)).toEqual([...COMPONENT_TYPES]);
    expect(nodes.every((node) => !node.fallback)).toBe(true);
    expect(new Set(nodes.map((node) => node.typeLabel)).size).toBe(COMPONENT_TYPES.length);
    expect(nodes.find((node) => node.id === 'EXTERNAL_SERVICE')).toEqual({
      id: 'EXTERNAL_SERVICE',
      label: 'EXTERNAL_SERVICE name',
      type: 'EXTERNAL_SERVICE',
      typeLabel: 'External service',
      fallback: false,
    });
  });

  it.each([
    ['service', 'Service'],
    ['message_broker', 'Message broker'],
    ['', 'Component'],
  ])('marks the unknown type %j as a fallback labelled %j', (rawType, typeLabel) => {
    const [node] = mapArchitectureGraph([component('legacy', rawType)], []).nodes;
    expect(node).toEqual({
      id: 'legacy',
      label: 'legacy name',
      type: null,
      typeLabel,
      fallback: true,
    });
  });

  it('maps relationships to directed edges with humanized labels', () => {
    const { edges } = mapArchitectureGraph(
      [component('web'), component('api'), component('db')],
      [
        relationship('r1', 'web', 'api', 'http'),
        relationship('r2', 'api', 'db', 'grpc'),
        relationship('r3', 'api', 'db', 'depends_on'),
        relationship('r4', 'web', 'db', 'publishes_to'),
        relationship('r5', 'web', 'db', 'other'),
        relationship('r6', 'web', 'db', 'reads_from'),
        relationship('r7', 'web', 'db', ''),
      ],
    );

    expect(edges[0]).toEqual({ id: 'r1', source: 'web', target: 'api', label: 'HTTP' });
    expect(edges.map((edge) => edge.label)).toEqual([
      'HTTP',
      'gRPC',
      'Depends on',
      'Publishes to',
      'Other',
      'Reads from',
      'Related to',
    ]);
  });

  it('skips relationships whose endpoints are missing', () => {
    const { nodes, edges } = mapArchitectureGraph(
      [component('web'), component('api')],
      [
        relationship('kept', 'web', 'api'),
        relationship('no-source', 'gone', 'api'),
        relationship('no-target', 'web', 'gone'),
      ],
    );

    expect(nodes).toHaveLength(2);
    expect(edges.map((edge) => edge.id)).toEqual(['kept']);
  });

  it('keeps the first component when ids repeat', () => {
    const { nodes } = mapArchitectureGraph(
      [component('api', 'SERVICE'), component('api', 'DATABASE')],
      [],
    );
    expect(nodes).toEqual([expect.objectContaining({ id: 'api', type: 'SERVICE' })]);
  });
});
