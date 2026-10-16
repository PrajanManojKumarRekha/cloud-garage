import { provideRouter } from '@angular/router';
import { TestBed } from '@angular/core/testing';
import { MockStore, provideMockStore } from '@ngrx/store/testing';

import { ProjectDraft } from '../../shared/data-access/project/project.types';
import { createProjectActions } from '../store/create-project/create-project.actions';
import { initialCreateProjectState } from '../store/create-project/create-project.reducer';
import { CreateProjectPage } from './create-project';

describe('CreateProjectPage', () => {
  let store: MockStore;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [CreateProjectPage],
      providers: [
        provideRouter([]),
        provideMockStore({
          initialState: { createProject: initialCreateProjectState },
        }),
      ],
    }).compileComponents();

    store = TestBed.inject(MockStore);
  });

  it('dispatches a create request when the form is submitted', () => {
    const draft: ProjectDraft = {
      name: 'Payments API',
      description: 'Processes customer payments',
      architectureType: 'microservices',
    };
    const dispatch = vi.spyOn(store, 'dispatch');
    const page = TestBed.createComponent(CreateProjectPage).componentInstance;

    page.createProject(draft);

    expect(dispatch).toHaveBeenCalledWith(createProjectActions.createRequested({ draft }));
  });

  it('resets previous submission state when the page opens', () => {
    const dispatch = vi.spyOn(store, 'dispatch');
    const fixture = TestBed.createComponent(CreateProjectPage);
    fixture.detectChanges();
    expect(dispatch).toHaveBeenCalledWith(createProjectActions.reset());
  });
});
