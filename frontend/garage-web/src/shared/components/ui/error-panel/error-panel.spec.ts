import { TestBed } from '@angular/core/testing';

import { ErrorPanel } from './error-panel';

describe('ErrorPanel', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ErrorPanel],
    }).compileComponents();
  });

  it('renders the message it is given', () => {
    const fixture = TestBed.createComponent(ErrorPanel);
    fixture.componentRef.setInput('message', 'We couldn’t load your projects.');
    fixture.detectChanges();

    const message = fixture.nativeElement.querySelector('.message');

    expect(message.textContent.trim()).toBe('We couldn’t load your projects.');
  });

  it('emits retried when the retry button is clicked', () => {
    const fixture = TestBed.createComponent(ErrorPanel);
    fixture.componentRef.setInput('message', 'Something went wrong.');
    fixture.detectChanges();
    const retried = vi.fn();
    fixture.componentInstance.retried.subscribe(retried);

    fixture.nativeElement.querySelector('.retry').click();

    expect(retried).toHaveBeenCalled();
  });

  it('hides the retry button when showRetry is false', () => {
    const fixture = TestBed.createComponent(ErrorPanel);
    fixture.componentRef.setInput('message', 'Something went wrong.');
    fixture.componentRef.setInput('showRetry', false);
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('.retry')).toBeNull();
  });
});
