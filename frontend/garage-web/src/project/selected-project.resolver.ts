import { inject } from '@angular/core';
import { ResolveFn } from '@angular/router';
import { Store } from '@ngrx/store';

import { projectDetailsActions } from './store/project-details/project-details.actions';

/**
 * Starts loading the selected project without blocking navigation, so every child page can
 * render its own loading state. The router re-runs it whenever `projectId` changes.
 */
export const selectedProjectResolver: ResolveFn<string> = (route) => {
  const id = route.paramMap.get('projectId') ?? '';
  inject(Store).dispatch(projectDetailsActions.loadRequested({ id }));
  return id;
};
