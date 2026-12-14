import { TestBed } from '@angular/core/testing';

import { AppNotice } from './app-notice';
import { GlobalErrorHandler } from './global-error-handler';

describe('GlobalErrorHandler', () => {
  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [GlobalErrorHandler] });
    vi.spyOn(console, 'error').mockImplementation(() => {});
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('shows a safe notice rather than the raw error', () => {
    const handler = TestBed.inject(GlobalErrorHandler);
    const notice = TestBed.inject(AppNotice);

    handler.handleError(new Error('Cannot read properties of undefined (reading "id")'));

    expect(notice.message()).toBe(
      'Something went wrong. Please reload the page if the problem continues.',
    );
  });

  it('keeps the real error in the console for developers', () => {
    const handler = TestBed.inject(GlobalErrorHandler);
    const error = new Error('boom');

    handler.handleError(error);

    expect(console.error).toHaveBeenCalledWith(error);
  });
});
