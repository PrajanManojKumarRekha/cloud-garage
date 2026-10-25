import { Component, input } from '@angular/core';

import { DiagnosisAnalyzedComponentViewModel } from '../../diagnosis-dashboard.types';

@Component({
  selector: 'app-diagnosis-components-analyzed',
  templateUrl: './diagnosis-components-analyzed.html',
  styleUrl: './diagnosis-components-analyzed.scss',
})
export class DiagnosisComponentsAnalyzed {
  readonly components = input.required<DiagnosisAnalyzedComponentViewModel[]>();
}
