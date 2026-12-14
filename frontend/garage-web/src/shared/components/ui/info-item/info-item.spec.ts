import { ComponentRef } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';

import { InfoItem, InfoItemState } from './info-item';

describe('InfoItem', () => {
  let fixture: ComponentFixture<InfoItem>;
  let ref: ComponentRef<InfoItem>;

  beforeEach(() => {
    TestBed.configureTestingModule({ imports: [InfoItem] });
    fixture = TestBed.createComponent(InfoItem);
    ref = fixture.componentRef;
    ref.setInput('label', 'Repository');
  });

  function render(inputs: {
    state?: InfoItemState;
    value?: string | null;
    caption?: string | null;
  }) {
    for (const [name, value] of Object.entries(inputs)) {
      ref.setInput(name, value);
    }
    fixture.detectChanges();
    return fixture.nativeElement as HTMLElement;
  }

  it('shows the label, value and caption when ready', () => {
    const element = render({ value: 'payments-api', caption: 'GitHub · main' });
    expect(element.querySelector('.label')?.textContent).toBe('Repository');
    expect(element.querySelector('.value')?.textContent).toBe('payments-api');
    expect(element.querySelector('.caption')?.textContent).toBe('GitHub · main');
    expect(element.querySelector('.info-item')?.getAttribute('aria-busy')).toBe('false');
  });

  it('omits the caption when none is provided', () => {
    const element = render({ value: 'Monolith' });
    expect(element.querySelector('.caption')).toBeNull();
  });

  it('announces loading and shows skeletons instead of stale values', () => {
    const element = render({ state: 'loading', value: 'stale' });
    expect(element.querySelector('[role="status"]')?.textContent).toContain('Loading Repository');
    expect(element.querySelectorAll('.skeleton')).toHaveLength(2);
    expect(element.querySelector('.value')).toBeNull();
    expect(element.querySelector('.info-item')?.getAttribute('aria-busy')).toBe('true');
  });

  it('states plainly when information is unavailable', () => {
    const element = render({ state: 'unavailable', caption: 'Available once connected.' });
    expect(element.querySelector('.value')?.textContent).toBe('Not available');
    expect(element.querySelector('.caption')?.textContent).toBe('Available once connected.');
  });

  it('shows an error caption when loading failed', () => {
    const element = render({ state: 'error' });
    expect(element.querySelector('.value')?.textContent).toBe('Unavailable');
    expect(element.querySelector('.caption.error')?.textContent).toContain('couldn’t load');
  });
});
