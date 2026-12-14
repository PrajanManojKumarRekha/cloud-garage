import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { PublicShell } from './public-shell';

@Component({
  selector: 'app-public-shell-probe',
  template: '<p>probe</p>',
})
class ProbePage {}

describe('PublicShell', () => {
  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideRouter([
          {
            path: '',
            component: PublicShell,
            children: [
              { path: '', pathMatch: 'full', data: { flush: true }, component: ProbePage },
              { path: 'padded', component: ProbePage },
            ],
          },
        ]),
      ],
    });
  });

  it('applies .flush only when the leaf route sets data.flush', async () => {
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/');
    expect(harness.routeNativeElement?.classList.contains('flush')).toBe(true);

    await harness.navigateByUrl('/padded');
    expect(harness.routeNativeElement?.classList.contains('flush')).toBe(false);
  });
});
