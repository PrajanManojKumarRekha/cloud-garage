import { Title } from '@angular/platform-browser';
import { TestBed } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { provideEffects } from '@ngrx/effects';
import { provideStore } from '@ngrx/store';
import { AuthService } from '@auth0/auth0-angular';
import { BehaviorSubject, of, ReplaySubject } from 'rxjs';
import { GarageUserInitializer } from '../../user/shared/garage-user-initializer';

import { DiagnosisService } from '../../shared/data-access/diagnosis/diagnosis.service';
import { ProjectService } from '../../shared/data-access/project/project.service';
import { routes } from './app.routes';

const project = {
  id: '0f070293-4040-4d38-8730-8085e49226a1',
  name: 'Payments',
  description: 'Processes payments',
  architectureType: 'serverless',
};

class NoopResizeObserver {
  observe(): void {}
  unobserve(): void {}
  disconnect(): void {}
}

describe('application routes', () => {
  // The guard reads this when a navigation starts, so a test can flip it beforehand to
  // choose whether the visitor is signed in. Defaults to signed in.
  let isAuthenticated$: BehaviorSubject<boolean>;
  let waitUntilReady: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    vi.stubGlobal('ResizeObserver', NoopResizeObserver);
    isAuthenticated$ = new BehaviorSubject(true);
    waitUntilReady = vi.fn().mockReturnValue(of(true));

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
          provide: GarageUserInitializer,
          useValue: { waitUntilReady, error$: of(null), retry: vi.fn() },
        },
        {
          provide: ProjectService,
          useValue: {
            listProjects: vi.fn().mockReturnValue(
              of({
                content: [],
                page: 0,
                size: 20,
                totalElements: 0,
                totalPages: 0,
                last: true,
              }),
            ),
            createProject: vi.fn(),
            getProjectById: vi.fn().mockReturnValue(of(project)),
            getProjectContext: vi.fn().mockReturnValue(
              of({
                project,
                repositories: [],
                components: [],
                relationships: [],
                environments: [],
                integrations: [],
                databaseMetadata: [],
              }),
            ),
          },
        },
        // Development builds swap in sample data at the route; this covers production builds.
        {
          provide: DiagnosisService,
          useValue: {
            listProjectDiagnoses: vi
              .fn()
              .mockReturnValue(
                of({ content: [], page: 0, size: 20, totalElements: 0, totalPages: 0, last: true }),
              ),
            getProjectDiagnosis: vi
              .fn()
              .mockImplementation((_projectId: string, diagnosisId: string) =>
                of({ id: diagnosisId, status: 'FAILED' }),
              ),
          },
        },
      ],
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('renders the landing page at the root URL', async () => {
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/');

    const shell = harness.routeNativeElement!;
    expect(shell.tagName).toBe('APP-PUBLIC-SHELL');
    expect(shell.classList.contains('flush')).toBe(true);
    expect(shell.querySelector('app-landing h1')?.textContent).toContain('Find the bottleneck.');
    expect(TestBed.inject(Title).getTitle()).toBe('Garage | A clearer view of your cloud');
  });

  it('renders the public bottleneck diagnosis entry page while signed out', async () => {
    isAuthenticated$.next(false);
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/entry-diagnosis');

    expect(TestBed.inject(Router).url).toBe('/entry-diagnosis');
    expect(harness.routeNativeElement?.tagName).toBe('APP-PUBLIC-SHELL');
    expect(harness.routeNativeElement?.querySelector('h1')?.textContent).toContain(
      'Bottlenecks found',
    );
    expect(
      harness.routeNativeElement
        ?.querySelector<HTMLAnchorElement>('.primary-action')
        ?.getAttribute('href'),
    ).toBe('/projects');
    expect(TestBed.inject(Title).getTitle()).toBe('Bottleneck diagnoses | Garage');
  });

  it('uses the existing project guard when the entry-page CTA is followed', async () => {
    isAuthenticated$.next(false);
    const harness = await RouterTestingHarness.create('/entry-diagnosis');

    harness.routeNativeElement?.querySelector<HTMLAnchorElement>('.primary-action')?.click();
    await harness.fixture.whenStable();

    expect(TestBed.inject(Router).url).toBe('/login?returnUrl=%2Fprojects');
  });

  it.each(['/login', '/user/register', '/user/profile', '/user/preferences'])(
    'renders %s inside the public shell, not the application shell',
    async (url) => {
      const harness = await RouterTestingHarness.create();

      await harness.navigateByUrl(url);

      expect(harness.routeNativeElement?.tagName).toBe('APP-PUBLIC-SHELL');
      expect(harness.routeNativeElement?.querySelector('app-shell')).toBeNull();
    },
  );

  it.each(['/projects', '/projects/new'])('renders %s inside the public shell', async (url) => {
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl(url);

    expect(harness.routeNativeElement?.tagName).toBe('APP-PUBLIC-SHELL');
    expect(harness.routeNativeElement?.querySelector('app-project-sidebar')).toBeNull();
    expect(harness.routeNativeElement?.querySelector('h1')).not.toBeNull();
  });

  it('renders the project list at /projects', async () => {
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/projects');

    expect(harness.routeNativeElement?.querySelector('h1')?.textContent).toBe('Projects');
    expect(TestBed.inject(Title).getTitle()).toBe('Projects | Garage');
  });

  it('waits for Garage user initialization before loading projects', async () => {
    const initialization = new ReplaySubject<boolean>(1);
    waitUntilReady.mockReturnValue(initialization);
    const listProjects = TestBed.inject(ProjectService).listProjects as ReturnType<typeof vi.fn>;
    const harness = await RouterTestingHarness.create();
    const navigation = harness.navigateByUrl('/projects');

    await Promise.resolve();
    expect(listProjects).not.toHaveBeenCalled();

    initialization.next(true);
    initialization.complete();
    await navigation;
    expect(listProjects).toHaveBeenCalled();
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

    expect(TestBed.inject(ProjectService).getProjectContext).toHaveBeenCalledWith(projectId);
    expect(TestBed.inject(ProjectService).getProjectContext).toHaveBeenCalledWith(projectId);
    expect(TestBed.inject(Title).getTitle()).toBe('Project details | Garage');
  });

  it.each([
    ['diagnoses', 'Diagnosis', 'Diagnosis | Garage'],
    ['diagnoses/history', 'Diagnosis', 'Diagnosis history | Garage'],
    ['settings', 'General', 'General settings | Garage'],
  ])(
    'renders the project child page %s with the project sidebar',
    async (child, heading, title) => {
      const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
      const harness = await RouterTestingHarness.create();

      await harness.navigateByUrl(`/projects/${projectId}/${child}`);

      const shell = harness.routeNativeElement!;
      expect(shell.tagName).toBe('APP-SHELL');
      expect(shell.querySelector('.shell-content h1')?.textContent).toBe(heading);
      expect(shell.querySelector('app-project-sidebar nav')).not.toBeNull();
      const diagnosisLink = shell.querySelector<HTMLAnchorElement>(
        `app-project-sidebar a[href="/projects/${projectId}/diagnoses/history"]`,
      );
      expect(diagnosisLink?.textContent).toContain('Diagnosis');
      if (child === 'diagnoses' || child === 'diagnoses/history') {
        expect(diagnosisLink?.classList.contains('active')).toBe(true);
      } else {
        expect(diagnosisLink?.classList.contains('active')).toBe(false);
      }
      if (child === 'diagnoses/history') {
        expect(shell.querySelector('.shell-content h2')?.textContent).toBe('Previous Runs');
      }
      expect(TestBed.inject(Title).getTitle()).toBe(title);
      expect(TestBed.inject(ProjectService).getProjectContext).toHaveBeenCalledWith(projectId);
    },
  );

  it('preserves project-scoped diagnosis detail URLs and exposes the return link', async () => {
    const projectId = project.id;
    const diagnosisId = 'diagnosis-from-direct-link';
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl(`/projects/${projectId}/diagnoses?diagnosis=${diagnosisId}`);

    const shell = harness.routeNativeElement!;
    expect(
      TestBed.inject(DiagnosisService).getProjectDiagnosis as ReturnType<typeof vi.fn>,
    ).toHaveBeenCalledWith(projectId, diagnosisId);
    const returnLink = shell.querySelector<HTMLAnchorElement>('.back-to-diagnoses');
    expect(returnLink?.textContent).toContain('Back to Diagnoses');
    expect(returnLink?.getAttribute('href')).toBe(`/projects/${projectId}/diagnoses/history`);
    expect(
      shell
        .querySelector<HTMLAnchorElement>(
          `app-project-sidebar a[href="/projects/${projectId}/diagnoses/history"]`,
        )
        ?.classList.contains('active'),
    ).toBe(true);
    expect(TestBed.inject(Router).url).toBe(
      `/projects/${projectId}/diagnoses?diagnosis=${diagnosisId}`,
    );
  });

  it('updates the rendered Diagnosis active state across project routes', async () => {
    const projectId = project.id;
    const historyUrl = `/projects/${projectId}/diagnoses/history`;
    const harness = await RouterTestingHarness.create();
    const diagnosisLink = () =>
      harness.routeNativeElement?.querySelector<HTMLAnchorElement>(
        `app-project-sidebar a[href="${historyUrl}"]`,
      );
    const expectDiagnosisActive = (expected: boolean) => {
      expect(diagnosisLink()?.classList.contains('active')).toBe(expected);
      expect(diagnosisLink()?.getAttribute('aria-current')).toBe(expected ? 'page' : null);
    };

    await harness.navigateByUrl(historyUrl);
    expectDiagnosisActive(true);

    await harness.navigateByUrl(`/projects/${projectId}/diagnoses`);
    expectDiagnosisActive(true);

    await harness.navigateByUrl(
      `/projects/${projectId}/diagnoses?diagnosis=diagnosis-from-direct-link`,
    );
    expectDiagnosisActive(true);

    await harness.navigateByUrl(`/projects/${projectId}`);
    expectDiagnosisActive(false);
    expect(
      harness.routeNativeElement
        ?.querySelector('app-project-sidebar a.active')
        ?.getAttribute('href'),
    ).toBe(`/projects/${projectId}`);

    await harness.navigateByUrl(`/projects/${projectId}/settings`);
    expectDiagnosisActive(false);
    expect(
      harness.routeNativeElement
        ?.querySelector('app-project-sidebar a.active')
        ?.getAttribute('href'),
    ).toBe(`/projects/${projectId}/settings`);
  });

  it('renders the Integrations settings child with the project sidebar and settings navigation', async () => {
    const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl(`/projects/${projectId}/settings/integrations`);

    const shell = harness.routeNativeElement!;
    expect(shell.tagName).toBe('APP-SHELL');
    expect(shell.querySelector('.shell-content h1')?.textContent).toBe('Integrations');
    expect(shell.querySelector('app-project-sidebar nav')).not.toBeNull();
    // The sidebar's Settings entry stays active for nested settings pages.
    expect(shell.querySelector('app-project-sidebar a.active')?.getAttribute('href')).toBe(
      `/projects/${projectId}/settings`,
    );
    expect(shell.querySelector('.settings-nav a.active')?.getAttribute('href')).toBe(
      `/projects/${projectId}/settings/integrations`,
    );
    expect(TestBed.inject(Title).getTitle()).toBe('Integrations | Garage');
    expect(TestBed.inject(ProjectService).getProjectContext).toHaveBeenCalledWith(projectId);
  });

  it('shows the project sidebar only inside a selected project', async () => {
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/projects');
    expect(harness.routeNativeElement?.tagName).toBe('APP-PUBLIC-SHELL');
    expect(harness.routeNativeElement?.querySelector('app-project-sidebar')).toBeNull();

    await harness.navigateByUrl('/projects/0f070293-4040-4d38-8730-8085e49226a1');
    expect(harness.routeNativeElement?.tagName).toBe('APP-SHELL');
    const nav = harness.routeNativeElement?.querySelector('app-project-sidebar nav');
    expect(nav).not.toBeNull();
    expect(nav?.querySelector('.heading')).toBeNull();
    expect(nav?.querySelector('a.active')?.textContent).toContain('Overview');
    expect(nav?.querySelector('a[href$="/diagnoses/history"]')?.classList.contains('active')).toBe(
      false,
    );
    expect(
      Array.from(nav?.querySelectorAll('a') ?? []).map((link) => link.textContent?.trim()),
    ).toEqual(['Overview', 'Diagnosis', 'Settings']);
  });

  it('reloads the selected project only when the project ID changes', async () => {
    const first = '0f070293-4040-4d38-8730-8085e49226a1';
    const second = '1f070293-4040-4d38-8730-8085e49226a1';
    const getProjectContext = TestBed.inject(ProjectService).getProjectContext as ReturnType<
      typeof vi.fn
    >;
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl(`/projects/${first}`);
    await harness.navigateByUrl(`/projects/${first}/settings`);
    expect(getProjectContext).toHaveBeenCalledTimes(1);

    await harness.navigateByUrl(`/projects/${second}/settings`);
    expect(getProjectContext).toHaveBeenCalledTimes(2);
    expect(getProjectContext).toHaveBeenLastCalledWith(second);
  });

  it.each([
    ['/user/register', 'Create your account', 'Register | Garage'],
    ['/user/profile', 'Your profile', 'Profile | Garage'],
    ['/user/preferences', 'Preferences', 'Preferences | Garage'],
  ])('renders the user route %s', async (url, heading, pageTitle) => {
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl(url);

    expect(harness.routeNativeElement?.tagName).toBe('APP-PUBLIC-SHELL');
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

  it('protects project child pages and remembers them for sign-in', async () => {
    isAuthenticated$.next(false);
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/projects/0f070293-4040-4d38-8730-8085e49226a1/settings');

    expect(TestBed.inject(Router).url).toBe(
      '/login?returnUrl=%2Fprojects%2F0f070293-4040-4d38-8730-8085e49226a1%2Fsettings',
    );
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
    expect(harness.routeNativeElement?.tagName).toBe('APP-PUBLIC-SHELL');
    expect(harness.routeNativeElement?.querySelector('h1')?.textContent).toBe(
      'This page drifted out of view.',
    );
    expect(TestBed.inject(Title).getTitle()).toBe('Page not found | Garage');
  });
});
