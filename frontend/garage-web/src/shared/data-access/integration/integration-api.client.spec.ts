import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { firstValueFrom } from 'rxjs';

import { IntegrationDto, RepositoryDto } from '../project/project.types';
import { IntegrationApiClient } from './integration-api.client';
import { LinkedRepository } from './integration.types';

describe('IntegrationApiClient', () => {
  const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
  const base = `/api/v1/projects/${projectId}/integrations`;
  const repository: RepositoryDto = {
    id: '5e0a4d2c-8f0b-4c55-9a51-3f3f0ad3b8f1',
    name: 'project1',
    repositoryUrl: 'https://github.com/example/project1',
    provider: 'github',
    defaultBranch: 'master',
  };
  const integration: IntegrationDto = {
    id: 'b6f1c1de-8c55-4a43-9a43-6a2f3e1c9d10',
    integrationType: 'source_control',
    provider: 'github',
    externalResourceId: 'octo/app',
    status: 'active',
  };

  let client: IntegrationApiClient;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    client = TestBed.inject(IntegrationApiClient);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('lists the project integrations', async () => {
    const result = firstValueFrom(client.listIntegrations(projectId));
    const request = http.expectOne(base);
    expect(request.request.method).toBe('GET');
    request.flush([integration]);
    await expect(result).resolves.toEqual([integration]);
  });

  it('lists the project repositories', async () => {
    const result = firstValueFrom(client.listRepositories(projectId));
    const request = http.expectOne(`${base}/repositories`);
    expect(request.request.method).toBe('GET');
    request.flush({ repositories: [repository] });
    await expect(result).resolves.toEqual([repository]);
  });

  it('starts authorization and returns the provider URL', async () => {
    const result = firstValueFrom(client.startAuthorization(projectId, 'bitbucket'));
    const request = http.expectOne(`${base}/bitbucket/authorize`);
    expect(request.request.method).toBe('POST');
    expect(request.request.body).toBeNull();
    request.flush({ authorizationUrl: 'https://bitbucket.org/site/oauth2/authorize?state=s' });
    await expect(result).resolves.toEqual({
      authorizationUrl: 'https://bitbucket.org/site/oauth2/authorize?state=s',
    });
  });

  it('posts the code and state back to complete authorization', async () => {
    const result = firstValueFrom(
      client.completeAuthorization(projectId, 'github', 'c0de', 'st4te'),
    );
    const request = http.expectOne(`${base}/github/callback`);
    expect(request.request.method).toBe('POST');
    expect(request.request.body).toEqual({ code: 'c0de', state: 'st4te' });
    request.flush(integration);
    await expect(result).resolves.toEqual(integration);
  });

  it('links a repository by its full name', async () => {
    const linked: LinkedRepository = {
      id: '5d0f8e2a-3b1c-4f6e-9a7d-2c4b6e8f0a12',
      name: 'octo/app',
      url: 'https://github.com/octo/app',
      provider: 'github',
      defaultBranch: 'main',
    };
    const result = firstValueFrom(client.linkRepository(projectId, 'github', 'octo/app'));
    const request = http.expectOne(`${base}/github/repository`);
    expect(request.request.method).toBe('PUT');
    expect(request.request.body).toEqual({ fullName: 'octo/app' });
    request.flush(linked);
    await expect(result).resolves.toEqual(linked);
  });

  it('sends the chosen branch with the repository', async () => {
    const result = firstValueFrom(
      client.linkRepository(projectId, 'bitbucket', 'ws/app', 'develop'),
    );
    const request = http.expectOne(`${base}/bitbucket/repository`);
    expect(request.request.body).toEqual({ fullName: 'ws/app', branch: 'develop' });
    request.flush({
      id: 'r',
      name: 'app',
      url: 'u',
      provider: 'bitbucket',
      defaultBranch: 'develop',
    });
    await result;
  });

  it('disconnects a provider', async () => {
    const result = firstValueFrom(client.disconnect(projectId, 'github'));
    const request = http.expectOne(`${base}/github`);
    expect(request.request.method).toBe('DELETE');
    request.flush(null, { status: 204, statusText: 'No Content' });
    await expect(result).resolves.toBeNull();
  });
});
