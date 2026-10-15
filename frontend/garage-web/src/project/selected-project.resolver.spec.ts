import { TestBed } from '@angular/core/testing';
import { ActivatedRouteSnapshot, convertToParamMap, RouterStateSnapshot } from '@angular/router';
import { MockStore, provideMockStore } from '@ngrx/store/testing';

import { selectedProjectResolver } from './selected-project.resolver';
import { projectDetailsActions } from './store/project-details/project-details.actions';

describe('selectedProjectResolver', () => {
  it('starts loading the project from the route without waiting for it', () => {
    TestBed.configureTestingModule({ providers: [provideMockStore()] });
    const dispatch = vi.spyOn(TestBed.inject(MockStore), 'dispatch');
    const route = { paramMap: convertToParamMap({ projectId: 'abc' }) } as ActivatedRouteSnapshot;

    const result = TestBed.runInInjectionContext(() =>
      selectedProjectResolver(route, {} as RouterStateSnapshot),
    );

    expect(result).toBe('abc');
    expect(dispatch).toHaveBeenCalledWith(projectDetailsActions.loadRequested({ id: 'abc' }));
  });
});
