import { ComponentFixture, TestBed } from '@angular/core/testing';

import { ArchitectureAnimation } from './architecture-animation';

class NoopResizeObserver {
  observe(): void {}
  unobserve(): void {}
  disconnect(): void {}
}

class ControllableIntersectionObserver {
  static instance: ControllableIntersectionObserver;

  constructor(private readonly callback: IntersectionObserverCallback) {
    ControllableIntersectionObserver.instance = this;
  }

  observe(): void {}
  unobserve(): void {}
  disconnect(): void {}

  setVisible(isIntersecting: boolean): void {
    this.callback(
      [{ isIntersecting } as IntersectionObserverEntry],
      this as unknown as IntersectionObserver,
    );
  }
}

let hoverDevice = true;
let reducedMotion = false;

function matchMedia(query: string): MediaQueryList {
  return {
    matches: query.includes('prefers-reduced-motion') ? reducedMotion : hoverDevice,
    media: query,
    onchange: null,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    addListener: vi.fn(),
    removeListener: vi.fn(),
    dispatchEvent: vi.fn(),
  };
}

describe('ArchitectureAnimation', () => {
  let fixture: ComponentFixture<ArchitectureAnimation>;

  beforeEach(() => {
    hoverDevice = true;
    reducedMotion = false;
    vi.stubGlobal('ResizeObserver', NoopResizeObserver);
    vi.stubGlobal('IntersectionObserver', ControllableIntersectionObserver);
    vi.stubGlobal('matchMedia', matchMedia);
    fixture = TestBed.createComponent(ArchitectureAnimation);
  });

  afterEach(() => {
    fixture.destroy();
    vi.unstubAllGlobals();
  });

  it('renders a read-only Dagre/Foblex graph', async () => {
    await fixture.whenStable();
    const host: HTMLElement = fixture.nativeElement;

    expect(host.querySelectorAll('.entry-architecture__node')).toHaveLength(5);
    expect(host.querySelectorAll('.entry-architecture__edge')).toHaveLength(5);
    expect(host.querySelector('f-flow')?.hasAttribute('fDraggable')).toBe(false);
    expect(
      [...host.querySelectorAll('.entry-architecture__node')].every(
        (node) => node.getAttribute('ng-reflect-f-node-dragging-disabled') !== 'false',
      ),
    ).toBe(true);
  });

  it('runs rays only while hovered and visible on a hover-capable device', async () => {
    await fixture.whenStable();
    const host: HTMLElement = fixture.nativeElement;
    const observer = ControllableIntersectionObserver.instance;

    host.dispatchEvent(new Event('pointerenter'));
    await fixture.whenStable();
    expect(host.classList).not.toContain('rays-active');

    observer.setVisible(true);
    await fixture.whenStable();
    expect(host.classList).toContain('rays-active');

    host.dispatchEvent(new Event('pointerleave'));
    await fixture.whenStable();
    expect(host.classList).not.toContain('rays-active');

    observer.setVisible(false);
    host.dispatchEvent(new Event('pointerenter'));
    await fixture.whenStable();
    expect(host.classList).not.toContain('rays-active');
  });

  it.each([
    ['a touch-only device', false, false],
    ['reduced motion', true, true],
  ])('keeps rays static for %s', async (_scenario, canHover, prefersReducedMotion) => {
    hoverDevice = canHover;
    reducedMotion = prefersReducedMotion;
    await fixture.whenStable();
    const host: HTMLElement = fixture.nativeElement;

    ControllableIntersectionObserver.instance.setVisible(true);
    host.dispatchEvent(new Event('pointerenter'));
    await fixture.whenStable();

    expect(host.classList).not.toContain('rays-active');
  });
});
