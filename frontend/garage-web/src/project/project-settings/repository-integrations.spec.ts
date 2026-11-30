import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap } from '@angular/router';

import { OAUTH_REDIRECT } from '../../shared/data-access/integration/oauth-redirect';
import { IntegrationDto, RepositoryDto } from '../../shared/data-access/project/project.types';
import { RepositoryIntegrationsPage } from './repository-integrations';

describe('RepositoryIntegrationsPage', () => {
  const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
  const integrationsUrl = `/api/v1/projects/${projectId}/integrations`;
  const repositoriesUrl = `/api/v1/projects/${projectId}/integrations/repositories`;
  const github: IntegrationDto = {
    id: 'b6f1c1de-8c55-4a43-9a43-6a2f3e1c9d10',
    integrationType: 'source_control',
    provider: 'github',
    externalResourceId: null,
    status: 'active',
  };
  const linkedRepository: RepositoryDto = {
    id: '5d0f8e2a-3b1c-4f6e-9a7d-2c4b6e8f0a12',
    name: 'test',
    repositoryUrl: 'https://github.com/himson2006/test',
    provider: 'github',
    defaultBranch: 'main',
  };

  let fixture: ComponentFixture<RepositoryIntegrationsPage>;
  let http: HttpTestingController;
  let redirect: ReturnType<typeof vi.fn>;

  beforeEach(async () => {
    redirect = vi.fn();
    sessionStorage.clear();

    await TestBed.configureTestingModule({
      imports: [RepositoryIntegrationsPage],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: OAUTH_REDIRECT, useValue: redirect },
        {
          provide: ActivatedRoute,
          useValue: {
            snapshot: { pathFromRoot: [{ paramMap: convertToParamMap({ projectId }) }] },
          },
        },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(RepositoryIntegrationsPage);
    http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
  });

  afterEach(() => {
    http.verify();
    sessionStorage.clear();
  });

  function page(): HTMLElement {
    return fixture.nativeElement as HTMLElement;
  }

  function connectButtons(): HTMLButtonElement[] {
    return Array.from(page().querySelectorAll<HTMLButtonElement>('.connect-button'));
  }

  function loadPage(integrations: IntegrationDto[], repositories: RepositoryDto[] = []): void {
    http.expectOne(integrationsUrl).flush(integrations);
    http.expectOne(repositoriesUrl).flush({ repositories });
    fixture.detectChanges();
  }

  function submitRepository(fullName: string): void {
    const input = page().querySelector('#repository-github') as HTMLInputElement;
    input.value = fullName;
    input.dispatchEvent(new Event('input'));
    page().querySelector('.link-form')!.dispatchEvent(new Event('submit'));
    fixture.detectChanges();
  }

  it('offers to connect GitHub and Bitbucket when nothing is connected', () => {
    loadPage([]);

    expect(page().textContent).toContain('Connect external services to this project.');
    expect(connectButtons().map((button) => button.textContent?.trim())).toEqual([
      'Connect GitHub',
      'Connect Bitbucket',
    ]);
    expect(page().querySelectorAll('[data-status="none"]').length).toBe(2);
    expect(page().querySelector('.link-form')).toBeNull();
  });

  it('shows an active connection with its linked repository', () => {
    loadPage([github], [linkedRepository]);

    expect(page().querySelector('[data-status="active"]')?.textContent?.trim()).toBe('Connected');
    expect(connectButtons().map((button) => button.textContent?.trim())).toEqual([
      'Reconnect GitHub',
      'Connect Bitbucket',
    ]);
    const linked = page().querySelector('.linked-repository')?.textContent;
    expect(linked).toContain('himson2006/test');
    expect(linked).toContain('(main)');
    expect((page().querySelector('#repository-github') as HTMLInputElement).value).toBe(
      'himson2006/test',
    );
    expect(page().querySelector('#repository-bitbucket')).toBeNull();
  });

  it('remembers the project and sends the browser to the provider', () => {
    loadPage([]);

    connectButtons()[1].click();
    const request = http.expectOne(`${integrationsUrl}/bitbucket/authorize`);
    expect(request.request.method).toBe('POST');
    request.flush({ authorizationUrl: 'https://bitbucket.org/site/oauth2/authorize?state=s' });

    expect(redirect).toHaveBeenCalledWith('https://bitbucket.org/site/oauth2/authorize?state=s');
    expect(JSON.parse(sessionStorage.getItem('garage.pendingIntegration') ?? 'null')).toEqual({
      projectId,
      provider: 'bitbucket',
    });
  });

  it('explains a failed start and lets the user try again', () => {
    loadPage([]);

    connectButtons()[0].click();
    fixture.detectChanges();
    expect(connectButtons().every((button) => button.disabled)).toBe(true);

    http
      .expectOne(`${integrationsUrl}/github/authorize`)
      .flush(null, { status: 500, statusText: 'Server Error' });
    fixture.detectChanges();

    expect(page().querySelector('.action-error')?.textContent).toContain(
      'We couldn’t start connecting GitHub',
    );
    expect(redirect).not.toHaveBeenCalled();
    expect(connectButtons().every((button) => !button.disabled)).toBe(true);
  });

  it('shows an error with a retry when the integrations cannot be loaded', () => {
    http.expectOne(repositoriesUrl).flush({ repositories: [] });
    http.expectOne(integrationsUrl).flush(null, { status: 500, statusText: 'Server Error' });
    fixture.detectChanges();

    expect(page().querySelector('app-error-panel')?.textContent).toContain(
      'We couldn’t load this project’s integrations.',
    );

    (page().querySelector('app-error-panel button') as HTMLButtonElement).click();
    loadPage([]);

    expect(connectButtons().length).toBe(2);
  });

  it('loads integrations before the project repositories endpoint is available', () => {
    http.expectOne(integrationsUrl).flush([github]);
    http.expectOne(repositoriesUrl).flush(null, { status: 404, statusText: 'Not Found' });
    fixture.detectChanges();

    expect(page().querySelector('app-error-panel')).toBeNull();
    expect(page().querySelector('[data-status="active"]')?.textContent?.trim()).toBe('Connected');
  });

  it('links a repository and shows it', () => {
    loadPage([github]);

    submitRepository('himson2006/test');
    const request = http.expectOne(`${integrationsUrl}/github/repository`);
    expect(request.request.method).toBe('PUT');
    expect(request.request.body).toEqual({ fullName: 'himson2006/test' });
    request.flush({
      id: linkedRepository.id,
      name: 'test',
      url: linkedRepository.repositoryUrl,
      provider: 'github',
      defaultBranch: 'main',
    });
    fixture.detectChanges();

    expect(page().querySelector('.action-notice')?.textContent).toContain(
      'Linked himson2006/test to this project.',
    );
    expect(page().querySelector('.linked-repository')?.textContent).toContain('himson2006/test');
  });

  it('links a repository on the branch the user chose', () => {
    loadPage([github]);

    const branch = page().querySelector('#branch-github') as HTMLInputElement;
    branch.value = ' develop ';
    branch.dispatchEvent(new Event('input'));
    submitRepository('himson2006/test');
    const request = http.expectOne(`${integrationsUrl}/github/repository`);
    expect(request.request.body).toEqual({ fullName: 'himson2006/test', branch: 'develop' });
    request.flush({
      id: linkedRepository.id,
      name: 'test',
      url: linkedRepository.repositoryUrl,
      provider: 'github',
      defaultBranch: 'develop',
    });
    fixture.detectChanges();

    expect(page().querySelector('.linked-repository')?.textContent).toContain('(develop)');
  });

  it('says when the chosen branch does not exist', () => {
    loadPage([github]);

    const branch = page().querySelector('#branch-github') as HTMLInputElement;
    branch.value = 'no-such-branch';
    branch.dispatchEvent(new Event('input'));
    submitRepository('himson2006/test');
    http
      .expectOne(`${integrationsUrl}/github/repository`)
      .flush({ title: 'Not found' }, { status: 404, statusText: 'Not Found' });
    fixture.detectChanges();

    expect(page().textContent).toContain(
      'Branch “no-such-branch” wasn’t found in himson2006/test.',
    );
  });

  it('shows the linked branch in the branch field', () => {
    loadPage([github], [{ ...linkedRepository, defaultBranch: 'develop' }]);

    expect((page().querySelector('#branch-github') as HTMLInputElement).value).toBe('develop');
  });

  it('rejects a name that is not owner/name without calling the server', () => {
    loadPage([github]);

    submitRepository('just-a-name');

    expect(page().querySelector('.field-error')?.textContent).toContain('owner/name');
  });

  it('explains a repository the connected account cannot see', () => {
    loadPage([github]);

    submitRepository('someone/private');
    http
      .expectOne(`${integrationsUrl}/github/repository`)
      .flush(
        { detail: 'Repository not found or not accessible' },
        { status: 400, statusText: 'Bad Request' },
      );
    fixture.detectChanges();

    expect(page().querySelector('.action-error')?.textContent).toContain(
      'We couldn’t link someone/private. Check the name and that your GitHub account can see it.',
    );
  });

  it('disconnects only after the user confirms', () => {
    loadPage([github], [linkedRepository]);
    const disconnectButton = () =>
      page().querySelector<HTMLButtonElement>('.provider-actions .secondary-button');

    disconnectButton()!.click();
    fixture.detectChanges();
    expect(page().querySelector('.disconnect-confirm')?.textContent).toContain(
      'Disconnect GitHub?',
    );

    page().querySelector<HTMLButtonElement>('.disconnect-confirm .secondary-button')!.click();
    fixture.detectChanges();
    expect(page().querySelector('.disconnect-confirm')).toBeNull();

    disconnectButton()!.click();
    fixture.detectChanges();
    page().querySelector<HTMLButtonElement>('.disconnect-confirm .danger-button')!.click();
    const request = http.expectOne(`${integrationsUrl}/github`);
    expect(request.request.method).toBe('DELETE');
    request.flush(null, { status: 204, statusText: 'No Content' });
    fixture.detectChanges();

    expect(page().querySelector('[data-status="inactive"]')?.textContent?.trim()).toBe(
      'Disconnected',
    );
    expect(page().querySelector('.link-form')).toBeNull();
    expect(page().querySelector('.action-notice')?.textContent).toContain('Disconnected GitHub.');
    expect(connectButtons()[0].textContent?.trim()).toBe('Connect GitHub');
  });
});
