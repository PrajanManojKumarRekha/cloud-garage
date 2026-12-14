import { Component, input } from '@angular/core';
import { RouterLink } from '@angular/router';

import { DashboardRecommendation } from '../../../../diagnosis/predeployment-diagnoses/diagnosis-dashboard.types';

export type LatestFindingsStatus = 'loading' | 'ready' | 'error';

@Component({
  selector: 'app-latest-findings',
  imports: [RouterLink],
  templateUrl: './latest-findings.html',
  styleUrl: './latest-findings.scss',
})
export class LatestFindings {
  readonly findings = input.required<readonly DashboardRecommendation[]>();
  readonly status = input<LatestFindingsStatus>('ready');
  readonly projectId = input.required<string>();

  relativeTime(createdAt: string, now = new Date()): string {
    const createdDate = new Date(createdAt);
    if (Number.isNaN(createdDate.getTime())) {
      return 'Unknown date';
    }

    const elapsedDays = Math.floor(Math.max(0, now.getTime() - createdDate.getTime()) / 86_400_000);

    if (elapsedDays === 0) {
      return 'today';
    }

    return elapsedDays === 1 ? '1 day ago' : `${elapsedDays} days ago`;
  }
}
