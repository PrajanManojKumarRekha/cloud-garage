import {
  Component,
  computed,
  DestroyRef,
  inject,
  input,
  viewChild,
  ViewEncapsulation,
} from '@angular/core';
import {
  EFLayoutDirection,
  EFLayoutMode,
  FCanvasComponent,
  FFlowModule,
  provideFLayout,
} from '@foblex/flow';
import { DagreLayoutEngine } from '@foblex/flow-dagre-layout';
import { ArchitectureGraph } from '../../../utils/architecture-graph.mapper';

const FIT_PADDING = { x: 32, y: 32 };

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
    const layout = inject(DagreLayoutEngine);
    // Dagre positions arrive after Foblex's first render, so fit again once they are applied.
    layout.setWriteback(() => this.fitToView());
    inject(DestroyRef).onDestroy(() => layout.setWriteback(null));
  }

  protected labelOf(id: string): string {
    return this.labels().get(id) ?? id;
  }

  protected fitToView(): void {
    this.canvas()?.fitToScreen(FIT_PADDING, false, false, 1);
  }
}
