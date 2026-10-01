import { HttpErrorResponse } from '@angular/common/http';
import { TimeoutError } from 'rxjs';

import { toUserMessage } from './api-error-message';

describe('toUserMessage', () => {
  const fallback = 'We couldn’t load your projects. Please try again.';

  it('keeps the caller’s wording for ordinary server failures', () => {
    const error = new HttpErrorResponse({ status: 500 });

    expect(toUserMessage(error, fallback)).toBe(fallback);
  });

  it('explains an unreachable gateway rather than blaming the user’s request', () => {
    const error = new HttpErrorResponse({ status: 0 });

    expect(toUserMessage(error, fallback)).toContain('couldn’t reach Garage');
  });

  it('asks the user to sign in again when the session has expired', () => {
    const error = new HttpErrorResponse({ status: 401 });

    expect(toUserMessage(error, fallback)).toContain('sign in again');
  });

  it('asks the user to wait when rate limited', () => {
    const error = new HttpErrorResponse({ status: 429 });

    expect(toUserMessage(error, fallback)).toContain('wait a moment');
  });

  it('reports a timeout distinctly', () => {
    expect(toUserMessage(new TimeoutError(), fallback)).toContain('too long');
  });

  it('never leaks an internal error message', () => {
    expect(toUserMessage(new Error('Gateway unavailable at 10.0.0.4:8080'), fallback)).toBe(
      fallback,
    );
  });
});
