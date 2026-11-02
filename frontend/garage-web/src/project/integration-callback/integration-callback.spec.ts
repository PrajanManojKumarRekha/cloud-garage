import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter, Router } from '@angular/router';

import { IntegrationCallbackPage } from './integration-callback';

describe('IntegrationCallbackPage', () => {
  const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
  const callbackUrl = `/api/v1/projects/${projectId}/integrations/github/callback`;
  const integrationsHref = `/projects/${projectId}/settings/integrations`;
  let http: HttpTestingController | undefined;

  async function render(provider: string, query: Record<string, string>) {
    await TestBed.configureTestingModule({
      imports: [IntegrationCallbackPage],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        {
          provide: ActivatedRoute,
          useValue: {
            snapshot: {
              paramMap: convertToParamMap({ provider }),
              queryParamMap: convertToParamMap(query),
            },
          },
        },
      ],
    }).compileComponents();

    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(IntegrationCallbackPage);
    fixture.detectChanges();
    const page = fixture.nativeElement as HTMLElement;
    return { fixture, navigate, page };
  }

  function rememberPending(provider: string): void {
    sessionStorage.setItem('garage.pendingIntegration', JSON.stringify({ projectId, provider }));
  }

  afterEach(() => {
    http?.verify();
    http = undefined;
    sessionStorage.clear();
  });

  it('finishes the connection and returns to the project integrations', async () => {
    rememberPending('github');
    const { navigate } = await render('github', { code: 'c0de', state: 'st4te' });

    const request = http!.expectOne(callbackUrl);
    expect(request.request.method).toBe('POST');
    expect(request.request.body).toEqual({ code: 'c0de', state: 'st4te' });
    request.flush({
      id: 'b6f1c1de-8c55-4a43-9a43-6a2f3e1c9d10',
      integrationType: 'source_control',
      provider: 'github',
      externalResourceId: null,
      status: 'active',
    });

    expect(navigate).toHaveBeenCalledWith(['/projects', projectId, 'settings', 'integrations'], {
      replaceUrl: true,
    });
    expect(sessionStorage.getItem('garage.pendingIntegration')).toBeNull();
  });

  it('says nothing changed when the user cancels at the provider', async () => {
    rememberPending('bitbucket');
    const { navigate, page } = await render('bitbucket', { error: 'access_denied' });

    expect(page.textContent).toContain('You cancelled connecting Bitbucket. Nothing was changed.');
    expect(page.querySelector('a')?.getAttribute('href')).toBe(integrationsHref);
    expect(navigate).not.toHaveBeenCalled();
  });

  it('refuses a callback this tab did not start', async () => {
    const { page } = await render('github', { code: 'c0de', state: 'st4te' });

    expect(page.textContent).toContain('This connection link has expired or was already used.');
    expect(page.querySelector('a')?.getAttribute('href')).toBe('/projects');
  });

  it('explains a rejected code and links back to the integrations page', async () => {
    rememberPending('github');
    const { fixture, navigate, page } = await render('github', { code: 'c0de', state: 'st4te' });

    http!
      .expectOne(callbackUrl)
      .flush({ title: 'Bad Request' }, { status: 400, statusText: 'Bad Request' });
    fixture.detectChanges();

    expect(page.querySelector('[role="alert"]')?.textContent).toContain(
      'We couldn’t finish connecting GitHub. Please start again.',
    );
    expect(page.querySelector('a')?.getAttribute('href')).toBe(integrationsHref);
    expect(navigate).not.toHaveBeenCalled();
  });
});
