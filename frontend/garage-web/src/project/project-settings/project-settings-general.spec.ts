import { provideRouter } from '@angular/router';
import { TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { MockStore, provideMockStore } from '@ngrx/store/testing';

import { Project } from '../../shared/data-access/project/project.types';
import { ProjectForm } from '../project-form/project-form';
import { projectDetailsActions } from '../store/project-details/project-details.actions';
import { projectDetailsFeature } from '../store/project-details/project-details.reducer';
import { ProjectSettingsGeneralPage } from './project-settings-general';

const project: Project = {
  id: '0f070293-4040-4d38-8730-8085e49226a1',
  name: 'Payments',
  description: 'Payments service',
  architectureType: 'microservices',
};

describe('ProjectSettingsGeneralPage', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ProjectSettingsGeneralPage],
      providers: [
        provideRouter([]),
        provideMockStore({
          selectors: [
            { selector: projectDetailsFeature.selectProject, value: project },
            { selector: projectDetailsFeature.selectStatus, value: 'success' },
            { selector: projectDetailsFeature.selectUpdateStatus, value: 'idle' },
            { selector: projectDetailsFeature.selectUpdateError, value: null },
          ],
        }),
      ],
    }).compileComponents();
  });

  it('prefills the reusable form from the selected project', async () => {
    const fixture = TestBed.createComponent(ProjectSettingsGeneralPage);
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();

    const form = fixture.debugElement.query(By.directive(ProjectForm))
      .componentInstance as ProjectForm;
    expect(form.projectForm.getRawValue()).toEqual({
      name: project.name,
      description: project.description,
      architectureType: project.architectureType,
    });
  });

  it('uses the settings form presentation and shows the read-only project ID', async () => {
    const fixture = TestBed.createComponent(ProjectSettingsGeneralPage);
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();

    const form = fixture.debugElement.query(By.directive(ProjectForm))
      .componentInstance as ProjectForm;
    const element = fixture.nativeElement as HTMLElement;
    expect(form.variant()).toBe('settings');
    expect(element.querySelector('.project-id')?.textContent?.trim()).toBe(project.id);
  });

  it('dispatches validated form values for the selected project', async () => {
    const fixture = TestBed.createComponent(ProjectSettingsGeneralPage);
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();

    const form = fixture.debugElement.query(By.directive(ProjectForm))
      .componentInstance as ProjectForm;
    form.projectForm.setValue({
      name: ' Updated payments ',
      description: ' Revised service ',
      architectureType: 'hybrid',
    });
    const store = TestBed.inject(MockStore);
    const dispatch = vi.spyOn(store, 'dispatch');

    form.submit();

    expect(dispatch).toHaveBeenCalledWith(
      projectDetailsActions.updateRequested({
        id: project.id,
        draft: {
          name: 'Updated payments',
          description: 'Revised service',
          architectureType: 'hybrid',
        },
      }),
    );
  });
});
