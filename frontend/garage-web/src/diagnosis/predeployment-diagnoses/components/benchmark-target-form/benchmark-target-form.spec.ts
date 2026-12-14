import { ComponentFixture, TestBed } from '@angular/core/testing';
import { BenchmarkTargetForm } from './benchmark-target-form';

const repoId = '00000000-0000-4000-8000-000000000001';
const otherRepoId = '00000000-0000-4000-8000-000000000002';
const componentId = '11111111-1111-4111-8111-111111111111';

describe('BenchmarkTargetForm', () => {
  let fixture: ComponentFixture<BenchmarkTargetForm>;
  beforeEach(async () => {
    await TestBed.configureTestingModule({ imports: [BenchmarkTargetForm] }).compileComponents();
    fixture = TestBed.createComponent(BenchmarkTargetForm);
    fixture.componentRef.setInput('repositories', [
      {
        id: repoId,
        name: 'Garage',
        repositoryUrl: 'https://example.com/garage',
        provider: 'github',
        defaultBranch: 'main',
      },
      {
        id: otherRepoId,
        name: 'Other',
        repositoryUrl: 'https://example.com/other',
        provider: 'github',
        defaultBranch: 'develop',
      },
    ]);
    fixture.componentRef.setInput('components', [
      {
        id: componentId,
        name: 'slow-orders-api',
        repositoryId: repoId,
        sourcePath: 'samples/slow-orders-api',
      },
      {
        id: '22222222-2222-4222-8222-222222222222',
        name: 'Other API',
        repositoryId: otherRepoId,
        sourcePath: 'api',
      },
    ]);
    fixture.detectChanges();
  });
  function edit(id: string, value: string, kind = 'input'): void {
    const element = fixture.nativeElement.querySelector(`#${id}`) as HTMLInputElement;
    element.value = value;
    element.dispatchEvent(new Event(kind, { bubbles: true }));
    fixture.detectChanges();
  }
  function enable(): void {
    fixture.nativeElement.querySelector('input[type=checkbox]').click();
    fixture.detectChanges();
  }
  function configure(): void {
    enable();
    edit('benchmark-repository', repoId, 'change');
    edit('benchmark-component', componentId, 'change');
    edit('benchmark-port', '8000');
    edit('benchmark-healthPath', '/health');
    edit('benchmark-testCommand', 'python\n-m\nunittest\n-q');
    edit('benchmark-request-0-path', '/customers/17/orders');
  }
  it('starts with benchmarking off and explains that results are not measured', () => {
    expect(fixture.componentInstance.target()).toBeUndefined();
    expect(fixture.componentInstance.check()).toBe(true);
    expect(fixture.nativeElement.textContent).toContain('Not measured');
  });
  it('shows only the selected repository’s components and suggests the source path', () => {
    enable();
    edit('benchmark-repository', repoId, 'change');
    const select = fixture.nativeElement.querySelector('#benchmark-component') as HTMLSelectElement;
    expect(select.textContent).toContain('slow-orders-api');
    expect(select.textContent).not.toContain('Other API');
    edit('benchmark-component', componentId, 'change');
    expect(
      (fixture.nativeElement.querySelector('#benchmark-contextPath') as HTMLInputElement).value,
    ).toBe('samples/slow-orders-api');
    expect((fixture.nativeElement.querySelector('#benchmark-ref') as HTMLInputElement).value).toBe(
      'main',
    );
  });
  it('produces the chosen component target with argument-array tests and numeric fields', () => {
    configure();
    expect(fixture.componentInstance.check()).toBe(true);
    expect(fixture.componentInstance.target()).toEqual({
      repositoryId: repoId,
      componentId,
      ref: 'main',
      contextPath: 'samples/slow-orders-api',
      dockerfile: 'Dockerfile',
      port: 8000,
      healthPath: '/health',
      testCommand: ['python', '-m', 'unittest', '-q'],
      requests: [{ method: 'GET', path: '/customers/17/orders', expectStatus: 200, weight: 1 }],
    });
  });
  it.each([
    ['benchmark-port', '0', 'whole-number port'],
    ['benchmark-port', '8000.5', 'whole-number port'],
    ['benchmark-healthPath', 'health', 'Start the health path'],
    ['benchmark-contextPath', '../outside', 'path inside the repository'],
    ['benchmark-dockerfile', '/Dockerfile', 'path inside the repository'],
    ['benchmark-ref', '-main', 'cannot start with -'],
    ['benchmark-testCommand', 'python\n\n-q', 'without empty lines'],
    ['benchmark-request-0-path', 'orders', 'Start the request path'],
    ['benchmark-request-0-expectStatus', '600', '100 to 599'],
    ['benchmark-request-0-weight', '0', '1 to 100'],
    ['benchmark-request-0-body', '{oops', 'valid JSON'],
  ])('blocks invalid %s values with a field error', (id, value, message) => {
    configure();
    edit(id, value);
    expect(fixture.componentInstance.check()).toBe(false);
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain(message);
    expect(fixture.nativeElement.querySelector(`#${id}`).getAttribute('aria-invalid')).toBe('true');
    expect(fixture.componentInstance.target()).toBeUndefined();
  });
  it('supports manual setup without attaching a component ID', () => {
    configure();
    edit('benchmark-component', '', 'change');
    expect(fixture.componentInstance.target()?.componentId).toBeUndefined();
    expect(fixture.componentInstance.target()?.contextPath).toBe('.');
  });
  it('clears component and service-specific settings when the repository changes', () => {
    configure();
    edit('benchmark-repository', otherRepoId, 'change');
    expect(fixture.componentInstance.componentId()).toBe('');
    expect(fixture.componentInstance.values().port).toBe('');
    expect(fixture.componentInstance.values().ref).toBe('develop');
    expect(fixture.componentInstance.target()).toBeUndefined();
  });
  it('drops the target when benchmarking is turned off', () => {
    configure();
    enable();
    expect(fixture.componentInstance.target()).toBeUndefined();
    expect(fixture.componentInstance.check()).toBe(true);
  });
  it('explains missing repositories and blocks benchmark submission', () => {
    fixture.componentRef.setInput('repositories', []);
    enable();
    expect(fixture.nativeElement.textContent).toContain('Link a repository');
    expect(fixture.componentInstance.check()).toBe(false);
  });
  it('adds and removes requests and parses optional JSON bodies', () => {
    configure();
    const buttons = Array.from(
      fixture.nativeElement.querySelectorAll('button') as NodeListOf<HTMLButtonElement>,
    );
    const button = buttons.find((button) => button.textContent?.includes('Add request'))!;
    button.click();
    fixture.detectChanges();
    edit('benchmark-request-1-method', 'POST', 'change');
    edit('benchmark-request-1-path', '/orders');
    edit('benchmark-request-1-body', '{"customerId":17}');
    expect(fixture.componentInstance.target()?.requests[1].body).toEqual({ customerId: 17 });
    const remove = Array.from(
      fixture.nativeElement.querySelectorAll('button') as NodeListOf<HTMLButtonElement>,
    ).find((button) => button.textContent?.includes('Remove request 2'))!;
    remove.click();
    fixture.detectChanges();
    expect(fixture.componentInstance.target()?.requests.length).toBe(1);
  });
  it('refuses a component removed from the loaded project', () => {
    configure();
    fixture.componentRef.setInput('components', []);
    fixture.detectChanges();
    expect(fixture.componentInstance.check()).toBe(false);
    expect(fixture.componentInstance.target()).toBeUndefined();
  });
  it('limits the workload form to 5 requests', () => {
    configure();
    for (let i = 1; i < 5; i++) {
      const add = Array.from(
        fixture.nativeElement.querySelectorAll('button') as NodeListOf<HTMLButtonElement>,
      ).find((button) => button.textContent?.includes('Add request'))!;
      add.click();
      fixture.detectChanges();
    }
    const add = Array.from(
      fixture.nativeElement.querySelectorAll('button') as NodeListOf<HTMLButtonElement>,
    ).find((button) => button.textContent?.includes('Add request'))!;
    expect(add.disabled).toBe(true);
    expect(fixture.componentInstance.requests()).toHaveLength(5);
  });

  it('clears the target if the selected repository is removed', () => {
    configure();
    fixture.componentRef.setInput('repositories', []);
    fixture.detectChanges();
    expect(fixture.componentInstance.check()).toBe(false);
    expect(fixture.componentInstance.target()).toBeUndefined();
  });
});
