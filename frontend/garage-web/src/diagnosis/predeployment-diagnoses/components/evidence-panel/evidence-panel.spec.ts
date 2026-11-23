import { ComponentFixture, TestBed } from '@angular/core/testing';

import {
  DiagnosisBenchmarkRun,
  DiagnosisEvidence,
  DiagnosisNotBenchmarkedReason,
  DiagnosisVariantEvidence,
} from '../../../../shared/data-access/diagnosis/diagnosis.types';
import { RecommendationEvidenceState } from '../recommendation-evidence/recommendation-evidence';
import { EvidencePanel, variantLabel } from './evidence-panel';

const HTML_LOOKING_ERROR = '<img src=x onerror=alert(1)> load test failed (k6 exit 99)';

function okRun(
  number: number,
  overrides: Partial<DiagnosisBenchmarkRun> = {},
): DiagnosisBenchmarkRun {
  return {
    runNumber: number,
    seed: number - 1,
    outcome: 'ok',
    metrics: { latencyP95: 120.5, throughput: 84.2, errorRate: 0.003 },
    correctness: [
      { type: 'testsPass', passed: true },
      { type: 'maxErrorRate', passed: true, observed: 0.003 },
    ],
    startedAt: '2026-11-20T12:00:00Z',
    finishedAt: '2026-11-20T12:00:30Z',
    ...overrides,
  };
}

const erroredRun: DiagnosisBenchmarkRun = {
  runNumber: 2,
  seed: 1,
  outcome: 'errored',
  errorMessage: HTML_LOOKING_ERROR,
  startedAt: '2026-11-20T12:00:30Z',
  finishedAt: '2026-11-20T12:01:00Z',
};

function variants(): DiagnosisVariantEvidence[] {
  return [
    {
      id: 'baseline',
      recommendationRanks: [],
      disposition: 'scored',
      codeChanges: [],
      runs: [okRun(1), erroredRun, okRun(3)],
    },
    {
      id: 'sandboxA',
      recommendationRanks: [1],
      disposition: 'failedCorrectness',
      codeChanges: [
        {
          rank: 1,
          rebased: false,
          files: [
            { path: 'app/checkout.py', edits: 1, linesAdded: 3, linesRemoved: 2 },
            { path: 'app/db.py', edits: 2, linesAdded: 10, linesRemoved: 0 },
          ],
        },
      ],
      runs: [
        okRun(1, {
          correctness: [
            { type: 'testsPass', passed: false },
            { type: 'maxErrorRate', passed: true, observed: 0 },
          ],
        }),
      ],
    },
    {
      id: 'sandboxB',
      recommendationRanks: [2],
      disposition: 'notBenchmarked',
      notBenchmarkedReason: 'buildFailed',
      codeChanges: [],
      runs: [],
    },
    {
      id: 'solo',
      recommendationRanks: [3, 4, 5],
      disposition: 'notBenchmarked',
      notBenchmarkedReason: 'patchDidNotApply',
      codeChanges: [
        {
          rank: 3,
          rebased: true,
          files: [{ path: 'app/cache.py', edits: 1, linesAdded: 4, linesRemoved: 1 }],
        },
      ],
      runs: [],
    },
  ];
}

function evidence(overrides: Partial<DiagnosisEvidence> = {}): DiagnosisEvidence {
  return {
    measuredWith: { durationSeconds: 30, virtualUsers: 4, runs: 3, seed: 0, source: 'sandbox' },
    recorded: { findings: true, codeChanges: true },
    findings: [],
    recommendations: [],
    variants: variants(),
    ...overrides,
  };
}

describe('EvidencePanel', () => {
  let fixture: ComponentFixture<EvidencePanel>;
  const root = (): HTMLElement => fixture.nativeElement as HTMLElement;
  const text = (): string => root().textContent?.replace(/\s+/g, ' ').trim() ?? '';
  const block = (index: number): HTMLDetailsElement =>
    root().querySelectorAll('.variant-evidence')[index] as HTMLDetailsElement;

  function show(
    state: RecommendationEvidenceState,
    value: DiagnosisEvidence | null = evidence(),
  ): void {
    fixture.componentRef.setInput('state', state);
    fixture.componentRef.setInput('evidence', value);
    fixture.detectChanges();
  }

  beforeEach(async () => {
    await TestBed.configureTestingModule({ imports: [EvidencePanel] }).compileComponents();
    fixture = TestBed.createComponent(EvidencePanel);
  });

  it('says it is loading, then that the evidence is unavailable, without showing runs', () => {
    show('loading', null);
    expect(text()).toBe('Loading evidence…');

    show('error', null);
    expect(text()).toBe('Evidence unavailable. The results above are still complete.');
    expect(root().querySelector('table')).toBeNull();
  });

  it.each([
    [
      'sandbox',
      'Each variant ran 3 times for 30 s with 4 virtual users at once, measured in a sandbox',
    ],
    ['simulated', 'These figures were simulated, not measured.'],
    ['none', 'No benchmark was run for this diagnosis.'],
  ] as const)('describes a %s source as "%s"', (source, expected) => {
    show(
      'ready',
      evidence({
        measuredWith: { durationSeconds: 30, virtualUsers: 4, runs: 3, seed: 0, source },
      }),
    );

    expect(text()).toContain(expected);
  });

  it('gives each variant its own block with its name, disposition and good-run count', () => {
    show('ready');

    expect(root().querySelectorAll('.variant-evidence')).toHaveLength(4);
    expect(
      Array.from(block(0).querySelectorAll(':scope > summary > span')).map((part) =>
        part.textContent?.trim(),
      ),
    ).toEqual(['Baseline', 'Scored', '2 good runs of 3']);
    expect(block(1).querySelector('summary')?.textContent).toContain('Failed a correctness check');
    expect(block(1).querySelector('summary')?.textContent).toContain('Recommendation #1');
    expect(block(3).querySelector('summary')?.textContent).toContain('Recommendation #3, #4, #5');
    expect(block(2).querySelector('summary')?.textContent).toContain('No runs');
    expect(block(0).open).toBeFalsy();
  });

  it('shows every run with its numbers in the contract units, and only the columns that were measured', () => {
    show('ready');

    const table = block(0).querySelector('table') as HTMLTableElement;
    const headers = Array.from(table.querySelectorAll('thead th')).map((th) =>
      th.textContent?.trim(),
    );
    expect(headers).toEqual([
      'Run',
      'Seed',
      'Outcome',
      'Latency p95',
      'Throughput',
      'Error rate',
      'Checks',
    ]);

    const rows = Array.from(table.querySelectorAll('tbody tr:not(.error-row)')).map((row) =>
      Array.from(row.children).map((cell) => cell.textContent?.trim()),
    );
    expect(rows[0]).toEqual([
      '1',
      '0',
      'Finished',
      '120.5 ms',
      '84.2 req/s',
      '0.3%',
      '2 of 2 passed',
    ]);
    expect(rows[1]).toEqual(['2', '1', 'Errored', '—', '—', '—', '—']);
    expect(rows[2][0]).toBe('3');
  });

  it('names the checks a run failed', () => {
    show('ready');

    expect(block(1).textContent).toContain('1 of 2 passed (failed: Tests pass)');
  });

  it('keeps the saved error text of a failed run behind "Show details", as plain text', () => {
    show('ready');

    const details = block(0).querySelector('.error-row details') as HTMLDetailsElement;
    expect(details.open).toBe(false);
    expect(details.querySelector('summary')?.textContent).toContain('Show details');
    const message = details.querySelector('pre.error-text') as HTMLElement;
    expect(message.textContent).toBe(HTML_LOOKING_ERROR);
    expect(root().querySelector('img')).toBeNull();
  });

  it.each([
    ['patchDidNotApply', 'Its code change could not be applied to the project.'],
    ['buildFailed', 'The project failed to build with its change.'],
    ['sandboxFailed', 'The sandbox could not start, become healthy or report its runs.'],
  ] as [DiagnosisNotBenchmarkedReason, string][])(
    'explains a %s variant in words',
    (reason, expected) => {
      const list = variants();
      list[2] = { ...list[2], notBenchmarkedReason: reason };
      show('ready', evidence({ variants: list }));

      expect(block(2).querySelector('.not-benchmarked')?.textContent).toBe(expected);
      expect(block(2).querySelector('table')).toBeNull();
    },
  );

  it('lists the files each recommendation changed, with edit and line counts', () => {
    show('ready');

    const items = Array.from(block(1).querySelectorAll('.code-changes li')).map((li) =>
      li.textContent?.replace(/\s+/g, ' ').trim(),
    );
    expect(items).toEqual([
      'app/checkout.py: 1 edit, +3 / −2 lines',
      'app/db.py: 2 edits, +10 / −0 lines',
    ]);
    expect(block(1).querySelector('.rebased-note')).toBeNull();
  });

  it('notes when a change was adjusted to follow earlier changes in the same variant', () => {
    show('ready');

    expect(block(3).querySelector('.change-heading')?.textContent).toContain('Recommendation #3');
    expect(block(3).querySelector('.rebased-note')?.textContent).toContain(
      'adjusted to follow earlier changes in this variant',
    );
  });

  it('says what is missing when code changes were not recorded, and treats the baseline as unchanged', () => {
    show(
      'ready',
      evidence({
        recorded: { findings: false, codeChanges: false },
        variants: variants().map((v) => ({ ...v, codeChanges: [] })),
      }),
    );

    expect(block(0).querySelector('.code-changes')?.textContent).toContain(
      'The project as it was.',
    );
    expect(block(1).querySelector('.code-changes')?.textContent).toContain(
      'Code changes were not recorded for this diagnosis.',
    );
  });

  it('says no code changes were recorded for a variant when others were recorded', () => {
    show('ready');

    expect(block(2).querySelector('.code-changes')?.textContent).toContain(
      'No code changes were recorded for this variant.',
    );
  });

  it('says when no run was recorded at all, and still shows the reasons', () => {
    show(
      'ready',
      evidence({
        variants: variants().map((v) => ({ ...v, runs: [] })),
      }),
    );

    expect(text()).toContain(
      'No runs were recorded for this diagnosis, so there are no measurements to show.',
    );
    expect(root().querySelector('table')).toBeNull();
    expect(block(2).textContent).toContain('The project failed to build with its change.');
  });

  it('does not show the no-runs note when any run was recorded', () => {
    show('ready');

    expect(text()).not.toContain('No runs were recorded for this diagnosis');
  });

  it('uses the same variant names as the result cards', () => {
    expect(
      ['baseline', 'sandboxA', 'sandboxB', 'solo'].map((id) => variantLabel(id as 'solo')),
    ).toEqual(['Baseline', 'Sandbox A', 'Sandbox B', 'Solo recommendation']);
  });
});
