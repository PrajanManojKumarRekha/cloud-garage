import { Component, computed, input } from '@angular/core';

import {
  DiagnosisEvidenceLevel,
  DiagnosisFinding,
  DiagnosisFindingKind,
  DiagnosisRecommendationEvidence,
} from '../../../../shared/data-access/diagnosis/diagnosis.types';

export type RecommendationEvidenceState = 'loading' | 'error' | 'ready';

const LEVEL_LABELS: Record<DiagnosisEvidenceLevel, string> = {
  sufficient: 'Sufficient evidence',
  limited: 'Limited evidence',
  none: 'No evidence',
};

const FINDING_KIND_LABELS: Record<DiagnosisFindingKind, string> = {
  unindexedForeignKey: 'Foreign key without an index',
  missingPrimaryKey: 'Table without a primary key',
  queryInLoop: 'Query inside a loop',
};

export function evidenceLevelLabel(level: DiagnosisEvidenceLevel): string {
  return LEVEL_LABELS[level];
}

interface FindingMatch {
  kind: string;
  detail: string;
  componentId: string | null;
}

interface CitedFindingView {
  key: string;
  /** Every saved finding with this key, one per component; empty when none were recorded or none are loaded. */
  matches: FindingMatch[];
  /** The component is named only when several findings share the key, so they can be told apart. */
  showComponent: boolean;
}

@Component({
  selector: 'app-recommendation-evidence',
  templateUrl: './recommendation-evidence.html',
  styleUrl: './recommendation-evidence.scss',
})
export class RecommendationEvidence {
  /** The finding keys the recommendation cites, as saved with the recommendation itself. */
  readonly citedKeys = input.required<readonly string[] | undefined>();
  readonly state = input.required<RecommendationEvidenceState>();
  /** How much stands behind the recommendation; null when the evidence has no entry for it. */
  readonly status = input<DiagnosisRecommendationEvidence['evidenceStatus'] | null>(null);
  readonly findings = input<readonly DiagnosisFinding[] | undefined>(undefined);

  readonly cited = computed<CitedFindingView[]>(() => {
    const findings = this.findings() ?? [];
    const detailsKnown = this.state() === 'ready';
    const keys = (this.citedKeys() ?? []).filter((key) => key.trim().length > 0);
    return keys.map((key) => {
      const matches: FindingMatch[] = detailsKnown
        ? findings
            .filter((finding) => finding.key === key)
            .map((finding) => ({
              kind: FINDING_KIND_LABELS[finding.kind],
              detail: finding.detail,
              componentId: finding.componentId,
            }))
        : [];
      return { key, matches, showComponent: matches.length > 1 };
    });
  });

  readonly statusLabel = computed(() => {
    const status = this.status();
    return status ? evidenceLevelLabel(status.level) : null;
  });
}
