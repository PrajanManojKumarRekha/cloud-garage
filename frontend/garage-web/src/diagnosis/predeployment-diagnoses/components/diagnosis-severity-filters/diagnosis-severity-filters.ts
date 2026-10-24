import { Component, input, output } from '@angular/core';

import { FindingSeverity } from '../../../../shared/data-access/diagnosis/diagnosis.types';

export type DiagnosisSeverityFilter = FindingSeverity | 'ALL';

@Component({
  selector: 'app-diagnosis-severity-filters',
  templateUrl: './diagnosis-severity-filters.html',
  styleUrl: './diagnosis-severity-filters.scss',
})
export class DiagnosisSeverityFilters {
  readonly counts = input.required<Readonly<Record<DiagnosisSeverityFilter, number>>>();
  readonly selected = input.required<DiagnosisSeverityFilter>();
  readonly selectedChange = output<DiagnosisSeverityFilter>();

  readonly filters: readonly DiagnosisSeverityFilter[] = [
    'ALL',
    'CRITICAL',
    'HIGH',
    'MEDIUM',
    'LOW',
  ];

  label(filter: DiagnosisSeverityFilter): string {
    return filter === 'ALL' ? 'All' : `${filter[0]}${filter.slice(1).toLowerCase()}`;
  }
}
