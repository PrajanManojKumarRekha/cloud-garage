import { createActionGroup, emptyProps, props } from '@ngrx/store';
import { DiagnosisPage } from '../../../shared/data-access/diagnosis/diagnosis.types';

export const diagnosisHistoryActions = createActionGroup({
  source: 'Diagnosis History',
  events: {
    'Load Requested': props<{ projectId: string; page: number }>(),
    'Load Succeeded': props<{ result: DiagnosisPage }>(),
    'Not Found': emptyProps(),
    'Load Failed': props<{ error: string }>(),
  },
});
