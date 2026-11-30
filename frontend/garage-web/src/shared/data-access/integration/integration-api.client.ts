import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { map, Observable } from 'rxjs';

import { IntegrationDto, RepositoryDto } from '../project/project.types';
import { AuthorizationUrlResponse, LinkedRepository, OAuthProvider } from './integration.types';

@Injectable({ providedIn: 'root' })
export class IntegrationApiClient {
  private readonly http = inject(HttpClient);

  // The gateway sends /api/v1/projects/*/integrations/** to Repository Integration Service.
  private readonly baseUrl = '/api/v1/projects';

  listIntegrations(projectId: string): Observable<IntegrationDto[]> {
    return this.http.get<IntegrationDto[]>(this.integrationsUrl(projectId));
  }

  listRepositories(projectId: string): Observable<RepositoryDto[]> {
    return this.http
      .get<{ repositories: RepositoryDto[] }>(`${this.integrationsUrl(projectId)}/repositories`)
      .pipe(map((response) => response.repositories));
  }

  startAuthorization(
    projectId: string,
    provider: OAuthProvider,
  ): Observable<AuthorizationUrlResponse> {
    return this.http.post<AuthorizationUrlResponse>(
      `${this.integrationsUrl(projectId)}/${provider}/authorize`,
      null,
    );
  }

  completeAuthorization(
    projectId: string,
    provider: OAuthProvider,
    code: string,
    state: string,
  ): Observable<IntegrationDto> {
    return this.http.post<IntegrationDto>(
      `${this.integrationsUrl(projectId)}/${provider}/callback`,
      { code, state },
    );
  }

  linkRepository(
    projectId: string,
    provider: OAuthProvider,
    fullName: string,
    branch?: string,
  ): Observable<LinkedRepository> {
    // Without a branch the repository's own default branch is linked.
    return this.http.put<LinkedRepository>(
      `${this.integrationsUrl(projectId)}/${provider}/repository`,
      branch ? { fullName, branch } : { fullName },
    );
  }

  disconnect(projectId: string, provider: OAuthProvider): Observable<void> {
    return this.http.delete<void>(`${this.integrationsUrl(projectId)}/${provider}`);
  }

  private integrationsUrl(projectId: string): string {
    return `${this.baseUrl}/${encodeURIComponent(projectId)}/integrations`;
  }
}
