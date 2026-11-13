import { Routes } from '@angular/router';

export const LANDING_ROUTES: Routes = [
  {
    path: '',
    pathMatch: 'full',
    title: 'Garage | A clearer view of your cloud',
    data: { flush: true, showPromotion: true },
    loadComponent: () => import('./landing').then((component) => component.Landing),
  },
  {
    path: 'entry-diagnosis',
    title: 'Bottleneck diagnoses | Garage',
    loadComponent: () =>
      import('./product-entry/diagnosis-entry-page/diagnosis-entry-page').then(
        (component) => component.DiagnosisEntryPage,
      ),
  },
];
