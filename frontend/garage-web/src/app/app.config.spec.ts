import { TestBed } from '@angular/core/testing';
import { Store } from '@ngrx/store';

import { appConfig } from './app.config';

describe('appConfig', () => {
  it('provides the NgRx root store', () => {
    TestBed.configureTestingModule({ providers: appConfig.providers });

    expect(TestBed.inject(Store)).toBeTruthy();
  });
});
