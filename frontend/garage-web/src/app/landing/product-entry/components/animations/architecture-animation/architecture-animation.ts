import {
  afterNextRender,
  Component,
  computed,
  DestroyRef,
  ElementRef,
  inject,
  signal,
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

interface ArchitectureNode {
  readonly id: string;
  readonly label: string;
  readonly type: string;
}

interface ArchitectureEdge {
  readonly id: string;
  readonly source: string;
  readonly target: string;
}

const FIT_PADDING = { x: 6, y: 6 };
const ORIGIN = { x: 0, y: 0 };
const NODE_SIZE = { width: 116, height: 50 };
const FALLBACK_POSITIONS = new Map([
  ['web', { x: 0, y: 50 }],
  ['gateway', { x: 140, y: 50 }],
  ['orders', { x: 280, y: 10 }],
  ['payments', { x: 280, y: 100 }],
  ['database', { x: 430, y: 50 }],
]);
const NODES: readonly ArchitectureNode[] = [
  { id: 'web', label: 'Web app', type: 'Frontend' },
  { id: 'gateway', label: 'API gateway', type: 'Gateway' },
  { id: 'orders', label: 'Orders', type: 'Service' },
  { id: 'payments', label: 'Payments', type: 'Service' },
  { id: 'database', label: 'Data store', type: 'Database' },
];
const EDGES: readonly ArchitectureEdge[] = [
  { id: 'web-gateway', source: 'web', target: 'gateway' },
  { id: 'gateway-orders', source: 'gateway', target: 'orders' },
  { id: 'gateway-payments', source: 'gateway', target: 'payments' },
  { id: 'orders-database', source: 'orders', target: 'database' },
  { id: 'payments-database', source: 'payments', target: 'database' },
];

@Component({
  selector: 'app-architecture-animation',
  imports: [FFlowModule],
  templateUrl: './architecture-animation.html',
  styleUrl: './architecture-animation.scss',
  encapsulation: ViewEncapsulation.None,
  providers: [
    provideFLayout(DagreLayoutEngine, {
      mode: EFLayoutMode.MANUAL,
      options: { direction: EFLayoutDirection.LEFT_RIGHT, nodeGap: 24, layerGap: 80 },
    }),
  ],
  host: {
    '[class.rays-active]': 'raysActive()',
    '(pointerenter)': 'onPointerEnter()',
    '(pointerleave)': 'onPointerLeave()',
  },
})
export class ArchitectureAnimation {
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly destroyRef = inject(DestroyRef);
  private readonly canvas = viewChild(FCanvasComponent);
  private readonly layout = inject(DagreLayoutEngine);
  private readonly positions =
    signal<ReadonlyMap<string, { x: number; y: number }>>(FALLBACK_POSITIONS);
  private readonly isHovered = signal(false);
  private readonly isVisible = signal(false);
  private readonly motionAllowed = signal(false);

  protected readonly nodes = NODES;
  protected readonly edges = EDGES;
  protected readonly raysActive = computed(
    () => this.isHovered() && this.isVisible() && this.motionAllowed(),
  );

  constructor() {
    afterNextRender(() => {
      this.setupAnimationConditions();
      void this.calculateLayout();
    });
  }

  protected onPointerEnter(): void {
    this.isHovered.set(true);
  }

  protected onPointerLeave(): void {
    this.isHovered.set(false);
  }

  protected onFullRendered(): void {
    if (this.positions().size === this.nodes.length) {
      this.canvas()?.fitToScreen(FIT_PADDING, false);
    }
    this.installRayPaths();
  }

  protected positionOf(id: string): { x: number; y: number } {
    return this.positions().get(id) ?? ORIGIN;
  }

  private setupAnimationConditions(): void {
    if (typeof window.matchMedia !== 'function') {
      return;
    }

    const hoverQuery = window.matchMedia('(hover: hover) and (pointer: fine)');
    const reducedMotionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
    const updateMotionAllowed = () =>
      this.motionAllowed.set(hoverQuery.matches && !reducedMotionQuery.matches);

    updateMotionAllowed();
    hoverQuery.addEventListener('change', updateMotionAllowed);
    reducedMotionQuery.addEventListener('change', updateMotionAllowed);
    this.destroyRef.onDestroy(() => {
      hoverQuery.removeEventListener('change', updateMotionAllowed);
      reducedMotionQuery.removeEventListener('change', updateMotionAllowed);
    });

    if (typeof IntersectionObserver === 'undefined') {
      this.isVisible.set(true);
      return;
    }

    const observer = new IntersectionObserver(
      ([entry]) => this.isVisible.set(entry?.isIntersecting ?? false),
      { threshold: 0.1 },
    );
    observer.observe(this.host.nativeElement);
    this.destroyRef.onDestroy(() => observer.disconnect());
  }

  private async calculateLayout(): Promise<void> {
    try {
      const result = await this.layout.calculate(
        this.nodes.map((node) => ({ id: node.id, position: ORIGIN, size: NODE_SIZE })),
        this.edges.map((edge) => ({
          id: edge.id,
          source: edge.source,
          target: edge.target,
        })),
      );
      this.positions.set(
        new Map(result.nodes.map((node) => [node.id, { x: node.position.x, y: node.position.y }])),
      );
    } catch {
      // The deterministic fallback keeps the illustration useful if layout is unavailable.
    }
  }

  private installRayPaths(): void {
    this.host.nativeElement
      .querySelectorAll('.entry-architecture__ray-path')
      .forEach((path) => path.remove());

    for (const path of this.host.nativeElement.querySelectorAll<SVGPathElement>(
      '.entry-architecture__edge .f-connection-path',
    )) {
      const ray = path.cloneNode(true) as SVGPathElement;
      ray.classList.add('entry-architecture__ray-path');
      ray.setAttribute('aria-hidden', 'true');
      path.parentNode?.appendChild(ray);
    }
  }
}
