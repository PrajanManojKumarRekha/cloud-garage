import { Component, inject } from '@angular/core';

import { AppNotice } from '../../../../core/errors/app-notice';

@Component({
  selector: 'app-notice-banner',
  templateUrl: './notice-banner.html',
  styleUrl: './notice-banner.scss',
})
export class NoticeBanner {
  private readonly notice = inject(AppNotice);
  protected readonly message = this.notice.message;

  protected dismiss(): void {
    this.notice.dismiss();
  }
}
