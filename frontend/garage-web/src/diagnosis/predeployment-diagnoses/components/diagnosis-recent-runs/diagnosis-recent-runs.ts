import { DatePipe } from '@angular/common';
import { Component, input } from '@angular/core';
import { RouterLink } from '@angular/router';

import { DashboardRecentRun } from '../../diagnosis-dashboard.types';

@Component({
  selector: 'app-diagnosis-recent-runs',
  imports: [DatePipe, RouterLink],
  templateUrl: './diagnosis-recent-runs.html',
  styleUrl: './diagnosis-recent-runs.scss',
})
export class DiagnosisRecentRuns {
  readonly runs = input.required<readonly DashboardRecentRun[]>();
  readonly projectId = input.required<string>();

  statusLabel(status: DashboardRecentRun['status']): string {
    return status === 'COMPLETED' ? 'Complete' : status === 'FAILED' ? 'Failed' : 'In progress';
  }
}
