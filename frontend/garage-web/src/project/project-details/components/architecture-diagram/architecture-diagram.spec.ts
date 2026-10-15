import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ArchitectureGraph } from '../../../utils/architecture-graph.mapper';
import { ArchitectureDiagram } from './architecture-diagram';

const graph: ArchitectureGraph = {
  nodes: [
    { id: 'web', label: 'storefront', type: 'FRONTEND', typeLabel: 'Frontend', fallback: false },
    { id: 'api', label: 'orders-api', type: 'SERVICE', typeLabel: 'Service', fallback: false },
    { id: 'old', label: 'legacy-job', type: null, typeLabel: 'Batch', fallback: true },
  ],
  edges: [{ id: 'r1', source: 'web', target: 'api', label: 'HTTP' }],
};

// jsdom has no ResizeObserver; Foblex uses it to measure nodes. Layout itself is not unit-tested.
class NoopResizeObserver {
  observe(): void {}
  unobserve(): void {}
  disconnect(): void {}
}

describe('ArchitectureDiagram', () => {
  let fixture: ComponentFixture<ArchitectureDiagram>;
  let host: HTMLElement;

  async function render(value: ArchitectureGraph): Promise<void> {
    fixture.componentRef.setInput('graph', value);
    await fixture.whenStable();
  }

  beforeEach(() => {
    vi.stubGlobal('ResizeObserver', NoopResizeObserver);
    fixture = TestBed.createComponent(ArchitectureDiagram);
    host = fixture.nativeElement;
  });

  afterEach(() => {
    fixture.destroy();
    vi.unstubAllGlobals();
  });

  it('shows the empty state instead of a canvas when there are no components', async () => {
    await render({ nodes: [], edges: [] });

    expect(host.textContent).toContain('No components defined for this project yet.');
    expect(host.querySelector('f-flow')).toBeNull();
  });

  it('renders a node for each component with its name and type label', async () => {
    await render(graph);

    const nodes = [...host.querySelectorAll<HTMLElement>('.architecture-node')];
    expect(nodes.map((node) => node.querySelector('.architecture-node-name')?.textContent)).toEqual(
      ['storefront', 'orders-api', 'legacy-job'],
    );
    expect(nodes.map((node) => node.dataset['type'])).toEqual(['FRONTEND', 'SERVICE', 'fallback']);
    expect(nodes[2].classList).toContain('fallback');
  });

  it('renders each relationship as a labelled connection between the two components', async () => {
    await render(graph);

    const connections = host.querySelectorAll('f-connection');
    expect(connections).toHaveLength(1);
    expect(connections[0].querySelector('.architecture-edge-label')?.textContent).toBe('HTTP');
    expect(host.querySelector('[data-f-node-id="web"] .source')).not.toBeNull();
    expect(host.querySelector('[data-f-node-id="api"] .target')).not.toBeNull();
  });

  it('describes the diagram for screen readers', async () => {
    await render(graph);

    const description = host.querySelector('.visually-hidden')?.textContent ?? '';
    expect(description).toContain('System architecture: 3 components, 1 relationship.');
    expect(description).toContain('storefront to orders-api: HTTP');
    expect(host.querySelector('.architecture-diagram-viewport')?.getAttribute('aria-hidden')).toBe(
      'true',
    );
  });
});
