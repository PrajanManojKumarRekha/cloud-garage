import { Component, input } from '@angular/core';

import { DiagnosisRecentRunViewModel } from '../../diagnosis-dashboard.types';

@Component({
  selector: 'app-diagnosis-recent-runs',
  templateUrl: './diagnosis-recent-runs.html',
  styleUrl: './diagnosis-recent-runs.scss',
})
export class DiagnosisRecentRuns {
  readonly runs = input.required<DiagnosisRecentRunViewModel[]>();

  statusLabel(status: DiagnosisRecentRunViewModel['status']): string {
    return status === 'COMPLETED' ? 'Complete' : status === 'FAILED' ? 'Failed' : 'In progress';
  }
}
