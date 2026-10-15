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
const project = {
  id,
  name: 'Payments',
  description: 'Processes payments',
  architectureType: 'serverless' as const,
};
const loaded: ProjectDetailsState = { status: 'success', error: null, project };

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
  function card(element: HTMLElement, label: string) {
    return Array.from(element.querySelectorAll('app-info-item')).find(
      (item) => item.querySelector('.label')?.textContent === label,
    ) as HTMLElement;
  }

  it('does not request project context on entry or when the project changes', () => {
    const { fixture, dispatch } = setup(initialProjectDetailsState);
    expect(dispatch).not.toHaveBeenCalled();
    params.next(convertToParamMap({ projectId: 'another-id' }));
    expect(dispatch).not.toHaveBeenCalled();
    fixture.destroy();
  });
  it('retries the latest project ID after the route parameter changes', () => {
    const { element, dispatch } = setup({ project: null, status: 'error', error: 'Offline' });
    params.next(convertToParamMap({ projectId: 'another-id' }));
    element.querySelector<HTMLButtonElement>('button')!.click();
    expect(dispatch).toHaveBeenLastCalledWith(actions.loadRequested({ id: 'another-id' }));
  });
  it('shows loading without stale project information', () => {
    const { element } = setup({ project: null, status: 'loading', error: null });
    expect(element.querySelector('[role="status"]')?.textContent).toContain('Loading project');
    expect(element.querySelectorAll('.skeleton').length).toBeGreaterThan(0);
    expect(element.querySelector('app-overview-header')).toBeNull();
    expect(element.querySelector('app-info-item')).toBeNull();
  });
  it('shows the project header with a breadcrumb back to the project list', () => {
    const { element } = setup(loaded);
    expect(element.querySelector('h1')?.textContent).toContain('Payments');
    expect(element.textContent).toContain('Processes payments');
    const crumbs = element.querySelectorAll('.breadcrumb li');
    expect(crumbs[0].querySelector('a')?.getAttribute('href')).toBe('/projects');
    expect(crumbs[1].getAttribute('aria-current')).toBe('page');
    expect(crumbs[1].textContent).toContain('Payments');
  });
  it('links Configuration to settings and keeps Run Diagnosis visibly unavailable', () => {
    const { element } = setup(loaded);
    const configuration = Array.from(element.querySelectorAll('a')).find((link) =>
      link.textContent?.includes('Configuration'),
    );
    expect(configuration?.getAttribute('href')).toBe(`/projects/${id}/settings`);
    const run = Array.from(element.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Run Diagnosis'),
    )!;
    expect(run.disabled).toBe(true);
    const note = element.querySelector(`#${run.getAttribute('aria-describedby')}`);
    expect(note?.textContent).toContain('Coming soon');
  });
  it('shows repository and architecture cards without context errors or a diagram', () => {
    const { element } = setup(loaded);
    const labels = Array.from(element.querySelectorAll('app-info-item .label')).map(
      (label) => label.textContent,
    );
    expect(labels).toEqual(['Repository', 'Architecture']);
    expect(card(element, 'Architecture').querySelector('.value')?.textContent).toBe('Serverless');
    expect(element.querySelector('#architecture-heading')?.textContent).toBe('System Architecture');
    expect(element.textContent).not.toMatch(/healthy|bottleneck|last diagnosis/i);
    expect(element.textContent).not.toMatch(/unable to load project context|architecture details/i);
    expect(element.querySelector('[role="alert"]')).toBeNull();
    expect(element.querySelector('app-architecture-diagram')).toBeNull();
  });
  it('reserves labeled sections for teammate-owned features', () => {
    const { element } = setup(loaded);
    const headings = Array.from(element.querySelectorAll('.dashboard-sections h2')).map(
      (heading) => heading.textContent,
    );
    expect(headings).toEqual(['Project Components', 'Database Tables', 'Errors / Findings']);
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
