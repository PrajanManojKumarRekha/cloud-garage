import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { Landing } from './landing';

describe('Landing', () => {
  it('advertises bottleneck diagnoses and links the product card to its entry page', async () => {
    TestBed.configureTestingModule({ providers: [provideRouter([])] });
    const fixture = TestBed.createComponent(Landing);
    await fixture.whenStable();

    const host: HTMLElement = fixture.nativeElement;
    const productCard = host.querySelector<HTMLAnchorElement>('.diagnosis-product-feature');

    expect(productCard?.textContent).toContain('Bottleneck Diagnoses');
    expect(productCard?.textContent).toContain('before they reach customers');
    expect(productCard?.getAttribute('href')).toBe('/entry-diagnosis');
    expect(
      productCard?.querySelector<HTMLImageElement>('.product-art img')?.getAttribute('src'),
    ).toBe('accents/bottleneck-orbit-v2.png');
    expect(host.querySelectorAll('.feature-grid > .feature')).toHaveLength(1);
    expect(host.textContent).not.toContain('Planned');
    expect(host.textContent).not.toContain('Project workspace');
    expect(host.textContent).not.toContain('Bottleneck diagnosis Planned');
  });
});
