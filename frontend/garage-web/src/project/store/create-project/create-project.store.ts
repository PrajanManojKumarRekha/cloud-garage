import { computed, Injectable, signal } from '@angular/core';

import { ProjectDraft } from '../../shared/project-types';

interface CreateProjectState {
  draft: ProjectDraft | null;
  saved: boolean;
}

@Injectable()
export class CreateProjectStore {
  private readonly state = signal<CreateProjectState>({
    draft: null,
    saved: false,
  });

  readonly draft = computed(() => this.state().draft);
  readonly saved = computed(() => this.state().saved);

  saveDraft(draft: ProjectDraft): void {
    this.state.set({ draft, saved: true });
  }
}
