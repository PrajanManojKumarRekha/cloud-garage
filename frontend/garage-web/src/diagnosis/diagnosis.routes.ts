import { Routes } from '@angular/router';
import { provideEffects } from '@ngrx/effects';
import { provideState } from '@ngrx/store';

import { DiagnosisHistoryEffects } from './store/diagnosis-history/diagnosis-history.effects';
import { diagnosisHistoryFeature } from './store/diagnosis-history/diagnosis-history.reducer';

export const DIAGNOSIS_ROUTES: Routes = [
  {
    path: '',
    pathMatch: 'full',
    title: 'Predeployment diagnoses | Garage',
    loadComponent: () =>
      import('./predeployment-diagnoses/predeployment-diagnoses').then(
        (component) => component.PredeploymentDiagnosesPage,
      ),
  },
  {
    path: 'history',
    title: 'Diagnosis history | Garage',
    providers: [provideState(diagnosisHistoryFeature), provideEffects(DiagnosisHistoryEffects)],
    loadComponent: () =>
      import('./diagnosis-history/diagnosis-history').then(
        (component) => component.DiagnosisHistoryPage,
      ),
  },
];
