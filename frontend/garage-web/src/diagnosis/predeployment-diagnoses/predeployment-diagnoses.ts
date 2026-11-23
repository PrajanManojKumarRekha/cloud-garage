import { BenchmarkTargetForm } from './components/benchmark-target-form/benchmark-target-form';
import { projectDetailsFeature } from '../../project/store/project-details/project-details.reducer';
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
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Store } from '@ngrx/store';
import {
  catchError,
  distinctUntilChanged,
  EMPTY,
  exhaustMap,
  finalize,
  map,
  of,
  Subject,
  switchMap,
  takeWhile,
  tap,
  timer,
} from 'rxjs';

import {
  toDashboardComponents,
  toDashboardSummary,
  toRecentRuns,
  toRecommendations,
} from './diagnosis-dashboard.mapper';
import { DiagnosisBottleneckFilters } from './components/diagnosis-bottleneck-filters/diagnosis-bottleneck-filters';
import { DiagnosisFindingsList } from './components/diagnosis-findings-list/diagnosis-findings-list';
import {
  DiagnosisToolbar,
  DiagnosisToolbarChange,
} from './components/diagnosis-toolbar/diagnosis-toolbar';
import { DiagnosisWarnings } from './components/diagnosis-warnings/diagnosis-warnings';
import {
  evidenceLevelLabel,
  RecommendationEvidence,
  RecommendationEvidenceState,
} from './components/recommendation-evidence/recommendation-evidence';
import { DiagnosisLatestSummary } from './components/diagnosis-latest-summary/diagnosis-latest-summary';
import { DiagnosisSummary } from './components/diagnosis-summary/diagnosis-summary';
import { DiagnosisRecentRuns } from './components/diagnosis-recent-runs/diagnosis-recent-runs';
import { DiagnosisComponentsAnalyzed } from './components/diagnosis-components-analyzed/diagnosis-components-analyzed';
import { ErrorPanel } from '../../shared/components/ui/error-panel/error-panel';
import { PageHeader } from '../../shared/components/ui/page-header/page-header';
import { selectProjectComponents } from '../../project/store/project-details/project-details.selectors';
import { DiagnosisService } from '../../shared/data-access/diagnosis/diagnosis.service';
import { toUserMessage } from '../../core/http/api-error-message';
import {
  DiagnosisDetail,
  DiagnosisEvidence,
  DiagnosisEvidenceLevel,
  DiagnosisRecommendation,
  DiagnosisRecommendationEvidence,
  DiagnosisResult,
  DiagnosisSummary as DiagnosisRun,
  DiagnosisVariantResult,
  DiagnosisJobStatus,
  DiagnosisStatus,
} from '../../shared/data-access/diagnosis/diagnosis.types';

const TERMINAL_STATUSES: DiagnosisStatus[] = ['COMPLETED', 'FAILED'];
const POLL_INTERVAL_MS = 2000;
const RECENT_RUN_COUNT = 5;

interface LatestCompletedDiagnosis {
  run: DiagnosisRun;
  detail: DiagnosisDetail;
}

interface DraftPayloadField {
  label: string;
  value: string;
}

interface VariantMetricView {
  metric: string;
  median: number;
  variance: number;
}

@Component({
  selector: 'app-predeployment-diagnoses-page',
  imports: [
    BenchmarkTargetForm,
    DiagnosisToolbar,
    DiagnosisLatestSummary,
    DiagnosisSummary,
    DiagnosisBottleneckFilters,
    DiagnosisFindingsList,
    DiagnosisRecentRuns,
    DiagnosisComponentsAnalyzed,
    DiagnosisWarnings,
    ErrorPanel,
    PageHeader,
    RecommendationEvidence,
    RouterLink,
  ],
  templateUrl: './predeployment-diagnoses.html',
  styleUrl: './predeployment-diagnoses.scss',
})
export class PredeploymentDiagnosesPage implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly destroyRef = inject(DestroyRef);
  private readonly store = inject(Store);
  private readonly diagnosisService = inject(DiagnosisService);
  private readonly diagnosisDialog = viewChild<ElementRef<HTMLDialogElement>>('diagnosisDialog');
  private readonly projectComponents = this.store.selectSignal(selectProjectComponents);

  readonly benchmarkForm = viewChild(BenchmarkTargetForm);
  private readonly projectDetails = this.store.selectSignal(projectDetailsFeature.selectDetails);
  readonly benchmarkProject = computed(() => {
    const details = this.projectDetails();
    return details?.project.id === this.projectId() ? details : null;
  });

  readonly maxGoalLength = 2000;
  readonly search = signal('');
  readonly component = signal('');
  readonly sort = signal('rank');
  readonly projectId = signal('');
  readonly hasDiagnosisSelection = signal(false);
  readonly dialogOpen = signal(false);
  readonly goal = signal('');
  readonly goalTouched = signal(false);
  readonly submitting = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly createdDiagnosis = signal<unknown | null>(null);
  readonly selectedDiagnosis = signal<DiagnosisDetail | null>(null);
  readonly selectedGoal = signal('');
  readonly diagnosisSelectionError = signal<string | null>(null);
  readonly confirming = signal(false);
  readonly confirmError = signal<string | null>(null);
  readonly pollingError = signal<string | null>(null);
  readonly expandedRecommendationRanks = signal<ReadonlySet<number>>(new Set<number>());
  readonly diagnosisResult = signal<DiagnosisResult | null>(null);
  readonly resultLoading = signal(false);
  readonly resultError = signal<string | null>(null);
  readonly diagnosisEvidence = signal<DiagnosisEvidence | null>(null);
  readonly evidenceLoading = signal(false);
  readonly evidenceError = signal<string | null>(null);
  // Evidence is secondary to the result: it only ever adds explanation to recommendations that are
  // already shown, so loading it, or failing to, never changes what the result section shows.
  readonly evidenceState = computed<RecommendationEvidenceState>(() =>
    this.evidenceError() !== null ? 'error' : this.diagnosisEvidence() ? 'ready' : 'loading',
  );
  private readonly evidenceByRank = computed(
    () =>
      new Map(
        (this.diagnosisEvidence()?.recommendations ?? []).map((entry) => [entry.rank, entry]),
      ),
  );
  readonly goalValid = computed(
    () => this.goal().trim().length > 0 && this.goal().length <= this.maxGoalLength,
  );
  readonly dashboardStatus = signal<'loading' | 'ready' | 'error'>('loading');
  readonly dashboardError = signal<string | null>(null);
  readonly recentRuns = signal<DiagnosisRun[]>([]);
  readonly latestCompleted = signal<LatestCompletedDiagnosis | null>(null);
  readonly selectedBottleneck = signal('');
  readonly findings = computed(() => {
    const latest = this.latestCompleted();
    return latest ? toRecommendations(latest.run, latest.detail, this.projectComponents()) : [];
  });
  readonly dashboard = computed(() => {
    const latest = this.latestCompleted();
    return latest
      ? toDashboardSummary(latest.run, this.findings(), this.projectComponents().length)
      : null;
  });
  readonly recentRunViews = computed(() => toRecentRuns(this.recentRuns()));
  readonly analyzedComponents = computed(() =>
    toDashboardComponents(this.projectComponents(), this.findings()),
  );
  readonly filteredFindings = computed(() => {
    const bottleneck = this.selectedBottleneck();
    const component = this.component();
    const search = this.search().trim().toLowerCase();

    const matching = this.findings().filter((finding) => {
      const matchesBottleneck = !bottleneck || finding.bottleneckType === bottleneck;
      const matchesComponent = !component || finding.componentId === component;
      const matchesSearch =
        !search ||
        [
          finding.title,
          finding.rationale,
          finding.strategy,
          finding.bottleneckLabel,
          finding.component,
        ]
          .join(' ')
          .toLowerCase()
          .includes(search);
      return matchesBottleneck && matchesComponent && matchesSearch;
    });
    return this.sort() === 'gain'
      ? [...matching].sort((a, b) => b.estimatedGainPercent - a.estimatedGainPercent)
      : matching;
  });
  private readonly selectedDiagnosisIds = new Subject<string | null>();
  private readonly dashboardRequests = new Subject<string>();
  private readonly resultRequests = new Set<string>();
  private readonly evidenceRequests = new Set<string>();

  constructor() {
    effect(() => {
      const dialog = this.diagnosisDialog()?.nativeElement;
      if (dialog && !dialog.open && typeof dialog.showModal === 'function') {
        dialog.showModal();
      }
    });

    this.selectedDiagnosisIds
      .pipe(
        switchMap((diagnosisId) => (diagnosisId ? this.pollDiagnosis(diagnosisId) : EMPTY)),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe((diagnosis) => this.updateSelectedDiagnosis(diagnosis));

    this.dashboardRequests
      .pipe(
        switchMap((projectId) => this.loadDashboard(projectId)),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe();
  }

  ngOnInit(): void {
    this.route.paramMap
      .pipe(
        map((params) => params.get('projectId') ?? ''),
        distinctUntilChanged(),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe((projectId) => {
        const previousProjectId = this.projectId();
        this.projectId.set(projectId);
        if (previousProjectId && previousProjectId !== projectId) {
          this.closeDiagnosisDialog();
          this.clearSelectedDiagnosis();
        }
        if (projectId) {
          this.dashboardRequests.next(projectId);
        }
      });
    // History and Recent runs link here with ?diagnosis=<id> to reopen a past run;
    // going back to the bare address returns to the dashboard.
    this.route.queryParamMap
      .pipe(
        map((params) => params.get('diagnosis')),
        distinctUntilChanged(),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe((diagnosisId) => {
        this.hasDiagnosisSelection.set(!!diagnosisId);
        if (diagnosisId) {
          this.openDiagnosis(diagnosisId);
        } else if (this.selectedDiagnosis()) {
          this.clearSelectedDiagnosis();
          this.reloadDashboard();
        }
      });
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
    const benchmark = this.benchmarkForm();
    if (benchmark && !benchmark.check()) return;
    const sandbox = benchmark?.target();

    const projectId = this.projectId();
    if (!projectId) {
      this.errorMessage.set('The project could not be identified. Please try again.');
      return;
    }

    this.errorMessage.set(null);
    this.diagnosisSelectionError.set(null);
    this.submitting.set(true);
    const request = sandbox
      ? this.diagnosisService.createProjectDiagnosis(projectId, this.goal(), sandbox)
      : this.diagnosisService.createProjectDiagnosis(projectId, this.goal());
    request.pipe(finalize(() => this.submitting.set(false))).subscribe({
      next: (diagnosis) => {
        this.createdDiagnosis.set(diagnosis);
        this.closeDiagnosisDialog();
        const detail = diagnosisDetailFromResponse(diagnosis);
        if (detail) {
          this.selectDiagnosis(detail, detail.request_payload?.goal ?? this.goal());
        } else {
          this.diagnosisSelectionError.set(
            'The diagnosis was created, but its ID and status were not returned.',
          );
        }
      },
      error: (error: unknown) => this.errorMessage.set(this.createErrorMessage(error)),
    });
  }

  setBottleneckFilter(type: string): void {
    this.selectedBottleneck.set(type);
  }

  reloadDashboard(): void {
    if (this.projectId()) this.dashboardRequests.next(this.projectId());
  }

  confirmDiagnosisSpec(): void {
    const diagnosis = this.selectedDiagnosis();
    const projectId = this.projectId();
    if (
      !diagnosis ||
      diagnosis.status !== 'SPEC_DRAFT' ||
      diagnosis.draft_spec_payload == null ||
      this.confirming()
    ) {
      return;
    }

    if (!projectId) {
      this.confirmError.set('The project could not be identified. Please try again.');
      return;
    }

    this.confirmError.set(null);
    this.pollingError.set(null);
    this.confirming.set(true);
    this.diagnosisService
      .confirmProjectDiagnosisSpec(projectId, diagnosis.id)
      .pipe(
        catchError((error: unknown) =>
          this.diagnosisService.getProjectDiagnosis(projectId, diagnosis.id).pipe(
            tap((current) => {
              if (this.projectId() !== projectId || this.selectedDiagnosis()?.id !== diagnosis.id)
                return;
              if (current.status === 'SPEC_DRAFT') {
                this.confirmError.set(
                  diagnosisErrorMessage(error, 'Unable to confirm the diagnosis specification.'),
                );
              }
            }),
            catchError(() => {
              if (this.projectId() === projectId && this.selectedDiagnosis()?.id === diagnosis.id) {
                this.confirmError.set(
                  'Unable to verify confirmation. Reopen this diagnosis to check its status before trying again.',
                );
              }
              return EMPTY;
            }),
          ),
        ),
        takeUntilDestroyed(this.destroyRef),
        finalize(() => this.confirming.set(false)),
      )
      .subscribe({
        next: (response) => {
          if (this.projectId() !== projectId || this.selectedDiagnosis()?.id !== diagnosis.id)
            return;
          const updated = diagnosisDetailFromResponse(response);
          if (updated) this.updateSelectedDiagnosis(updated);
          this.selectedDiagnosisIds.next(diagnosis.id);
        },
        error: (error: unknown) =>
          this.confirmError.set(
            diagnosisErrorMessage(error, 'Unable to confirm the diagnosis specification.'),
          ),
      });
  }

  formatDraftPayload(payload: unknown): string {
    try {
      return JSON.stringify(payload, null, 2) ?? String(payload);
    } catch {
      return String(payload);
    }
  }

  diagnosisFailureMessage(diagnosis: DiagnosisDetail): string {
    return (
      diagnosis.job?.error_message?.trim() ||
      toUserMessage(null, 'The diagnosis could not be completed.')
    );
  }

  diagnosisResultLabel(result: DiagnosisResult): string {
    if (this.isResultNotMeasured(result)) return 'Not measured yet';
    switch (result.decision.result) {
      case 'winner':
        return 'Recommended variant';
      case 'tie':
        return 'Variants are statistically tied';
      case 'notMeasured':
        return 'Not measured yet';
      default:
        return 'No valid variant';
    }
  }

  isResultNotMeasured(result: DiagnosisResult): boolean {
    return result.source === 'none' || result.decision.result === 'notMeasured';
  }

  isVariantNotMeasured(variant: DiagnosisVariantResult, result: DiagnosisResult): boolean {
    return (
      this.isResultNotMeasured(result) ||
      variant.disposition === 'notMeasured' ||
      variant.disposition === 'notBenchmarked' ||
      variant.runCount === 0
    );
  }

  variantLabel(variantId: DiagnosisVariantResult['variantId']): string {
    return variantId === 'baseline'
      ? 'Baseline'
      : variantId === 'sandboxA'
        ? 'Sandbox A'
        : variantId === 'sandboxB'
          ? 'Sandbox B'
          : 'Solo recommendation';
  }

  variantMetrics(variant: DiagnosisVariantResult): VariantMetricView[] {
    return Object.entries(variant.metrics ?? {}).map(([metric, values]) => ({
      metric,
      median: values.median,
      variance: values.variance,
    }));
  }

  /** How much stands behind a recommendation, once the evidence has loaded and has an entry for it. */
  evidenceStatusFor(rank: number): DiagnosisRecommendationEvidence['evidenceStatus'] | null {
    return this.evidenceByRank().get(rank)?.evidenceStatus ?? null;
  }

  evidenceLevelLabel(level: DiagnosisEvidenceLevel): string {
    return evidenceLevelLabel(level);
  }

  toggleRecommendation(rank: number): void {
    this.expandedRecommendationRanks.update((expanded) => {
      const next = new Set(expanded);
      if (next.has(rank)) next.delete(rank);
      else next.add(rank);
      return next;
    });
  }

  draftSpecFields(payload: unknown): DraftPayloadField[] {
    if (!isRecord(payload)) {
      return [{ label: 'Draft data', value: this.formatDraftPayload(payload) }];
    }

    const fields: [string, string][] = [
      ['schemaVersion', 'Schema version'],
      ['name', 'Name'],
      ['metrics', 'Metrics'],
      ['primaryMetric', 'Primary metric'],
      ['weights', 'Metric weights'],
      ['constraints', 'Performance constraints'],
      ['correctnessGate', 'Correctness checks'],
      ['workload', 'Workload'],
      ['runs', 'Runs per variant'],
      ['seed', 'Seed'],
      ['unscored', 'Unscored goals'],
    ];
    const rendered = fields.flatMap(([key, label]) =>
      key in payload ? [{ label, value: this.formatDraftPayload(payload[key]) }] : [],
    );
    return rendered.length > 0
      ? rendered
      : [{ label: 'Draft data', value: this.formatDraftPayload(payload) }];
  }

  // The latest runs for Recent runs, plus the saved recommendations of the newest completed one.
  private loadDashboard(projectId: string) {
    this.dashboardStatus.set('loading');
    this.dashboardError.set(null);
    return this.diagnosisService.listProjectDiagnoses(projectId).pipe(
      switchMap(({ content }) => {
        this.recentRuns.set(content.slice(0, RECENT_RUN_COUNT));
        const latest = content.find((run) => run.status === 'COMPLETED');
        return latest
          ? this.diagnosisService
              .getProjectDiagnosis(projectId, latest.id)
              .pipe(map((detail) => ({ run: latest, detail })))
          : of(null);
      }),
      tap((latest) => {
        this.latestCompleted.set(latest);
        this.dashboardStatus.set('ready');
      }),
      catchError((error: unknown) => {
        this.dashboardError.set(
          diagnosisErrorMessage(error, 'Unable to load this project’s diagnoses.'),
        );
        this.dashboardStatus.set('error');
        return EMPTY;
      }),
    );
  }

  private createErrorMessage(error: unknown): string {
    return diagnosisErrorMessage(
      error,
      'Unable to start the diagnosis. Please review the goal and try again.',
    );
  }

  private openDiagnosis(diagnosisId: string): void {
    const projectId = this.projectId();
    if (!projectId || this.selectedDiagnosis()?.id === diagnosisId) return;
    this.diagnosisSelectionError.set(null);
    this.diagnosisService
      .getProjectDiagnosis(projectId, diagnosisId)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (diagnosis) => this.selectDiagnosis(diagnosis, diagnosis.request_payload?.goal ?? ''),
        error: (error: unknown) =>
          this.diagnosisSelectionError.set(
            diagnosisErrorMessage(error, 'Unable to open that diagnosis.'),
          ),
      });
  }

  private selectDiagnosis(diagnosis: DiagnosisDetail, goal: string): void {
    const previousDiagnosisId = this.selectedDiagnosis()?.id;
    if (previousDiagnosisId !== diagnosis.id) {
      this.resetResultState();
      this.expandedRecommendationRanks.set(new Set<number>());
    }
    this.selectedDiagnosis.set(diagnosis);
    this.selectedGoal.set(goal);
    this.diagnosisSelectionError.set(null);
    this.confirmError.set(null);
    this.pollingError.set(null);
    if (shouldPoll(diagnosis)) this.selectedDiagnosisIds.next(diagnosis.id);
    if (diagnosis.status === 'COMPLETED') this.loadCompletedDetails(diagnosis);
  }

  private updateSelectedDiagnosis(diagnosis: DiagnosisDetail): void {
    if (diagnosis.id !== this.selectedDiagnosis()?.id) return;
    this.selectedDiagnosis.set(diagnosis);
    this.createdDiagnosis.set(diagnosis);
    if (diagnosis.status === 'COMPLETED') this.loadCompletedDetails(diagnosis);
  }

  private clearSelectedDiagnosis(): void {
    this.selectedDiagnosis.set(null);
    this.selectedGoal.set('');
    this.diagnosisSelectionError.set(null);
    this.confirmError.set(null);
    this.pollingError.set(null);
    this.resetResultState();
    this.selectedDiagnosisIds.next(null);
  }

  private resetResultState(): void {
    this.diagnosisResult.set(null);
    this.resultLoading.set(false);
    this.resultError.set(null);
    this.resultRequests.clear();
    this.diagnosisEvidence.set(null);
    this.evidenceLoading.set(false);
    this.evidenceError.set(null);
    this.evidenceRequests.clear();
  }

  private loadCompletedDetails(diagnosis: DiagnosisDetail): void {
    this.loadResult(diagnosis);
    this.loadEvidence(diagnosis);
  }

  private loadEvidence(diagnosis: DiagnosisDetail): void {
    if (this.evidenceRequests.has(diagnosis.id)) return;
    const projectId = this.projectId();
    if (!projectId) {
      this.evidenceError.set('The project could not be identified. Please try again.');
      return;
    }

    this.evidenceRequests.add(diagnosis.id);
    this.evidenceLoading.set(true);
    this.evidenceError.set(null);
    this.diagnosisService
      .getProjectDiagnosisEvidence(projectId, diagnosis.id)
      .pipe(
        takeUntilDestroyed(this.destroyRef),
        finalize(() => {
          if (this.selectedDiagnosis()?.id === diagnosis.id) this.evidenceLoading.set(false);
        }),
      )
      .subscribe({
        next: (evidence) => {
          if (this.selectedDiagnosis()?.id === diagnosis.id) this.diagnosisEvidence.set(evidence);
        },
        error: (error: unknown) => {
          if (this.selectedDiagnosis()?.id === diagnosis.id) {
            this.evidenceError.set(
              diagnosisErrorMessage(error, 'Unable to load the evidence for this diagnosis.'),
            );
          }
        },
      });
  }

  private loadResult(diagnosis: DiagnosisDetail): void {
    if (this.resultRequests.has(diagnosis.id)) return;
    const projectId = this.projectId();
    if (!projectId) {
      this.resultError.set('The project could not be identified. Please try again.');
      return;
    }

    this.resultRequests.add(diagnosis.id);
    this.resultLoading.set(true);
    this.resultError.set(null);
    this.diagnosisService
      .getProjectDiagnosisResult(projectId, diagnosis.id)
      .pipe(
        takeUntilDestroyed(this.destroyRef),
        finalize(() => {
          if (this.selectedDiagnosis()?.id === diagnosis.id) this.resultLoading.set(false);
        }),
      )
      .subscribe({
        next: (result) => {
          if (this.selectedDiagnosis()?.id === diagnosis.id) {
            this.diagnosisResult.set(result);
          }
        },
        error: (error: unknown) => {
          if (this.selectedDiagnosis()?.id === diagnosis.id) {
            this.resultError.set(
              diagnosisErrorMessage(error, 'Unable to load the completed diagnosis result.'),
            );
          }
        },
      });
  }

  private pollDiagnosis(diagnosisId: string) {
    const projectId = this.projectId();
    if (!projectId) return EMPTY;

    return timer(0, POLL_INTERVAL_MS).pipe(
      exhaustMap(() => this.diagnosisService.getProjectDiagnosis(projectId, diagnosisId)),
      takeWhile(shouldPoll, true),
      catchError((error: unknown) => {
        this.pollingError.set(diagnosisErrorMessage(error, 'Unable to check diagnosis progress.'));
        return EMPTY;
      }),
    );
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function diagnosisDetailFromResponse(value: unknown): DiagnosisDetail | null {
  if (!isRecord(value) || typeof value['id'] !== 'string') return null;
  if (!isDiagnosisStatus(value['status'])) return null;

  const detail: DiagnosisDetail = {
    id: value['id'],
    status: value['status'],
  };
  if (isRecord(value['request_payload'])) {
    const goal = value['request_payload']['goal'];
    if (typeof goal === 'string') detail.request_payload = { goal };
  }
  if ('draft_spec_payload' in value) {
    detail.draft_spec_payload = value['draft_spec_payload'];
  }
  if (isRecord(value['job'])) {
    const job = value['job'];
    const jobStatus = job['status'];
    if (isDiagnosisJobStatus(jobStatus)) {
      detail.job = {
        status: jobStatus,
        error_code: typeof job['error_code'] === 'string' ? job['error_code'] : null,
        error_message: typeof job['error_message'] === 'string' ? job['error_message'] : null,
        next_retry_at: typeof job['next_retry_at'] === 'string' ? job['next_retry_at'] : null,
      };
    }
  }
  if (Array.isArray(value['recommendations'])) {
    detail.recommendations = value['recommendations'].flatMap((recommendation) =>
      isDiagnosisRecommendation(recommendation) ? [recommendation] : [],
    );
  }
  if (Array.isArray(value['warnings'])) {
    detail.warnings = value['warnings'].filter(
      (warning): warning is string => typeof warning === 'string',
    );
  }
  return detail;
}

function isDiagnosisRecommendation(value: unknown): value is DiagnosisRecommendation {
  if (!isRecord(value) || !isRecord(value['bottleneck']) || !isRecord(value['expectedGain'])) {
    return false;
  }
  const expectedGain = value['expectedGain'];
  return (
    typeof value['rank'] === 'number' &&
    typeof value['title'] === 'string' &&
    typeof value['bottleneck']['type'] === 'string' &&
    typeof value['bottleneck']['componentId'] === 'string' &&
    typeof value['rationale'] === 'string' &&
    typeof value['proposedChange'] === 'string' &&
    typeof value['strategy'] === 'string' &&
    typeof expectedGain['metric'] === 'string' &&
    typeof expectedGain['estimatedImprovementPercent'] === 'number' &&
    Array.isArray(value['synergiesWith']) &&
    value['synergiesWith'].every((rank) => typeof rank === 'number') &&
    Array.isArray(value['conflictsWith']) &&
    value['conflictsWith'].every((rank) => typeof rank === 'number') &&
    (!('evidence' in value) ||
      (Array.isArray(value['evidence']) &&
        value['evidence'].every((item) => typeof item === 'string')))
  );
}

function isDiagnosisStatus(value: unknown): value is DiagnosisStatus {
  return (
    value === 'SPEC_DRAFT' ||
    value === 'SPEC_LOCKED' ||
    value === 'RUNNING' ||
    value === 'COMPLETED' ||
    value === 'FAILED'
  );
}

function isDiagnosisJobStatus(value: unknown): value is DiagnosisJobStatus {
  return (
    value === 'QUEUED' ||
    value === 'RETRYING' ||
    value === 'RUNNING' ||
    value === 'COMPLETED' ||
    value === 'FAILED'
  );
}

function shouldPoll(diagnosis: DiagnosisDetail): boolean {
  if (TERMINAL_STATUSES.includes(diagnosis.status)) return false;
  return !(diagnosis.status === 'SPEC_DRAFT' && diagnosis.draft_spec_payload != null);
}

function diagnosisErrorMessage(error: unknown, fallback: string): string {
  if (error instanceof HttpErrorResponse && isRecord(error.error)) {
    const fieldErrors = error.error['errors'];
    if (Array.isArray(fieldErrors)) {
      const messages = fieldErrors
        .filter(isRecord)
        .map((fieldError) => {
          const message = fieldError['message'];
          if (typeof message !== 'string' || !message.trim()) return null;
          const path = fieldError['path'];
          return typeof path === 'string' && path.trim() ? `${path}: ${message}` : message;
        })
        .filter((message): message is string => message !== null);
      if (messages.length > 0) return messages.join(' ');
    }

    const detail = error.error['detail'];
    if (typeof detail === 'string' && detail.trim()) return detail;
    const title = error.error['title'];
    if (typeof title === 'string' && title.trim()) return title;
  }

  return toUserMessage(error, fallback);
}
