import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { MockStore, provideMockStore } from '@ngrx/store/testing';
import { BehaviorSubject } from 'rxjs';
import { projectDetailsActions as actions } from '../store/project-details/project-details.actions';
import {
  initialProjectDetailsState,
  ProjectDetailsState,
} from '../store/project-details/project-details.reducer';
import { ProjectDetailsPage } from './project-details';

const id = '0f070293-4040-4d38-8730-8085e49226a1';

describe('ProjectDetailsPage', () => {
  let params: BehaviorSubject<ReturnType<typeof convertToParamMap>>;
  beforeEach(() => {
    params = new BehaviorSubject(convertToParamMap({ projectId: id }));
    TestBed.configureTestingModule({
      imports: [ProjectDetailsPage],
      providers: [
        provideRouter([]),
        provideMockStore({ initialState: { projectDetails: initialProjectDetailsState } }),
        { provide: ActivatedRoute, useValue: { paramMap: params } },
      ],
    });
  });
  function setup(state: ProjectDetailsState) {
    const store = TestBed.inject(MockStore);
    store.setState({ projectDetails: state });
    const dispatch = vi.spyOn(store, 'dispatch');
    const fixture = TestBed.createComponent(ProjectDetailsPage);
    fixture.detectChanges();
    return { fixture, dispatch, element: fixture.nativeElement as HTMLElement };
  }
  it('loads on entry and parameter changes, then cleans up on destruction', () => {
    const { fixture, dispatch } = setup(initialProjectDetailsState);
    expect(dispatch).toHaveBeenLastCalledWith(actions.loadRequested({ id }));
    params.next(convertToParamMap({ projectId: 'another-id' }));
    expect(dispatch).toHaveBeenLastCalledWith(actions.loadRequested({ id: 'another-id' }));
    fixture.destroy();
    dispatch.mockClear();
    params.next(convertToParamMap({ projectId: 'after-destroy' }));
    expect(dispatch).not.toHaveBeenCalled();
  });
  it('shows loading without stale project information', () => {
    const { element } = setup({ project: null, status: 'loading', error: null });
    expect(element.querySelector('[role="status"]')?.textContent).toContain('Loading project');
    expect(element.querySelectorAll('.skeleton').length).toBeGreaterThan(0);
    expect(element.querySelector('dl:not([aria-hidden])')).toBeNull();
  });
  it('displays backend project fields and the back link', () => {
    const { element } = setup({
      status: 'success',
      error: null,
      project: {
        id,
        name: 'Payments',
        description: 'Processes payments',
        architectureType: 'serverless',
      },
    });
    expect(element.querySelector('h1')?.textContent).toContain('Payments');
    expect(element.textContent).toContain('Processes payments');
    expect(element.textContent).toContain('Serverless');
    expect(element.querySelector('.back-link')?.getAttribute('href')).toBe('/projects');
  });
  it('offers navigation rather than retry for a missing project', () => {
    const { element } = setup({ project: null, status: 'not-found', error: null });
    expect(element.textContent).toContain('Project not found');
    expect(element.querySelector('button')).toBeNull();
  });
  it('retries the current ID after a request error', () => {
    const { element, dispatch } = setup({
      project: null,
      status: 'error',
      error: 'Please try again',
    });
    expect(element.querySelector('[role="alert"]')?.textContent).toContain('Please try again');
    element.querySelector<HTMLButtonElement>('button')!.click();
    expect(dispatch).toHaveBeenLastCalledWith(actions.loadRequested({ id }));
  });
});
