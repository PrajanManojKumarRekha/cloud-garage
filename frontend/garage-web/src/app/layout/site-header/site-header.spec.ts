import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { AuthService } from '@auth0/auth0-angular';
import { of } from 'rxjs';

import { SiteHeader } from './site-header';

@Component({ template: '' })
class TestPage {}

describe('SiteHeader', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [SiteHeader],
      providers: [
        provideRouter([
          { path: '', pathMatch: 'full', data: { showPromotion: true }, component: TestPage },
          { path: 'other', component: TestPage },
        ]),
        {
          provide: AuthService,
          useValue: { isAuthenticated$: of(false), logout: vi.fn() },
        },
      ],
    }).compileComponents();
  });

  it('renders the promotion and duplicated decorative star tracks on an enabled route', async () => {
    await TestBed.inject(Router).navigateByUrl('/');
    const fixture = TestBed.createComponent(SiteHeader);
    fixture.detectChanges();

    const element = fixture.nativeElement as HTMLElement;
    const groups = Array.from(element.querySelectorAll('.announcement-star-group'));
    expect(element.querySelectorAll('.announcement-stars .announcement-star')).toHaveLength(56);
    expect(element.querySelectorAll('.announcement-stars svg')).toHaveLength(0);
    expect(element.querySelector('.bird-wings')).toBeNull();
    expect(groups).toHaveLength(4);
    expect(groups[0]?.innerHTML).toBe(groups[1]?.innerHTML);
    expect(groups[2]?.innerHTML).toBe(groups[3]?.innerHTML);
  });

  it('hides the promotion and star animation when route metadata does not enable it', async () => {
    await TestBed.inject(Router).navigateByUrl('/');
    const fixture = TestBed.createComponent(SiteHeader);
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('.announcement')).not.toBeNull();

    await TestBed.inject(Router).navigateByUrl('/other');
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('.announcement')).toBeNull();
    expect(fixture.nativeElement.querySelector('.announcement-stars')).toBeNull();
  });
});
