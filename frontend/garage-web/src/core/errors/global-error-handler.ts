import { ErrorHandler, inject, Injectable } from '@angular/core';

import { AppNotice } from './app-notice';

const USER_MESSAGE = 'Something went wrong. Please reload the page if the problem continues.';

@Injectable()
export class GlobalErrorHandler implements ErrorHandler {
  private readonly notice = inject(AppNotice);

  handleError(error: unknown): void {
    // The real error stays in the console for developers; the user gets a safe
    // summary, never a stack trace or an internal message.
    console.error(error);
    this.notice.show(USER_MESSAGE);
  }
}
