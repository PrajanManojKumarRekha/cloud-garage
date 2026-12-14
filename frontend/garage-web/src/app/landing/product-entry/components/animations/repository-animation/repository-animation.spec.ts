import { ComponentFixture, TestBed } from '@angular/core/testing';

import { RepositoryAnimation } from './repository-animation';

function matchMedia(query: string): MediaQueryList {
  return {
    matches: query.includes('hover: hover'),
    media: query,
    onchange: null,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    addListener: vi.fn(),
    removeListener: vi.fn(),
    dispatchEvent: vi.fn(),
  };
}

describe('RepositoryAnimation', () => {
  let fixture: ComponentFixture<RepositoryAnimation>;
  let queuedFrame: FrameRequestCallback | undefined;

  beforeEach(() => {
    vi.stubGlobal('matchMedia', matchMedia);
    vi.stubGlobal(
      'requestAnimationFrame',
      vi.fn((callback: FrameRequestCallback) => {
        queuedFrame = callback;
        return 1;
      }),
    );
    vi.stubGlobal('cancelAnimationFrame', vi.fn());
    fixture = TestBed.createComponent(RepositoryAnimation);
  });

  afterEach(() => {
    fixture.destroy();
    vi.unstubAllGlobals();
  });

  it('renders code behind three layered provider logos with user-space gradients', async () => {
    await fixture.whenStable();
    const host: HTMLElement = fixture.nativeElement;

    expect(host.querySelector('pre.repository-code code')?.textContent).toContain(
      'diagnose(edge, metrics)',
    );
    expect(host.querySelectorAll('.code-line')).toHaveLength(9);
    expect(host.querySelectorAll('.provider-tile')).toHaveLength(3);
    expect(host.querySelectorAll('svg.provider-logo')).toHaveLength(3);
    expect(
      [...host.querySelectorAll('radialGradient')].every(
        (gradient) => gradient.getAttribute('gradientUnits') === 'userSpaceOnUse',
      ),
    ).toBe(true);
    expect(
      [...host.querySelectorAll('svg.provider-logo path')].every((path) =>
        path.getAttribute('fill')?.startsWith('url(#'),
      ),
    ).toBe(true);
  });

  it('moves each logo gradient in its own SVG coordinate system', async () => {
    await fixture.whenStable();
    const host: HTMLElement = fixture.nativeElement;

    for (const svg of host.querySelectorAll<SVGSVGElement>('svg.provider-logo')) {
      Object.defineProperty(svg, 'getScreenCTM', {
        value: () => ({ inverse: () => ({}) }),
      });
      Object.defineProperty(svg, 'createSVGPoint', {
        value: () => ({
          x: 0,
          y: 0,
          matrixTransform: () => ({ x: 11, y: 13 }),
        }),
      });
    }

    host.dispatchEvent(new MouseEvent('pointermove', { clientX: 80, clientY: 60 }));
    queuedFrame?.(0);

    for (const gradient of host.querySelectorAll('radialGradient')) {
      expect(gradient.getAttribute('cx')).toBe('11');
      expect(gradient.getAttribute('cy')).toBe('13');
    }

    host.dispatchEvent(new Event('pointerleave'));
    for (const gradient of host.querySelectorAll('radialGradient')) {
      expect(gradient.getAttribute('cx')).toBe('-100');
      expect(gradient.getAttribute('cy')).toBe('-100');
    }
  });
});
