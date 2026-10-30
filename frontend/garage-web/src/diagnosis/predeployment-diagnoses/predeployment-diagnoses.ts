import { HttpErrorResponse } from '@angular/common/http';
import {
  Component,
  computed,
  DestroyRef,
  effect,
  ElementRef,
  inject,
  OnInit,
  signal,
  viewChild,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute } from '@angular/router';
import { distinctUntilChanged, finalize, map } from 'rxjs';

import {
  DIAGNOSIS_DASHBOARD_FIXTURE,
  DIAGNOSIS_ANALYZED_COMPONENTS_FIXTURE,
  DIAGNOSIS_FINDINGS_FIXTURE,
  DIAGNOSIS_RECENT_RUNS_FIXTURE,
} from './diagnosis-dashboard.fixture';
import { DiagnosisFindingViewModel } from './diagnosis-dashboard.types';
import {
  DiagnosisSeverityFilter,
  DiagnosisSeverityFilters,
} from './components/diagnosis-severity-filters/diagnosis-severity-filters';
import { DiagnosisFindingsList } from './components/diagnosis-findings-list/diagnosis-findings-list';
import {
  DiagnosisToolbar,
  DiagnosisToolbarChange,
} from './components/diagnosis-toolbar/diagnosis-toolbar';
import { DiagnosisLatestSummary } from './components/diagnosis-latest-summary/diagnosis-latest-summary';
import { DiagnosisSummary } from './components/diagnosis-summary/diagnosis-summary';
import { DiagnosisRecentRuns } from './components/diagnosis-recent-runs/diagnosis-recent-runs';
import { DiagnosisComponentsAnalyzed } from './components/diagnosis-components-analyzed/diagnosis-components-analyzed';
import { DiagnosisService } from '../../shared/data-access/diagnosis/diagnosis.service';
import { toUserMessage } from '../../core/http/api-error-message';

@Component({
  selector: 'app-predeployment-diagnoses-page',
  imports: [
    DiagnosisToolbar,
    DiagnosisLatestSummary,
    DiagnosisSummary,
    DiagnosisSeverityFilters,
    DiagnosisFindingsList,
    DiagnosisRecentRuns,
    DiagnosisComponentsAnalyzed,
  ],
  templateUrl: './predeployment-diagnoses.html',
  styleUrl: './predeployment-diagnoses.scss',
})
export class PredeploymentDiagnosesPage implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly destroyRef = inject(DestroyRef);
  private readonly diagnosisService = inject(DiagnosisService);
  private readonly diagnosisDialog = viewChild<ElementRef<HTMLDialogElement>>('diagnosisDialog');

  readonly maxGoalLength = 2000;
  readonly dashboard = DIAGNOSIS_DASHBOARD_FIXTURE;
  readonly search = signal('');
  readonly severity = signal('');
  readonly component = signal('');
  readonly sort = signal('latest');
  readonly projectId = signal('');
  readonly dialogOpen = signal(false);
  readonly goal = signal('');
  readonly goalTouched = signal(false);
  readonly submitting = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly createdDiagnosis = signal<unknown | null>(null);
  readonly goalValid = computed(
    () => this.goal().trim().length > 0 && this.goal().length <= this.maxGoalLength,
  );
  readonly selectedSeverity = signal<DiagnosisSeverityFilter>('ALL');
  readonly findings = DIAGNOSIS_FINDINGS_FIXTURE;
  readonly recentRuns = DIAGNOSIS_RECENT_RUNS_FIXTURE;
  readonly analyzedComponents = DIAGNOSIS_ANALYZED_COMPONENTS_FIXTURE;
  readonly severityCounts = computed(() => ({
    ALL: this.findings.length,
    CRITICAL: this.countBySeverity('CRITICAL'),
    HIGH: this.countBySeverity('HIGH'),
    MEDIUM: this.countBySeverity('MEDIUM'),
    LOW: this.countBySeverity('LOW'),
  }));
  readonly filteredFindings = computed(() => {
    const severity = this.selectedSeverity();
    const search = this.search().trim().toLowerCase();
    const component = this.component();

    return this.findings.filter((finding) => {
      const matchesSeverity = severity === 'ALL' || finding.severity === severity;
      const matchesComponent = !component || finding.component === this.componentLabel(component);
      const matchesSearch =
        !search ||
        [finding.title, finding.description, finding.category, finding.component]
          .join(' ')
          .toLowerCase()
          .includes(search);
      return matchesSeverity && matchesComponent && matchesSearch;
    });
  });

  constructor() {
    effect(() => {
      const dialog = this.diagnosisDialog()?.nativeElement;
      if (dialog && !dialog.open && typeof dialog.showModal === 'function') {
        dialog.showModal();
      }
    });
  }

  ngOnInit(): void {
    this.route.paramMap
      .pipe(
        map((params) => params.get('projectId') ?? ''),
        distinctUntilChanged(),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe((projectId) => this.projectId.set(projectId));
  }

  updateToolbar(change: DiagnosisToolbarChange): void {
    this[change.key].set(change.value);
  }

  openDiagnosisDialog(): void {
    this.goal.set('');
    this.goalTouched.set(false);
    this.errorMessage.set(null);
    this.dialogOpen.set(true);
  }

  closeDiagnosisDialog(): void {
    this.dialogOpen.set(false);
  }

  updateGoal(event: Event): void {
    if (event.target instanceof HTMLTextAreaElement) {
      this.goal.set(event.target.value);
      this.errorMessage.set(null);
    }
  }

  submitDiagnosis(event: Event): void {
    event.preventDefault();
    this.goalTouched.set(true);

    if (!this.goalValid() || this.submitting()) return;

    const projectId = this.projectId();
    if (!projectId) {
      this.errorMessage.set('The project could not be identified. Please try again.');
      return;
    }

    this.errorMessage.set(null);
    this.submitting.set(true);
    this.diagnosisService
      .createProjectDiagnosis(projectId, this.goal())
      .pipe(finalize(() => this.submitting.set(false)))
      .subscribe({
        next: (diagnosis) => {
          this.createdDiagnosis.set(diagnosis);
          this.closeDiagnosisDialog();
        },
        error: (error: unknown) => this.errorMessage.set(this.createErrorMessage(error)),
      });
  }

  setSeverityFilter(severity: DiagnosisSeverityFilter): void {
    this.selectedSeverity.set(severity);
  }

  private countBySeverity(severity: DiagnosisFindingViewModel['severity']): number {
    return this.findings.filter((finding) => finding.severity === severity).length;
  }

  private componentLabel(value: string): string {
    return value === 'project-service'
      ? 'Project Service'
      : value === 'web-client'
        ? 'Web Client'
        : 'Database';
  }

  private createErrorMessage(error: unknown): string {
    if (error instanceof HttpErrorResponse) {
      const payload: unknown = error.error;
      if (
        typeof payload === 'object' &&
        payload !== null &&
        'detail' in payload &&
        typeof payload.detail === 'string' &&
        payload.detail.trim()
      ) {
        return payload.detail;
      }
    }

    return toUserMessage(
      error,
      'Unable to start the diagnosis. Please review the goal and try again.',
    );
  }
}
