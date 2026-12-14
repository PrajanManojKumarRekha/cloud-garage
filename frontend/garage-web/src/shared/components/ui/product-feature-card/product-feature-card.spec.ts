import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';

import { ProductFeatureCard } from './product-feature-card';

@Component({
  imports: [ProductFeatureCard],
  template: `
    <app-product-feature-card title="Feature title" description="Feature description">
      <div featureVisual data-testid="projected-visual">Visual</div>
    </app-product-feature-card>
  `,
})
class FeatureCardHost {}

describe('ProductFeatureCard', () => {
  it('renders its signal inputs and projected visual content', async () => {
    const fixture = TestBed.createComponent(FeatureCardHost);
    await fixture.whenStable();

    const host: HTMLElement = fixture.nativeElement;
    expect(host.querySelector('h3')?.textContent).toBe('Feature title');
    expect(host.querySelector('.feature-card__content p')?.textContent).toBe('Feature description');
    expect(
      host.querySelector('.feature-card__visual [data-testid="projected-visual"]'),
    ).not.toBeNull();
  });
});
