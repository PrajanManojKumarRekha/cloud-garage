import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { retry, throwError, timeout, timer } from 'rxjs';

const REQUEST_TIMEOUT_MS = 15_000;

export const httpFailureInterceptor: HttpInterceptorFn = (request, next) =>
  next(request).pipe(
    timeout(REQUEST_TIMEOUT_MS),
    retry({
      count: 1,
      delay: (error) =>
        // The gateway already retries idempotent 5xx reads twice, so retrying
        // them here too would multiply one click into many requests. Only a
        // failure that never reached the gateway is worth another attempt.
        error instanceof HttpErrorResponse && error.status === 0
          ? timer(500)
          : throwError(() => error),
    }),
  );
