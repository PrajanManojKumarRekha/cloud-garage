import { Component, computed, input } from '@angular/core';

import {
  DiagnosisBenchmarkRun,
  DiagnosisCheckResult,
  DiagnosisCodeChange,
  DiagnosisEvidence,
  DiagnosisMetricName,
  DiagnosisNotBenchmarkedReason,
  DiagnosisVariantDisposition,
  DiagnosisVariantEvidence,
  DiagnosisVariantResult,
} from '../../../../shared/data-access/diagnosis/diagnosis.types';
import { RecommendationEvidenceState } from '../recommendation-evidence/recommendation-evidence';

const VARIANT_LABELS: Record<DiagnosisVariantResult['variantId'], string> = {
  baseline: 'Baseline',
  sandboxA: 'Sandbox A',
  sandboxB: 'Sandbox B',
  solo: 'Solo recommendation',
};

const DISPOSITION_LABELS: Record<DiagnosisVariantDisposition, string> = {
  scored: 'Scored',
  insufficientRuns: 'Too few good runs',
  violatedConstraint: 'Violated a constraint',
  failedCorrectness: 'Failed a correctness check',
  notBenchmarked: 'Not benchmarked',
  notMeasured: 'Not measured',
};

const NOT_BENCHMARKED_REASONS: Record<DiagnosisNotBenchmarkedReason, string> = {
  patchDidNotApply: 'Its code change could not be applied to the project.',
  buildFailed: 'The project failed to build with its change.',
  sandboxFailed: 'The sandbox could not start, become healthy or report its runs.',
};

const CHECK_LABELS: Record<DiagnosisCheckResult['type'], string> = {
  testsPass: 'Tests pass',
  maxErrorRate: 'Error rate within limit',
  responseMatchesContract: 'Responses match the contract',
};

// Column order and labels; a column is shown only when some run of the variant measured it.
const METRIC_COLUMNS: { key: DiagnosisMetricName; label: string }[] = [
  { key: 'latencyP50', label: 'Latency p50' },
  { key: 'latencyP95', label: 'Latency p95' },
  { key: 'latencyP99', label: 'Latency p99' },
  { key: 'throughput', label: 'Throughput' },
  { key: 'errorRate', label: 'Error rate' },
];

const number = new Intl.NumberFormat('en-US', { maximumFractionDigits: 1 });
const percent = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 });

export function variantLabel(variantId: DiagnosisVariantResult['variantId']): string {
  return VARIANT_LABELS[variantId];
}

// Latency is saved in milliseconds, throughput in requests per second, error rate as a 0-1 fraction.
function formatMetric(metric: DiagnosisMetricName, value: number): string {
  switch (metric) {
    case 'throughput':
      return `${number.format(value)} req/s`;
    case 'errorRate':
      return `${percent.format(value * 100)}%`;
    default:
      return `${number.format(value)} ms`;
  }
}

function checksSummary(checks: DiagnosisCheckResult[] | undefined): string {
  if (!checks?.length) return '—';
  const failed = checks.filter((check) => !check.passed);
  const passed = `${checks.length - failed.length} of ${checks.length} passed`;
  return failed.length
    ? `${passed} (failed: ${failed.map((check) => CHECK_LABELS[check.type]).join(', ')})`
    : passed;
}

function plural(count: number, word: string): string {
  return `${count} ${word}${count === 1 ? '' : 's'}`;
}

interface RunRowView {
  number: number;
  seed: number;
  outcome: string;
  values: Partial<Record<DiagnosisMetricName, string>>;
  checks: string;
  errorMessage: string | null;
}

interface ChangeView {
  rank: number;
  rebased: boolean;
  files: { path: string; text: string }[];
}

interface VariantView {
  id: DiagnosisVariantResult['variantId'];
  label: string;
  disposition: string;
  ranks: string | null;
  runsSummary: string;
  reason: string | null;
  columns: { key: DiagnosisMetricName; label: string }[];
  rows: RunRowView[];
  changes: ChangeView[];
  changesNote: string | null;
}

function runRow(run: DiagnosisBenchmarkRun): RunRowView {
  const values: Partial<Record<DiagnosisMetricName, string>> = {};
  for (const column of METRIC_COLUMNS) {
    const value = run.metrics?.[column.key];
    if (value !== undefined) values[column.key] = formatMetric(column.key, value);
  }
  return {
    number: run.runNumber,
    seed: run.seed,
    outcome: run.outcome === 'ok' ? 'Finished' : 'Errored',
    values,
    checks: checksSummary(run.correctness),
    errorMessage: run.outcome === 'errored' ? (run.errorMessage ?? null) : null,
  };
}

function changeView(change: DiagnosisCodeChange): ChangeView {
  return {
    rank: change.rank,
    rebased: change.rebased,
    files: change.files.map((file) => ({
      path: file.path,
      text: `${plural(file.edits, 'edit')}, +${file.linesAdded} / −${file.linesRemoved} lines`,
    })),
  };
}

function variantView(variant: DiagnosisVariantEvidence, codeChangesRecorded: boolean): VariantView {
  const rows = variant.runs.map(runRow);
  const good = variant.runs.filter((run) => run.outcome === 'ok').length;
  const changes = variant.codeChanges.map(changeView);
  return {
    id: variant.id,
    label: VARIANT_LABELS[variant.id],
    disposition: DISPOSITION_LABELS[variant.disposition],
    ranks: variant.recommendationRanks.length
      ? `Recommendation ${variant.recommendationRanks.map((rank) => `#${rank}`).join(', ')}`
      : null,
    runsSummary: rows.length
      ? `${good} good ${good === 1 ? 'run' : 'runs'} of ${rows.length}`
      : 'No runs',
    reason: variant.notBenchmarkedReason
      ? NOT_BENCHMARKED_REASONS[variant.notBenchmarkedReason]
      : null,
    columns: METRIC_COLUMNS.filter((column) =>
      rows.some((row) => row.values[column.key] !== undefined),
    ),
    rows,
    changes,
    changesNote: changes.length
      ? null
      : variant.id === 'baseline'
        ? 'The project as it was.'
        : codeChangesRecorded
          ? 'No code changes were recorded for this variant.'
          : 'Code changes were not recorded for this diagnosis.',
  };
}

interface PanelView {
  measuredWith: string;
  noRuns: boolean;
  variants: VariantView[];
}

@Component({
  selector: 'app-evidence-panel',
  templateUrl: './evidence-panel.html',
  styleUrl: './evidence-panel.scss',
})
export class EvidencePanel {
  readonly state = input.required<RecommendationEvidenceState>();
  readonly evidence = input<DiagnosisEvidence | null>(null);

  readonly view = computed<PanelView | null>(() => {
    const evidence = this.evidence();
    if (!evidence) return null;
    const { durationSeconds, virtualUsers, runs, seed, source } = evidence.measuredWith;
    return {
      measuredWith:
        source === 'sandbox'
          ? `Each variant ran ${runs} times for ${durationSeconds} s with ${plural(virtualUsers, 'virtual user')} at once, measured in a sandbox (run n used seed ${seed} + n − 1).`
          : source === 'simulated'
            ? 'These figures were simulated, not measured.'
            : 'No benchmark was run for this diagnosis.',
      noRuns: evidence.variants.every((variant) => variant.runs.length === 0),
      variants: evidence.variants.map((variant) =>
        variantView(variant, evidence.recorded.codeChanges),
      ),
    };
  });
}
