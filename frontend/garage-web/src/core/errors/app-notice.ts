import { Injectable, signal } from '@angular/core';

/**
 * A single app-wide message for problems that have no page of their own to
 * live on — an uncaught error, or a route that failed to load.
 */
@Injectable({ providedIn: 'root' })
export class AppNotice {
  private readonly current = signal<string | null>(null);
  readonly message = this.current.asReadonly();

  show(message: string): void {
    this.current.set(message);
  }

  dismiss(): void {
    this.current.set(null);
  }
}
