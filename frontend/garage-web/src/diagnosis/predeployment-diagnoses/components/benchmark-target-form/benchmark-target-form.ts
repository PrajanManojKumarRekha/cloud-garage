import { Component, computed, input, signal } from '@angular/core';
import {
  SandboxTarget,
  SandboxWorkloadRequest,
} from '../../../../shared/data-access/diagnosis/diagnosis.types';
import {
  ProjectComponentDto,
  RepositoryDto,
} from '../../../../shared/data-access/project/project.types';

type Field = 'ref' | 'contextPath' | 'dockerfile' | 'port' | 'healthPath' | 'testCommand';
interface RequestDraft {
  method: string;
  path: string;
  expectStatus: string;
  weight: string;
  body: string;
}
const newRequest = (): RequestDraft => ({
  method: 'GET',
  path: '',
  expectStatus: '200',
  weight: '1',
  body: '',
});
const relativePath = /^(?!\/)(?!.*(^|\/)\.\.(\/|$))[A-Za-z0-9._@+/-]+$/;
const urlPath = /^\/[^\s]*$/;
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const methods = ['GET', 'POST', 'PUT', 'PATCH', 'DELETE'] as const;

@Component({
  selector: 'app-benchmark-target-form',
  templateUrl: './benchmark-target-form.html',
  styleUrl: './benchmark-target-form.scss',
})
export class BenchmarkTargetForm {
  readonly repositories = input<RepositoryDto[]>([]);
  readonly components = input<ProjectComponentDto[]>([]);
  readonly disabled = input(false);
  readonly enabled = signal(false);
  readonly repositoryId = signal('');
  readonly componentId = signal('');
  readonly touched = signal<Record<string, boolean>>({});
  readonly submitted = signal(false);
  readonly values = signal<Record<Field, string>>({
    ref: '',
    contextPath: '.',
    dockerfile: 'Dockerfile',
    port: '',
    healthPath: '',
    testCommand: '',
  });
  readonly maxRequests = 5;
  readonly requests = signal<RequestDraft[]>([newRequest()]);
  readonly methods = methods;
  readonly requestFields = ['path', 'expectStatus', 'weight', 'body'] as const;
  readonly fields: { key: Field; label: string; placeholder: string }[] = [
    { key: 'ref', label: 'Branch, tag or commit', placeholder: 'Repository default' },
    { key: 'contextPath', label: 'Build folder', placeholder: 'samples/slow-orders-api' },
    { key: 'dockerfile', label: 'Dockerfile', placeholder: 'Dockerfile' },
    { key: 'port', label: 'Container port', placeholder: '8000' },
    { key: 'healthPath', label: 'Health path', placeholder: '/health' },
    {
      key: 'testCommand',
      label: 'Correctness-test command',
      placeholder: 'python\n-m\nunittest\n-q',
    },
  ];
  readonly availableComponents = computed(() =>
    this.components().filter(
      (component) => component.repositoryId?.toLowerCase() === this.repositoryId().toLowerCase(),
    ),
  );
  readonly errors = computed(() => {
    const errors: Record<string, string> = {};
    if (!this.enabled()) return errors;
    const values = this.values();
    if (
      !uuid.test(this.repositoryId()) ||
      !this.repositories().some((repo) => repo.id === this.repositoryId())
    ) {
      errors['repositoryId'] = 'Select a repository linked to this project.';
    }
    if (
      this.componentId() &&
      (!uuid.test(this.componentId()) ||
        !this.availableComponents().some((c) => c.id === this.componentId()))
    ) {
      errors['componentId'] =
        'Select a component belonging to this repository, or configure manually.';
    }
    if (values.ref && !/^(?!-)[A-Za-z0-9._/-]{1,255}$/.test(values.ref))
      errors['ref'] =
        'Use a branch, tag or commit of up to 255 characters; it cannot start with -.';
    for (const field of ['contextPath', 'dockerfile'] as const) {
      if (values[field].length > 500 || !relativePath.test(values[field]))
        errors[field] =
          'Use a path inside the repository, up to 500 characters, without spaces or .. segments.';
    }
    if (!integer(values.port, 1, 65535))
      errors['port'] = 'Enter a whole-number port from 1 to 65535.';
    if (!pathValid(values.healthPath))
      errors['healthPath'] =
        'Start the health path with /; use no whitespace and at most 2000 characters.';
    const command = values.testCommand.split('\n');
    if (command.length > 30 || command.some((arg) => arg.length === 0 || arg.length > 1000))
      errors['testCommand'] =
        'Enter 1 to 30 arguments, one per line, without empty lines; each can have up to 1000 characters.';
    if (!this.requests().length || this.requests().length > this.maxRequests)
      errors['requests'] = `Add 1 to ${this.maxRequests} workload requests.`;
    this.requests().forEach((request, index) => {
      const prefix = `requests.${index}`;
      if (!methods.includes(request.method as (typeof methods)[number]))
        errors[`${prefix}.method`] = 'Select a supported HTTP method.';
      if (!pathValid(request.path))
        errors[`${prefix}.path`] =
          'Start the request path with /; use no whitespace and at most 2000 characters.';
      if (!integer(request.expectStatus, 100, 599))
        errors[`${prefix}.expectStatus`] = 'Enter an expected HTTP status from 100 to 599.';
      if (!integer(request.weight, 1, 100))
        errors[`${prefix}.weight`] = 'Enter a traffic weight from 1 to 100.';
      if (request.body.trim()) {
        try {
          JSON.parse(request.body);
        } catch {
          errors[`${prefix}.body`] = 'Enter valid JSON, or leave the body empty.';
        }
      }
    });
    return errors;
  });
  readonly valid = computed(() => Object.keys(this.errors()).length === 0);
  readonly target = computed<SandboxTarget | undefined>(() => {
    if (!this.enabled() || !this.valid()) return undefined;
    const values = this.values();
    return {
      repositoryId: this.repositoryId(),
      ...(this.componentId() ? { componentId: this.componentId() } : {}),
      ...(values.ref ? { ref: values.ref } : {}),
      contextPath: values.contextPath,
      dockerfile: values.dockerfile,
      port: Number(values.port),
      healthPath: values.healthPath,
      testCommand: values.testCommand.split('\n'),
      requests: this.requests().map((request) => ({
        method: request.method as SandboxWorkloadRequest['method'],
        path: request.path,
        expectStatus: Number(request.expectStatus),
        weight: Number(request.weight),
        ...(request.body.trim() ? { body: JSON.parse(request.body) } : {}),
      })),
    };
  });

  toggle(event: Event): void {
    this.enabled.set((event.target as HTMLInputElement).checked);
  }
  selectRepository(event: Event): void {
    this.repositoryId.set(valueOf(event));
    this.componentId.set('');
    this.values.set({
      ref: this.repositories().find((repo) => repo.id === this.repositoryId())?.defaultBranch ?? '',
      contextPath: '.',
      dockerfile: 'Dockerfile',
      port: '',
      healthPath: '',
      testCommand: '',
    });
    this.requests.set([newRequest()]);
    this.touched.set({ repositoryId: true });
    this.submitted.set(false);
  }
  selectComponent(event: Event): void {
    this.componentId.set(valueOf(event));
    this.values.update((values) => ({
      ...values,
      contextPath:
        this.availableComponents().find((c) => c.id === this.componentId())?.sourcePath || '.',
    }));
    this.touch('componentId');
  }
  update(field: Field, event: Event): void {
    this.values.update((values) => ({ ...values, [field]: valueOf(event) }));
  }
  updateRequest(index: number, field: keyof RequestDraft, event: Event): void {
    this.requests.update((requests) =>
      requests.map((request, i) =>
        i === index ? { ...request, [field]: valueOf(event) } : request,
      ),
    );
  }
  addRequest(): void {
    if (this.requests().length < this.maxRequests)
      this.requests.update((requests) => [...requests, newRequest()]);
  }
  removeRequest(index: number): void {
    if (this.requests().length > 1) {
      this.requests.update((requests) => requests.filter((_, i) => i !== index));
      this.touched.set({});
    }
  }
  touch(field: string): void {
    this.touched.update((touched) => ({ ...touched, [field]: true }));
  }
  error(field: string): string | undefined {
    return this.submitted() || this.touched()[field] ? this.errors()[field] : undefined;
  }
  check(): boolean {
    this.submitted.set(true);
    return this.valid();
  }
}
function valueOf(event: Event): string {
  return (event.target as HTMLInputElement).value;
}
function integer(value: string, min: number, max: number): boolean {
  return /^\d+$/.test(value) && Number(value) >= min && Number(value) <= max;
}
function pathValid(value: string): boolean {
  return value.length <= 2000 && urlPath.test(value);
}
