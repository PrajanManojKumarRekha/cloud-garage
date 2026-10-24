import { Component, input } from '@angular/core';

import { DiagnosisFindingViewModel } from '../../diagnosis-dashboard.types';
import { DiagnosisFindingCard } from '../diagnosis-finding-card/diagnosis-finding-card';

@Component({
  selector: 'app-diagnosis-findings-list',
  imports: [DiagnosisFindingCard],
  templateUrl: './diagnosis-findings-list.html',
  styleUrl: './diagnosis-findings-list.scss',
})
export class DiagnosisFindingsList {
  readonly findings = input.required<DiagnosisFindingViewModel[]>();
}
