import { TestBed } from '@angular/core/testing';

import { AppNotice } from './app-notice';

describe('AppNotice', () => {
  function setup(): AppNotice {
    TestBed.configureTestingModule({});
    return TestBed.inject(AppNotice);
  }

  it('starts with nothing to show', () => {
    expect(setup().message()).toBeNull();
  });

  it('keeps the most recent message', () => {
    const notice = setup();

    notice.show('First problem');
    notice.show('Second problem');

    expect(notice.message()).toBe('Second problem');
  });

  it('clears the message when dismissed', () => {
    const notice = setup();
    notice.show('A problem');

    notice.dismiss();

    expect(notice.message()).toBeNull();
  });
});
