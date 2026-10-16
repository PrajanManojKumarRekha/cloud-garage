import { Routes } from '@angular/router';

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
];
