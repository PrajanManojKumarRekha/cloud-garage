import { DatePipe } from '@angular/common';
import { Component, input } from '@angular/core';

import { DiagnosisLatestRunViewModel } from '../../diagnosis-dashboard.types';

@Component({
  selector: 'app-diagnosis-latest-summary',
  imports: [DatePipe],
  templateUrl: './diagnosis-latest-summary.html',
  styleUrl: './diagnosis-latest-summary.scss',
})
export class DiagnosisLatestSummary {
  readonly run = input.required<DiagnosisLatestRunViewModel>();
}
