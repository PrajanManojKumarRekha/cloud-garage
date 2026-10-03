import { Title } from '@angular/platform-browser';
import { TestBed } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { provideEffects } from '@ngrx/effects';
import { provideStore } from '@ngrx/store';
import { AuthService } from '@auth0/auth0-angular';
import { BehaviorSubject, of } from 'rxjs';

import { PROJECT_API_CLIENT } from '../../project/shared/project-api-client';
import { routes } from './app.routes';

describe('application routes', () => {
  // The guard reads this when a navigation starts, so a test can flip it beforehand to
  // choose whether the visitor is signed in. Defaults to signed in.
  let isAuthenticated$: BehaviorSubject<boolean>;

  beforeEach(() => {
    isAuthenticated$ = new BehaviorSubject(true);

    TestBed.configureTestingModule({
      providers: [
        provideRouter(routes),
        provideStore(),
        provideEffects(),
        // The guard reads `isAuthenticated$`; the rest is what the login page subscribes to
        // once a redirect actually lands there.
        {
          provide: AuthService,
          useValue: {
            isAuthenticated$,
            isLoading$: of(false),
            user$: of(null),
            error$: of(null),
          },
        },
        {
          provide: PROJECT_API_CLIENT,
          useValue: {
            listProjects: vi.fn().mockResolvedValue({
              content: [],
              page: 0,
              size: 20,
              totalElements: 0,
              totalPages: 0,
              last: true,
            }),
            createProject: vi.fn(),
            getProjectById: vi.fn().mockResolvedValue({
              id: '0f070293-4040-4d38-8730-8085e49226a1',
              name: 'Payments',
              description: 'Processes payments',
              architectureType: 'serverless',
            }),
          },
        },
      ],
    });
  });

  it('renders the landing page at the root URL', async () => {
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/');

    expect(harness.routeNativeElement?.querySelector('h1')?.textContent).toContain(
      'Find the bottleneck.',
    );
    expect(TestBed.inject(Title).getTitle()).toBe('Garage | A clearer view of your cloud');
  });

  it('renders the project list at /projects', async () => {
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/projects');

    expect(harness.routeNativeElement?.querySelector('h1')?.textContent).toBe('Projects');
    expect(TestBed.inject(Title).getTitle()).toBe('Projects | Garage');
  });

  it('matches the create page before the project ID route', async () => {
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/projects/new');

    expect(harness.routeNativeElement?.querySelector('h1')?.textContent).toBe('Create a project');
    expect(harness.routeNativeElement?.textContent).not.toContain('Project ID');
    expect(TestBed.inject(Title).getTitle()).toBe('Create project | Garage');
  });

  it('provides the project ID to the details page', async () => {
    const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl(`/projects/${projectId}`);

    expect(TestBed.inject(PROJECT_API_CLIENT).getProjectById).toHaveBeenCalledWith(projectId);
    expect(TestBed.inject(Title).getTitle()).toBe('Project details | Garage');
  });

  it.each([
    ['/user/register', 'Create your account', 'Register | Garage'],
    ['/user/profile', 'Your profile', 'Profile | Garage'],
    ['/user/preferences', 'Preferences', 'Preferences | Garage'],
  ])('renders the user route %s', async (url, heading, pageTitle) => {
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl(url);

    expect(harness.routeNativeElement?.querySelector('h1')?.textContent).toBe(heading);
    expect(TestBed.inject(Title).getTitle()).toBe(pageTitle);
  });

  it('sends a signed-out visitor from /projects to the sign-in page', async () => {
    isAuthenticated$.next(false);
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/projects');

    expect(TestBed.inject(Router).url).toBe('/login?returnUrl=%2Fprojects');
  });

  it('remembers the attempted project URL so sign-in can return to it', async () => {
    isAuthenticated$.next(false);
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/projects/new');

    expect(TestBed.inject(Router).url).toBe('/login?returnUrl=%2Fprojects%2Fnew');
  });

  it('leaves routes outside /projects reachable when signed out', async () => {
    isAuthenticated$.next(false);
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/user/profile');

    expect(TestBed.inject(Router).url).toBe('/user/profile');
  });

  it('keeps an unknown URL and renders the not-found page', async () => {
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/route-that-does-not-exist');

    expect(TestBed.inject(Router).url).toBe('/route-that-does-not-exist');
    expect(harness.routeNativeElement?.querySelector('h1')?.textContent).toBe(
      'This page drifted out of view.',
    );
    expect(TestBed.inject(Title).getTitle()).toBe('Page not found | Garage');
  });
});
