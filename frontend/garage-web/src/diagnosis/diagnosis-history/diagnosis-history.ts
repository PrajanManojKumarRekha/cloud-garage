import { DatePipe, TitleCasePipe } from '@angular/common';
import { Component, DestroyRef, inject, OnInit } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Store } from '@ngrx/store';
import { distinctUntilChanged, map } from 'rxjs';

import { ErrorPanel } from '../../shared/components/ui/error-panel/error-panel';
import { PageHeader } from '../../shared/components/ui/page-header/page-header';
import { DiagnosisSummary } from '../../shared/data-access/diagnosis/diagnosis.types';
import { diagnosisHistoryActions } from '../store/diagnosis-history/diagnosis-history.actions';
import { diagnosisHistoryFeature } from '../store/diagnosis-history/diagnosis-history.reducer';

@Component({
  selector: 'app-diagnosis-history-page',
  imports: [DatePipe, TitleCasePipe, RouterLink, PageHeader, ErrorPanel],
  templateUrl: './diagnosis-history.html',
  styleUrl: './diagnosis-history.scss',
})
export class DiagnosisHistoryPage implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly store = inject(Store);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly result = this.store.selectSignal(diagnosisHistoryFeature.selectResult);
  protected readonly status = this.store.selectSignal(diagnosisHistoryFeature.selectStatus);
  protected readonly error = this.store.selectSignal(diagnosisHistoryFeature.selectError);
  protected readonly projectId = this.store.selectSignal(diagnosisHistoryFeature.selectProjectId);
  private readonly requestedPage = this.store.selectSignal(
    diagnosisHistoryFeature.selectRequestedPage,
  );
  protected readonly skeletonRows = Array.from({ length: 4 });

  ngOnInit(): void {
    this.route.paramMap
      .pipe(
        map((params) => params.get('projectId') ?? ''),
        distinctUntilChanged(),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe((projectId) => this.load(projectId, 0));
  }

  protected loadPage(page: number): void {
    if (page >= 0) this.load(this.projectId(), page);
  }

  protected retry(): void {
    this.loadPage(this.requestedPage());
  }

  protected isFinished(run: DiagnosisSummary): boolean {
    return run.status === 'COMPLETED' || run.status === 'FAILED';
  }

  private load(projectId: string, page: number): void {
    this.store.dispatch(diagnosisHistoryActions.loadRequested({ projectId, page }));
  }
}
