import { Component, computed, signal } from '@angular/core';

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
export class PredeploymentDiagnosesPage {
  readonly dashboard = DIAGNOSIS_DASHBOARD_FIXTURE;
  readonly search = signal('');
  readonly severity = signal('');
  readonly component = signal('');
  readonly sort = signal('latest');
  readonly runRequested = signal(false);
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

  updateToolbar(change: DiagnosisToolbarChange): void {
    this[change.key].set(change.value);
  }

  requestDiagnosis(): void {
    this.runRequested.set(true);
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
}
