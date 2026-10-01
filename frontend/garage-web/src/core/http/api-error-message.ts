import { HttpErrorResponse } from '@angular/common/http';

/**
 * Turns a failed request into something worth showing a user.
 *
 * Only the cases where generic advice would be wrong are mapped here; everything
 * else keeps the caller's own wording, which knows what the user was trying to do.
 */
export function toUserMessage(
  error: unknown,
  fallback = 'Something went wrong. Please try again.',
): string {
  if (error instanceof Error && error.name === 'TimeoutError') {
    return 'That took too long to respond. Please try again.';
  }

  if (!(error instanceof HttpErrorResponse)) {
    return fallback;
  }

  switch (error.status) {
    // The browser never reached the gateway: offline, DNS, or nothing listening.
    case 0:
      return 'We couldn’t reach Garage. Check your connection, then try again.';
    case 401:
      return 'Your session has expired. Please sign in again.';
    case 403:
      return 'You don’t have permission to do that.';
    case 429:
      return 'Too many requests. Please wait a moment, then try again.';
    default:
      return fallback;
  }
}
