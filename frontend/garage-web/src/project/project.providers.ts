import { EnvironmentProviders, makeEnvironmentProviders } from '@angular/core';
import { provideEffects } from '@ngrx/effects';
import { provideState } from '@ngrx/store';

import { ProjectContextEffects } from './store/project-context/project-context.effects';
import { projectContextFeature } from './store/project-context/project-context.reducer';
import { ProjectDetailsEffects } from './store/project-details/project-details.effects';
import { projectDetailsFeature } from './store/project-details/project-details.reducer';

/** Project state shared by every page of a selected project. */
export function provideProjectDomain(): EnvironmentProviders {
  return makeEnvironmentProviders([
    provideState(projectDetailsFeature),
    provideState(projectContextFeature),
    provideEffects(ProjectDetailsEffects, ProjectContextEffects),
  ]);
}
