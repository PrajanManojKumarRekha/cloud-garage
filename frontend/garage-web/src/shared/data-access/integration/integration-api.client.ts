import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { IntegrationDto, RepositoryDto } from '../project/project.types';
import { AuthorizationUrlResponse, LinkedRepository, OAuthProvider } from './integration.types';

@Injectable({ providedIn: 'root' })
export class IntegrationApiClient {
  private readonly http = inject(HttpClient);

  // Integrations live under /api/v1/projects/**, which the gateway routes to the Project Service.
  private readonly baseUrl = '/api/v1/projects';

  listIntegrations(projectId: string): Observable<IntegrationDto[]> {
    return this.http.get<IntegrationDto[]>(this.integrationsUrl(projectId));
  }

  listRepositories(projectId: string): Observable<RepositoryDto[]> {
    return this.http.get<RepositoryDto[]>(
      `${this.baseUrl}/${encodeURIComponent(projectId)}/repositories`,
    );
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
  ): Observable<LinkedRepository> {
    return this.http.put<LinkedRepository>(
      `${this.integrationsUrl(projectId)}/${provider}/repository`,
      { fullName },
    );
  }

  disconnect(projectId: string, provider: OAuthProvider): Observable<void> {
    return this.http.delete<void>(`${this.integrationsUrl(projectId)}/${provider}`);
  }

  private integrationsUrl(projectId: string): string {
    return `${this.baseUrl}/${encodeURIComponent(projectId)}/integrations`;
  }
}
