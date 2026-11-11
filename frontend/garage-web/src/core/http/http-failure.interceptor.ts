import { HttpContextToken, HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { retry, throwError, timeout, timer } from 'rxjs';

// Requests with longer server-side work can opt in without slowing ordinary reads.
export const REQUEST_TIMEOUT_MS = new HttpContextToken<number>(() => 15_000);
export const RETRY_NETWORK_FAILURE = new HttpContextToken<boolean>(() => true);

export const httpFailureInterceptor: HttpInterceptorFn = (request, next) =>
  next(request).pipe(
    timeout(request.context.get(REQUEST_TIMEOUT_MS)),
    retry({
      count: 1,
      delay: (error) =>
        // The gateway already retries idempotent 5xx reads twice, so retrying
        // them here too would multiply one click into many requests. Only a
        // failure that never reached the gateway is worth another attempt.
        request.context.get(RETRY_NETWORK_FAILURE) &&
        error instanceof HttpErrorResponse &&
        error.status === 0
          ? timer(500)
          : throwError(() => error),
    }),
  );
