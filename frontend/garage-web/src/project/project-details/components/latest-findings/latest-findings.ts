import { TitleCasePipe } from '@angular/common';
import { Component, input } from '@angular/core';

import { LatestFindingSummary } from '../../project-details.types';

@Component({
  selector: 'app-latest-findings',
  imports: [TitleCasePipe],
  templateUrl: './latest-findings.html',
  styleUrl: './latest-findings.scss',
})
export class LatestFindings {
  readonly findings = input.required<LatestFindingSummary[]>();

  relativeTime(createdAt: string, now = new Date()): string {
    const createdDate = new Date(createdAt);
    if (Number.isNaN(createdDate.getTime())) {
      return 'Unknown date';
    }

    const elapsedDays = Math.floor(
      Math.max(0, now.getTime() - createdDate.getTime()) / 86_400_000,
    );

    if (elapsedDays === 0) {
      return 'today';
    }

    return elapsedDays === 1 ? '1 day ago' : `${elapsedDays} days ago`;
  }
}
