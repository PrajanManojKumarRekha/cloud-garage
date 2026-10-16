import {
  Component,
  computed,
  DestroyRef,
  inject,
  input,
  signal,
  viewChild,
  ViewEncapsulation,
} from '@angular/core';
import {
  EFLayoutDirection,
  EFLayoutMode,
  FCanvasComponent,
  FFlowModule,
  IFLayoutWritebackPayload,
  provideFLayout,
} from '@foblex/flow';
import { DagreLayoutEngine } from '@foblex/flow-dagre-layout';
import { ArchitectureGraph } from '../../../utils/architecture-graph.mapper';

const FIT_PADDING = { x: 32, y: 32 };
const ORIGIN = { x: 0, y: 0 };

@Component({
  selector: 'app-architecture-diagram',
  imports: [FFlowModule],
  templateUrl: './architecture-diagram.html',
  styleUrl: './architecture-diagram.scss',
  // Foblex renders its own elements (paths, markers, labels), which only unscoped styles can reach.
  encapsulation: ViewEncapsulation.None,
  providers: [
    provideFLayout(DagreLayoutEngine, {
      mode: EFLayoutMode.AUTO,
      options: { direction: EFLayoutDirection.LEFT_RIGHT, nodeGap: 32, layerGap: 120 },
    }),
  ],
})
export class ArchitectureDiagram {
  readonly graph = input.required<ArchitectureGraph>();

  private readonly canvas = viewChild(FCanvasComponent);
  private readonly layout = inject(DagreLayoutEngine);
  private readonly positions = signal<ReadonlyMap<string, { x: number; y: number }>>(new Map());
  private readonly labels = computed(
    () => new Map(this.graph().nodes.map((node) => [node.id, node.label])),
  );

  protected readonly summary = computed(() => {
    const { nodes, edges } = this.graph();
    return `System architecture: ${nodes.length} component${nodes.length === 1 ? '' : 's'}, ${
      edges.length
    } relationship${edges.length === 1 ? '' : 's'}.`;
  });

  constructor() {
    this.layout.setWriteback((payload) => this.applyLayout(payload));
    inject(DestroyRef).onDestroy(() => this.layout.setWriteback(null));
  }

  protected onFullRendered(): void {
    if (this.positions().size === this.graph().nodes.length) {
      this.canvas()?.fitToScreen(FIT_PADDING, false);
    }
  }

  protected positionOf(id: string): { x: number; y: number } {
    return this.positions().get(id) ?? ORIGIN;
  }

  protected labelOf(id: string): string {
    return this.labels().get(id) ?? id;
  }

  private applyLayout(payload: IFLayoutWritebackPayload): void {
    const known = new Set(this.graph().nodes.map((node) => node.id));
    const next = new Map<string, { x: number; y: number }>();
    for (const node of payload.nodes) {
      if (known.has(node.id)) {
        next.set(node.id, { x: node.position.x, y: node.position.y });
      }
    }
    this.positions.set(next);
  }
}
