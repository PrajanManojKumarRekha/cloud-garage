import { Component, DestroyRef, inject, signal } from '@angular/core';

interface Sparkle {
  readonly id: number;
  readonly x: number;
  readonly y: number;
  readonly size: number;
  readonly rotation: number;
}

const MAX_SPARKLES = 9;

@Component({
  selector: 'app-diagnosis-animation',
  imports: [],
  templateUrl: './diagnosis-animation.html',
  styleUrl: './diagnosis-animation.scss',
  host: {
    '(pointerenter)': 'onPointerEnter()',
    '(pointerleave)': 'onPointerLeave()',
  },
})
export class DiagnosisAnimation {
  private readonly destroyRef = inject(DestroyRef);
  private readonly motionAllowed = signal(false);
  private intervalId: number | null = null;
  private nextId = 0;
  private readonly expiryTimers = new Set<number>();

  protected readonly sparkles = signal<readonly Sparkle[]>([]);

  constructor() {
    this.setupMotionPreference();
    this.destroyRef.onDestroy(() => this.stopSpawning(true));
  }

  protected onPointerEnter(): void {
    if (!this.motionAllowed() || this.intervalId !== null) {
      return;
    }
    this.spawnSparkle();
    this.intervalId = window.setInterval(() => this.spawnSparkle(), 380);
  }

  protected onPointerLeave(): void {
    this.stopSpawning(true);
  }

  private setupMotionPreference(): void {
    if (typeof window.matchMedia !== 'function') {
      return;
    }

    const hoverQuery = window.matchMedia('(hover: hover) and (pointer: fine)');
    const reducedMotionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
    const updateMotionAllowed = () => {
      const allowed = hoverQuery.matches && !reducedMotionQuery.matches;
      this.motionAllowed.set(allowed);
      if (!allowed) {
        this.stopSpawning(true);
      }
    };

    updateMotionAllowed();
    hoverQuery.addEventListener('change', updateMotionAllowed);
    reducedMotionQuery.addEventListener('change', updateMotionAllowed);
    this.destroyRef.onDestroy(() => {
      hoverQuery.removeEventListener('change', updateMotionAllowed);
      reducedMotionQuery.removeEventListener('change', updateMotionAllowed);
    });
  }

  private spawnSparkle(): void {
    const sparkle: Sparkle = {
      id: this.nextId++,
      x: 12 + Math.random() * 76,
      y: 8 + Math.random() * 40,
      size: 10 + Math.random() * 10,
      rotation: -18 + Math.random() * 36,
    };
    this.sparkles.update((current) => [...current.slice(-(MAX_SPARKLES - 1)), sparkle]);

    const timer = window.setTimeout(() => {
      this.sparkles.update((current) => current.filter((item) => item.id !== sparkle.id));
      this.expiryTimers.delete(timer);
    }, 1400);
    this.expiryTimers.add(timer);
  }

  private stopSpawning(clearSparkles: boolean): void {
    if (this.intervalId !== null) {
      window.clearInterval(this.intervalId);
      this.intervalId = null;
    }
    for (const timer of this.expiryTimers) {
      window.clearTimeout(timer);
    }
    this.expiryTimers.clear();
    if (clearSparkles) {
      this.sparkles.set([]);
    }
  }
}
