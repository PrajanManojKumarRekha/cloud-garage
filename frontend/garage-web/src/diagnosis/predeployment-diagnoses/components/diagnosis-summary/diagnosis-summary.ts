import { Component, input } from '@angular/core';

import { DashboardSummary } from '../../diagnosis-dashboard.types';

@Component({
  selector: 'app-diagnosis-summary',
  templateUrl: './diagnosis-summary.html',
  styleUrl: './diagnosis-summary.scss',
})
export class DiagnosisSummary {
  readonly summary = input.required<DashboardSummary>();
}
