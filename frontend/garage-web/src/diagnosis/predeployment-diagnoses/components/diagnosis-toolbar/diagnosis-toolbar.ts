import { Component, input, output } from '@angular/core';

import { DashboardComponent } from '../../diagnosis-dashboard.types';

export interface DiagnosisToolbarChange {
  key: keyof DiagnosisToolbarChangeValues;
  value: string;
}

export interface DiagnosisToolbarChangeValues {
  search: string;
  component: string;
  sort: string;
}

@Component({
  selector: 'app-diagnosis-toolbar',
  templateUrl: './diagnosis-toolbar.html',
  styleUrl: './diagnosis-toolbar.scss',
})
export class DiagnosisToolbar {
  readonly components = input<readonly DashboardComponent[]>([]);
  readonly changed = output<DiagnosisToolbarChange>();

  emitChange(event: Event, key: keyof DiagnosisToolbarChangeValues): void {
    const value = (event.target as HTMLInputElement | HTMLSelectElement).value;
    this.changed.emit({ key, value });
  }
}
