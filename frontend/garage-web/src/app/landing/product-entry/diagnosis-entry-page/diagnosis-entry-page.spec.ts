import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { DiagnosisEntryPage } from './diagnosis-entry-page';

class NoopResizeObserver {
  observe(): void {}
  unobserve(): void {}
  disconnect(): void {}
}

describe('DiagnosisEntryPage', () => {
  beforeEach(() => {
    vi.stubGlobal('ResizeObserver', NoopResizeObserver);
    TestBed.configureTestingModule({ providers: [provideRouter([])] });
  });

  afterEach(() => vi.unstubAllGlobals());

  it('renders the product message, project CTA, and three informational feature cards', async () => {
    const fixture = TestBed.createComponent(DiagnosisEntryPage);
    await fixture.whenStable();
    const host: HTMLElement = fixture.nativeElement;

    expect(host.querySelectorAll('h1')).toHaveLength(1);
    expect(host.querySelector('h1')?.textContent).toContain('Bottlenecks found');
    expect(host.querySelector<HTMLAnchorElement>('.primary-action')?.getAttribute('href')).toBe(
      '/projects',
    );
    expect(host.querySelectorAll('app-product-feature-card')).toHaveLength(3);
    expect(
      host.querySelectorAll('app-product-feature-card a, app-product-feature-card button'),
    ).toHaveLength(0);
    expect(
      [...host.querySelectorAll('app-product-feature-card h3')].map((heading) =>
        heading.textContent?.trim(),
      ),
    ).toEqual(['Map Your Architecture', 'Connect Your Repositories', 'Diagnose and Prioritize']);
  });
});
