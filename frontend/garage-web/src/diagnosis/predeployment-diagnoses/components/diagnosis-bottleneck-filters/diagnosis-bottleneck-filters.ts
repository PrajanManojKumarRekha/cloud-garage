import { Component, input, output } from '@angular/core';

import { DashboardBottleneckCount } from '../../diagnosis-dashboard.types';

@Component({
  selector: 'app-diagnosis-bottleneck-filters',
  templateUrl: './diagnosis-bottleneck-filters.html',
  styleUrl: './diagnosis-bottleneck-filters.scss',
})
export class DiagnosisBottleneckFilters {
  readonly bottlenecks = input.required<readonly DashboardBottleneckCount[]>();
  readonly total = input.required<number>();
  /** The selected bottleneck type; '' means all of them. */
  readonly selected = input.required<string>();
  readonly selectedChange = output<string>();
}
