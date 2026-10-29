import { provideRouter } from '@angular/router';
import { TestBed } from '@angular/core/testing';

import { ProjectSettingsPage } from './project-settings';

describe('ProjectSettingsPage', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ProjectSettingsPage],
      providers: [provideRouter([])],
    }).compileComponents();
  });

  it('renders the project settings destinations', () => {
    const fixture = TestBed.createComponent(ProjectSettingsPage);
    fixture.detectChanges();

    const links = Array.from(
      fixture.nativeElement.querySelectorAll('nav a'),
    ) as HTMLAnchorElement[];

    expect(links.map((link) => link.textContent?.trim())).toEqual(['General', 'Integrations']);
    expect(links[0].getAttribute('href')).toBe('/');
    expect(links[1].getAttribute('href')).toBe('/integrations');
  });
});
