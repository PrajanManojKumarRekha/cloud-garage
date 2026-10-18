import { Routes } from '@angular/router';
import { provideEffects } from '@ngrx/effects';
import { provideState } from '@ngrx/store';

import { environment } from '../environments/environment';
import { DiagnosisApiClient } from '../shared/data-access/diagnosis/diagnosis-api.client';
import { DiagnosisService } from '../shared/data-access/diagnosis/diagnosis.service';
import { FakeDiagnosisApiClient } from '../shared/data-access/diagnosis/fake-diagnosis-api.client';
import { DiagnosisHistoryEffects } from './store/diagnosis-history/diagnosis-history.effects';
import { diagnosisHistoryFeature } from './store/diagnosis-history/diagnosis-history.reducer';

// Until the Diagnosis Service ships its history endpoint, development builds read sample data.
// DiagnosisService is provided again here so it receives the fake client, not the root one.
const diagnosisDataProviders = environment.production
  ? []
  : [DiagnosisService, { provide: DiagnosisApiClient, useClass: FakeDiagnosisApiClient }];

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
    providers: [
      ...diagnosisDataProviders,
      provideState(diagnosisHistoryFeature),
      provideEffects(DiagnosisHistoryEffects),
    ],
    loadComponent: () =>
      import('./diagnosis-history/diagnosis-history').then(
        (component) => component.DiagnosisHistoryPage,
      ),
  },
];
