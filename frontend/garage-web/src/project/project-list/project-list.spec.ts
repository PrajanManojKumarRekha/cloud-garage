import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { MockStore, provideMockStore } from '@ngrx/store/testing';
import { ProjectListPage } from './project-list';
import { projectListActions } from '../store/project-list/project-list.actions';
import {
  initialProjectListState,
  ProjectListState,
} from '../store/project-list/project-list.reducer';

describe('ProjectListPage', () => {
  beforeEach(() =>
    TestBed.configureTestingModule({
      imports: [ProjectListPage],
      providers: [
        provideRouter([]),
        provideMockStore({ initialState: { projectList: initialProjectListState } }),
      ],
    }),
  );

  function setup(state: ProjectListState) {
    const store = TestBed.inject(MockStore);
    store.setState({ projectList: state });
    const dispatch = vi.spyOn(store, 'dispatch');
    const fixture = TestBed.createComponent(ProjectListPage);
    fixture.detectChanges();
    return { fixture, dispatch, element: fixture.nativeElement as HTMLElement };
  }

  it('requests the first page and shows loading instead of an empty list', () => {
    const { element, dispatch } = setup({ ...initialProjectListState, status: 'loading' });
    expect(dispatch).toHaveBeenCalledWith(projectListActions.loadRequested({ page: 0 }));
    expect(element.textContent).toContain('Loading projects');
    expect(element.textContent).not.toContain('No projects registered');
  });

  it('retries the failed page and shows no empty-state message', () => {
    const { element, dispatch } = setup({
      ...initialProjectListState,
      status: 'error',
      error: 'Unable to load',
      requestedPage: 2,
    });
    expect(element.querySelector('[role="alert"]')?.textContent).toContain('Unable to load');
    element.querySelector<HTMLButtonElement>('button')!.click();
    expect(dispatch).toHaveBeenLastCalledWith(projectListActions.loadRequested({ page: 2 }));
    expect(element.textContent).not.toContain('No projects registered');
  });

  it('offers creation for a successfully loaded empty first page', () => {
    const { element } = setup({
      ...initialProjectListState,
      status: 'success',
      result: {
        content: [],
        page: 0,
        size: 20,
        totalElements: 0,
        totalPages: 0,
        last: true,
      },
    });
    expect(element.textContent).toContain('No projects registered');
    expect(element.querySelector('.empty-state a')?.getAttribute('href')).toBe('/projects/new');
  });

  it('renders returned project fields, details links, and page navigation', () => {
    const { element, dispatch } = setup({
      ...initialProjectListState,
      status: 'success',
      result: {
        content: [
          {
            id: 'abc',
            name: 'Payments',
            description: 'Processes payments',
            architectureType: 'serverless',
          },
        ],
        page: 0,
        size: 20,
        totalElements: 21,
        totalPages: 2,
        last: false,
      },
    });
    expect(element.querySelector('.project-card')?.textContent).toContain('Serverless');
    expect(element.querySelector('.details-link')?.getAttribute('href')).toBe('/projects/abc');
    const buttons = element.querySelectorAll<HTMLButtonElement>('.pagination button');
    expect(buttons[0].disabled).toBe(true);
    buttons[1].click();
    expect(dispatch).toHaveBeenLastCalledWith(projectListActions.loadRequested({ page: 1 }));
  });
});
