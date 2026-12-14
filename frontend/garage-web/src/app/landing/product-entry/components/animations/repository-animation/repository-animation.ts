import { afterNextRender, Component, DestroyRef, ElementRef, inject } from '@angular/core';

@Component({
  selector: 'app-repository-animation',
  imports: [],
  templateUrl: './repository-animation.html',
  styleUrl: './repository-animation.scss',
})
export class RepositoryAnimation {
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly destroyRef = inject(DestroyRef);
  private frameId: number | null = null;
  private pointer: { x: number; y: number } | null = null;

  constructor() {
    afterNextRender(() => this.setupPointerTracking());
  }

  private setupPointerTracking(): void {
    if (
      typeof window.matchMedia !== 'function' ||
      !window.matchMedia('(hover: hover) and (pointer: fine)').matches ||
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    ) {
      return;
    }

    const element = this.host.nativeElement;
    const onPointerMove = (event: PointerEvent) => {
      this.pointer = { x: event.clientX, y: event.clientY };
      if (this.frameId === null) {
        this.frameId = window.requestAnimationFrame(() => this.updateGradients());
      }
    };
    const onPointerLeave = () => this.resetGradients();

    element.addEventListener('pointermove', onPointerMove);
    element.addEventListener('pointerleave', onPointerLeave);
    this.destroyRef.onDestroy(() => {
      element.removeEventListener('pointermove', onPointerMove);
      element.removeEventListener('pointerleave', onPointerLeave);
      if (this.frameId !== null) {
        window.cancelAnimationFrame(this.frameId);
      }
    });
  }

  private updateGradients(): void {
    this.frameId = null;
    const pointer = this.pointer;
    if (!pointer) {
      return;
    }

    for (const svg of this.host.nativeElement.querySelectorAll<SVGSVGElement>('.provider-logo')) {
      const matrix = svg.getScreenCTM();
      const gradient = svg.querySelector<SVGRadialGradientElement>('radialGradient');
      if (!matrix || !gradient) {
        continue;
      }

      const screenPoint = svg.createSVGPoint();
      screenPoint.x = pointer.x;
      screenPoint.y = pointer.y;
      const localPoint = screenPoint.matrixTransform(matrix.inverse());
      gradient.setAttribute('cx', String(localPoint.x));
      gradient.setAttribute('cy', String(localPoint.y));
    }
  }

  private resetGradients(): void {
    this.pointer = null;
    for (const gradient of this.host.nativeElement.querySelectorAll('radialGradient')) {
      gradient.setAttribute('cx', '-100');
      gradient.setAttribute('cy', '-100');
    }
  }
}
