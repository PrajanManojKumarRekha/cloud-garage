import { DatePipe } from '@angular/common';
import { Component, input, signal } from '@angular/core';

import { DashboardRecommendation } from '../../diagnosis-dashboard.types';

@Component({
  selector: 'app-diagnosis-finding-card',
  imports: [DatePipe],
  templateUrl: './diagnosis-finding-card.html',
  styleUrl: './diagnosis-finding-card.scss',
})
export class DiagnosisFindingCard {
  readonly finding = input.required<DashboardRecommendation>();
  readonly expanded = signal(false);

  toggle(): void {
    this.expanded.update((value) => !value);
  }
}
