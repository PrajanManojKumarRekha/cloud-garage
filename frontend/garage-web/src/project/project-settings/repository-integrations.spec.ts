import { ComponentFixture, TestBed } from '@angular/core/testing';

import { RepositoryIntegrationsPage } from './repository-integrations';

describe('RepositoryIntegrationsPage', () => {
  let fixture: ComponentFixture<RepositoryIntegrationsPage>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [RepositoryIntegrationsPage],
    }).compileComponents();

    fixture = TestBed.createComponent(RepositoryIntegrationsPage);
    fixture.detectChanges();
  });

  it('renders GitHub and Bitbucket repository connection entries', () => {
    const element = fixture.nativeElement as HTMLElement;
    const buttons = Array.from(element.querySelectorAll('button'));

    expect(element.textContent).toContain('Connect external services to this project.');
    expect(buttons.map((button) => button.textContent?.trim())).toEqual([
      'Connect GitHub',
      'Connect Bitbucket',
    ]);
  });

  it('emits the selected provider without starting an OAuth flow', () => {
    const emitted: string[] = [];
    fixture.componentInstance.connectRequested.subscribe((provider) => emitted.push(provider));

    fixture.nativeElement.querySelectorAll('button')[0].click();
    fixture.nativeElement.querySelectorAll('button')[1].click();

    expect(emitted).toEqual(['github', 'bitbucket']);
  });
});
