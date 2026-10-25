import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { HttpUserApiClient } from './user-api-client';

describe('HttpUserApiClient', () => {
  it('provisions the current user through the gateway', () => {
    TestBed.configureTestingModule({
      providers: [HttpUserApiClient, provideHttpClient(), provideHttpClientTesting()],
    });
    const client = TestBed.inject(HttpUserApiClient);
    const http = TestBed.inject(HttpTestingController);
    const user = { id: 'garage-user-id', email: 'user@example.com', displayName: 'Garage User' };

    let result: typeof user | undefined;
    client.provisionCurrentUser().subscribe((value) => (result = value));

    const request = http.expectOne('/api/v1/users/me');
    expect(request.request.method).toBe('PUT');
    expect(request.request.body).toBeNull();
    request.flush(user);
    expect(result).toEqual(user);
    http.verify();
  });
});
