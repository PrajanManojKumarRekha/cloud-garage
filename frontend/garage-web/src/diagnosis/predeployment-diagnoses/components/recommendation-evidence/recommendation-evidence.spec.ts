import { ComponentFixture, TestBed } from '@angular/core/testing';

import {
  DiagnosisFinding,
  DiagnosisFindingKind,
  DiagnosisRecommendationEvidence,
} from '../../../../shared/data-access/diagnosis/diagnosis.types';
import { RecommendationEvidence, RecommendationEvidenceState } from './recommendation-evidence';

const loopFinding: DiagnosisFinding = {
  key: 'app/checkout.py:6',
  kind: 'queryInLoop',
  componentId: null,
  detail: 'execute() is called inside a loop, once per item',
};
const status = {
  level: 'limited',
  reason: 'Cites 1 finding, but no variant has 3 good runs.',
} as const;

describe('RecommendationEvidence', () => {
  let fixture: ComponentFixture<RecommendationEvidence>;

  function show(inputs: {
    citedKeys: readonly string[] | undefined;
    state: RecommendationEvidenceState;
    status?: DiagnosisRecommendationEvidence['evidenceStatus'] | null;
    findings?: readonly DiagnosisFinding[];
  }): string {
    fixture.componentRef.setInput('citedKeys', inputs.citedKeys);
    fixture.componentRef.setInput('state', inputs.state);
    fixture.componentRef.setInput('status', inputs.status ?? null);
    fixture.componentRef.setInput('findings', inputs.findings);
    fixture.detectChanges();
    return (fixture.nativeElement as HTMLElement).textContent?.replace(/\s+/g, ' ').trim() ?? '';
  }

  beforeEach(async () => {
    await TestBed.configureTestingModule({ imports: [RecommendationEvidence] }).compileComponents();
    fixture = TestBed.createComponent(RecommendationEvidence);
  });

  it('says it is loading and shows no findings yet', () => {
    const text = show({ citedKeys: [loopFinding.key], state: 'loading' });

    expect(text).toContain('Loading evidence…');
    expect(text).not.toContain(loopFinding.key);
    expect(text).not.toContain('Model judgment');
  });

  it('says the evidence is unavailable but still lists the cited keys as plain text', () => {
    const text = show({
      citedKeys: [loopFinding.key, 'public.orders(customer_id)'],
      state: 'error',
    });

    expect(text).toContain('Evidence unavailable. The recommendations are still complete.');
    expect(text).toContain(loopFinding.key);
    expect(text).toContain('public.orders(customer_id)');
    expect(text).not.toContain('Details not recorded');
    expect((fixture.nativeElement as HTMLElement).querySelector('code')).toBeNull();
  });

  it('gives the level, the reason and the kind and detail of a cited finding', () => {
    const text = show({
      citedKeys: [loopFinding.key],
      state: 'ready',
      status,
      findings: [loopFinding],
    });

    expect(text).toContain('Limited evidence. Cites 1 finding, but no variant has 3 good runs.');
    expect(text).toContain(
      'Query inside a loop — execute() is called inside a loop, once per item',
    );
    expect((fixture.nativeElement as HTMLElement).querySelector('code')?.textContent).toBe(
      loopFinding.key,
    );
  });

  describe('when two components have a table with the same name', () => {
    const noKey = 'table has no primary key column';
    const inFirst: DiagnosisFinding = {
      key: 'public.orders',
      kind: 'missingPrimaryKey',
      componentId: 'component-orders-db',
      detail: noKey,
    };
    const inSecond: DiagnosisFinding = { ...inFirst, componentId: 'component-reports-db' };

    it('lists every finding the key matches, each with its own component', () => {
      const text = show({
        citedKeys: ['public.orders'],
        state: 'ready',
        status,
        findings: [inFirst, inSecond],
      });

      expect(
        text.match(/Table without a primary key — table has no primary key column/g),
      ).toHaveLength(2);
      expect(text).toContain('(component component-orders-db)');
      expect(text).toContain('(component component-reports-db)');
      const codes = Array.from((fixture.nativeElement as HTMLElement).querySelectorAll('code')).map(
        (code) => code.textContent,
      );
      expect(codes).toEqual(['component-orders-db', 'component-reports-db', 'public.orders']);
    });

    it('names no component when the key matches only one finding', () => {
      const text = show({
        citedKeys: ['public.orders'],
        state: 'ready',
        status,
        findings: [inFirst, { ...loopFinding }],
      });

      expect(text).toContain('Table without a primary key — table has no primary key column');
      expect(text).not.toContain('component component-orders-db');
      expect((fixture.nativeElement as HTMLElement).querySelectorAll('code')).toHaveLength(1);
    });

    it('keeps findings with other keys out of the list', () => {
      const text = show({
        citedKeys: [loopFinding.key],
        state: 'ready',
        status,
        findings: [inFirst, inSecond, loopFinding],
      });

      expect(text).toContain('Query inside a loop');
      expect(text).not.toContain('Table without a primary key');
    });
  });

  it.each([
    ['unindexedForeignKey', 'Foreign key without an index'],
    ['missingPrimaryKey', 'Table without a primary key'],
    ['queryInLoop', 'Query inside a loop'],
  ] as [DiagnosisFindingKind, string][])('describes a %s finding as "%s"', (kind, label) => {
    const text = show({
      citedKeys: ['a-key'],
      state: 'ready',
      status,
      findings: [{ key: 'a-key', kind, componentId: null, detail: 'Found it.' }],
    });

    expect(text).toContain(`${label} — Found it.`);
  });

  it('says the details were not recorded for a cited key it has no finding for', () => {
    const text = show({
      citedKeys: [loopFinding.key, 'public.orders(customer_id)'],
      state: 'ready',
      status,
      findings: [loopFinding],
    });

    expect(text.match(/Details not recorded for this diagnosis/g)).toHaveLength(1);
    expect(text).toContain('public.orders(customer_id) Details not recorded for this diagnosis');
  });

  it('keeps the old wording when nothing is cited, and still gives the reason', () => {
    const text = show({
      citedKeys: [],
      state: 'ready',
      status: { level: 'none', reason: 'Cites no findings and no variant has 3 good runs.' },
    });

    expect(text).toContain('No evidence. Cites no findings and no variant has 3 good runs.');
    expect(text).toContain('Model judgment — no supporting finding');
  });

  it('shows the cited keys without a reason when the evidence has no entry for the recommendation', () => {
    const text = show({ citedKeys: [loopFinding.key], state: 'ready', status: null });

    expect(text).not.toContain('evidence.');
    expect(text).toContain(loopFinding.key);
  });

  it('ignores blank keys and a missing list of keys', () => {
    expect(show({ citedKeys: ['  ', ''], state: 'ready', status })).toContain(
      'Model judgment — no supporting finding',
    );
    expect(show({ citedKeys: undefined, state: 'error' })).toContain(
      'Model judgment — no supporting finding',
    );
  });
});
