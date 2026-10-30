import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { AuthService } from '@auth0/auth0-angular';
import { of } from 'rxjs';

import { SiteHeader } from './site-header';

describe('SiteHeader', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [SiteHeader],
      providers: [
        provideRouter([]),
        {
          provide: AuthService,
          useValue: { isAuthenticated$: of(false), logout: vi.fn() },
        },
      ],
    }).compileComponents();
  });

  it('renders duplicated decorative star tracks instead of bird markup', () => {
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
});
