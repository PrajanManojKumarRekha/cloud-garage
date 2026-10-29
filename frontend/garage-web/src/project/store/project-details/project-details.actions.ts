import { createActionGroup, emptyProps, props } from '@ngrx/store';
import { Project, ProjectDraft } from '../../../shared/data-access/project/project.types';

export const projectDetailsActions = createActionGroup({
  source: 'Project Details',
  events: {
    'Load Requested': props<{ id: string }>(),
    'Load Succeeded': props<{ project: Project }>(),
    'Not Found': emptyProps(),
    'Load Failed': props<{ error: string }>(),
    'Update Requested': props<{ id: string; draft: ProjectDraft }>(),
    'Update Succeeded': props<{ id: string; project: Project }>(),
    'Update Failed': props<{ id: string; error: string }>(),
  },
});
