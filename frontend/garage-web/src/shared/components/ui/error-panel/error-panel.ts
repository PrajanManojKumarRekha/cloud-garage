import { Component, input, output } from '@angular/core';

@Component({
  selector: 'app-error-panel',
  templateUrl: './error-panel.html',
  styleUrl: './error-panel.scss',
})
export class ErrorPanel {
  readonly message = input.required<string>();
  readonly retryLabel = input('Try again');
  readonly showRetry = input(true);
  readonly retried = output<void>();
}
