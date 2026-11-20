import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { Sidebar, SidebarEntry } from './sidebar';

@Component({
  imports: [Sidebar],
  template: `<app-sidebar label="Project navigation" heading="Payments" [entries]="entries" />`,
})
class SidebarHost {
  readonly entries: SidebarEntry[] = [
    { kind: 'link', label: 'Overview', link: ['/p', '1'], exact: true, icon: 'grid' },
    {
      kind: 'link',
      label: 'Diagnoses',
      link: ['/p', '1', 'diagnoses', 'history'],
      activeLink: '/p/1/diagnoses',
      icon: 'pulse',
    },
    { kind: 'divider' },
    { kind: 'link', label: 'Settings', link: ['/p', '1', 'settings'], icon: 'gear' },
  ];
}

describe('Sidebar', () => {
  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideRouter([
          { path: 'p/1', component: SidebarHost },
          { path: 'p/1/diagnoses', component: SidebarHost },
          { path: 'p/1/diagnoses/history', component: SidebarHost },
          { path: 'p/1/settings', component: SidebarHost },
        ]),
      ],
    });
  });

  async function render(url: string) {
    const harness = await RouterTestingHarness.create();
    await harness.navigateByUrl(url);
    return harness.routeNativeElement as HTMLElement;
  }

  it('renders a labeled navigation landmark with entries in order and a divider', async () => {
    const element = await render('/p/1');
    const nav = element.querySelector('nav');
    expect(nav?.getAttribute('aria-label')).toBe('Project navigation');
    expect(element.querySelector('.heading')?.textContent).toContain('Payments');
    const items = Array.from(element.querySelectorAll('li'));
    expect(items.map((item) => item.textContent?.trim() || item.getAttribute('role'))).toEqual([
      'Overview',
      'Diagnoses',
      'separator',
      'Settings',
    ]);
    expect(
      Array.from(element.querySelectorAll('a')).map((link) => link.getAttribute('href')),
    ).toEqual(['/p/1', '/p/1/diagnoses/history', '/p/1/settings']);
  });

  it('marks only the current page as active', async () => {
    const element = await render('/p/1');
    const active = element.querySelectorAll('a.active');
    expect(active).toHaveLength(1);
    expect(active[0].textContent).toContain('Overview');
    expect(active[0].getAttribute('aria-current')).toBe('page');
  });

  it('keeps link names in the rail and highlights the active route without a border', async () => {
    const element = await render('/p/1');
    const nav = element.querySelector('nav') as HTMLElement;
    const label = element.querySelector('.label') as HTMLElement;
    const active = element.querySelector('a.active') as HTMLElement;
    const navStyle = getComputedStyle(nav);
    const labelStyle = getComputedStyle(label);

    expect(label.textContent).toBe('Overview');
    expect(labelStyle.display).not.toBe('none');
    expect(labelStyle.visibility).not.toBe('hidden');
    expect(labelStyle.opacity).toBe('0');
    expect(labelStyle.maxWidth).toBe('0px');
    expect(navStyle.width).toBe('3.5rem');
    expect(navStyle.borderTopStyle).toBe('none');
    expect(active.classList.contains('active')).toBe(true);
  });

  it('does not mark an exact-match parent link active on child pages', async () => {
    const element = await render('/p/1/settings');
    const links = Array.from(element.querySelectorAll('a'));
    expect(links[0].classList.contains('active')).toBe(false);
    expect(links[0].hasAttribute('aria-current')).toBe(false);
    expect(links[1].classList.contains('active')).toBe(false);
    expect(links[1].hasAttribute('aria-current')).toBe(false);
    expect(links[2].classList.contains('active')).toBe(true);
    expect(links[2].getAttribute('aria-current')).toBe('page');
  });

  it.each(['/p/1/diagnoses/history', '/p/1/diagnoses', '/p/1/diagnoses?diagnosis=run-1'])(
    'keeps Diagnosis active at %s',
    async (url) => {
      const element = await render(url);
      const diagnosis = element.querySelectorAll('a.active');
      expect(diagnosis).toHaveLength(1);
      expect(diagnosis[0].textContent).toContain('Diagnoses');
      expect(diagnosis[0].getAttribute('href')).toBe('/p/1/diagnoses/history');
      expect(diagnosis[0].getAttribute('aria-current')).toBe('page');
    },
  );
});
