import { TestBed } from '@angular/core/testing';

import { AppNotice } from '../../../../core/errors/app-notice';
import { NoticeBanner } from './notice-banner';

describe('NoticeBanner', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({ imports: [NoticeBanner] }).compileComponents();
  });

  it('renders nothing when there is no notice', () => {
    const fixture = TestBed.createComponent(NoticeBanner);
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('.notice')).toBeNull();
  });

  it('announces a notice and clears it when dismissed', () => {
    const notice = TestBed.inject(AppNotice);
    const fixture = TestBed.createComponent(NoticeBanner);
    notice.show('Something went wrong.');
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('[role="alert"]')?.textContent).toContain(
      'Something went wrong.',
    );

    fixture.nativeElement.querySelector('button').click();
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('.notice')).toBeNull();
  });
});
