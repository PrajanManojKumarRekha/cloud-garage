import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DiagnosisAnimation } from './diagnosis-animation';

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

describe('DiagnosisAnimation', () => {
  let fixture: ComponentFixture<DiagnosisAnimation>;
  let intervalCallback: (() => void) | undefined;

  beforeEach(() => {
    vi.stubGlobal('matchMedia', matchMedia);
    fixture = TestBed.createComponent(DiagnosisAnimation);
  });

  afterEach(() => {
    fixture.destroy();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it('renders a static sandbox and bounds hover sparkles to pointer presence', () => {
    fixture.detectChanges();
    const host: HTMLElement = fixture.nativeElement;

    expect(host.querySelector('.sandbox__outline')).not.toBeNull();
    expect(host.querySelector('.shovel')).not.toBeNull();
    expect(host.querySelectorAll('.static-sparkle')).toHaveLength(2);
    expect(host.querySelectorAll('.generated-sparkle')).toHaveLength(0);

    vi.spyOn(window, 'setInterval').mockImplementation((handler: TimerHandler) => {
      intervalCallback = handler as () => void;
      return 1;
    });
    vi.spyOn(window, 'clearInterval').mockImplementation(() => undefined);
    vi.spyOn(window, 'setTimeout').mockImplementation(() => 2);
    vi.spyOn(window, 'clearTimeout').mockImplementation(() => undefined);

    host.dispatchEvent(new Event('pointerenter'));
    fixture.detectChanges();
    expect(host.querySelectorAll('.generated-sparkle')).toHaveLength(1);

    intervalCallback?.();
    intervalCallback?.();
    fixture.detectChanges();
    expect(host.querySelectorAll('.generated-sparkle').length).toBeGreaterThan(1);
    expect(host.querySelectorAll('.generated-sparkle').length).toBeLessThanOrEqual(9);

    host.dispatchEvent(new Event('pointerleave'));
    fixture.detectChanges();
    expect(host.querySelectorAll('.generated-sparkle')).toHaveLength(0);
  });
});
