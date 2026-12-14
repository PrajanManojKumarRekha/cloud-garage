import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { AuthService } from '@auth0/auth0-angular';
import { BehaviorSubject } from 'rxjs';

import { App } from './app';

describe('App', () => {
  let isAuthenticated$: BehaviorSubject<boolean>;

  beforeEach(async () => {
    isAuthenticated$ = new BehaviorSubject(false);

    await TestBed.configureTestingModule({
      imports: [App],
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: { isAuthenticated$, logout: vi.fn() } },
      ],
    }).compileComponents();
  });

  it('should create the app', () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance;
    expect(app).toBeTruthy();
  });

  it('should render the application brand', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelector('.brand')?.getAttribute('aria-label')).toBe('Cloud Garage home');
  });

  it('should expose and toggle the mobile navigation menu', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const compiled = fixture.nativeElement as HTMLElement;
    const menuToggle = compiled.querySelector<HTMLButtonElement>('.menu-toggle');
    const navigation = compiled.querySelector<HTMLElement>('#primary-navigation');

    expect(menuToggle?.getAttribute('aria-expanded')).toBe('false');
    expect(navigation?.classList.contains('open')).toBe(false);

    menuToggle?.click();
    fixture.detectChanges();

    expect(menuToggle?.getAttribute('aria-expanded')).toBe('true');
    expect(navigation?.classList.contains('open')).toBe(true);

    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
    fixture.detectChanges();

    expect(menuToggle?.getAttribute('aria-expanded')).toBe('false');
    expect(navigation?.classList.contains('open')).toBe(false);
  });
  it('offers sign-in and hides protected links when signed out', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const compiled = fixture.nativeElement as HTMLElement;

    expect(compiled.querySelector('.dashboard-link')?.textContent).toContain('Sign in');
    expect(compiled.querySelector('a[href="/projects"]')).toBeNull();
    expect(compiled.querySelector('.sign-out')).toBeNull();
  });

  it('shows the workspace links and sign-out once signed in', async () => {
    isAuthenticated$.next(true);
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const compiled = fixture.nativeElement as HTMLElement;

    expect(compiled.querySelector('a[href="/projects"]')).not.toBeNull();
    expect(compiled.querySelector('.sign-out')?.textContent).toContain('Sign out');
    expect(compiled.textContent).not.toContain('Sign in');
  });
});
