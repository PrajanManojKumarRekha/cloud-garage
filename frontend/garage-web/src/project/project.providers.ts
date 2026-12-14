import { EnvironmentProviders, makeEnvironmentProviders } from '@angular/core';
import { provideEffects } from '@ngrx/effects';
import { provideState } from '@ngrx/store';

import { ProjectDetailsEffects } from './store/project-details/project-details.effects';
import { projectDetailsFeature } from './store/project-details/project-details.reducer';

/** Project state shared by every page of a selected project. */
export function provideProjectDomain(): EnvironmentProviders {
  return makeEnvironmentProviders([
    provideState(projectDetailsFeature),
    provideEffects(ProjectDetailsEffects),
  ]);
}
