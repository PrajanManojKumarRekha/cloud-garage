import { createActionGroup, emptyProps, props } from '@ngrx/store';
import {
  ComponentRelationshipDto,
  CreateComponentRelationshipRequest,
  DatabaseTableDto,
  Project,
  ProjectContextResponse,
  ProjectDraft,
  ProjectComponentDto,
} from '../../../shared/data-access/project/project.types';
import { ComponentDraft } from '../../project-details/components/component-form/component-form';
import { DatabaseTableDraft } from '../../project-details/components/database-table-form/database-table-form';

export const projectDetailsActions = createActionGroup({
  source: 'Project Details',
  events: {
    'Load Requested': props<{ id: string }>(),
    'Load Succeeded': props<{ id: string; details: ProjectContextResponse }>(),
    'Not Found': emptyProps(),
    'Load Failed': props<{ error: string }>(),
    'Update Requested': props<{ id: string; draft: ProjectDraft }>(),
    'Update Succeeded': props<{ id: string; project: Project }>(),
    'Update Failed': props<{ id: string; error: string }>(),
    'Component Add Requested': props<{ projectId: string; draft: ComponentDraft }>(),
    'Component Add Succeeded': props<{ projectId: string; component: ProjectComponentDto }>(),
    'Component Add Failed': props<{ projectId: string; error: string }>(),
    'Database Table Add Requested': props<{ projectId: string; draft: DatabaseTableDraft }>(),
    'Database Table Add Succeeded': props<{ projectId: string; table: DatabaseTableDto }>(),
    'Database Table Add Failed': props<{ projectId: string; error: string }>(),
    'Component Relationship Add Requested': props<{
      projectId: string;
      request: CreateComponentRelationshipRequest;
    }>(),
    'Component Relationship Add Succeeded': props<{
      projectId: string;
      relationship: ComponentRelationshipDto;
    }>(),
    'Component Relationship Add Failed': props<{ projectId: string; error: string }>(),
    'Component Relationship Delete Requested': props<{
      projectId: string;
      relationshipId: string;
    }>(),
    'Component Relationship Delete Succeeded': props<{
      projectId: string;
      relationshipId: string;
    }>(),
    'Component Relationship Delete Failed': props<{
      projectId: string;
      relationshipId: string;
      error: string;
    }>(),
  },
});
