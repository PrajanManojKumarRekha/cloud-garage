import { TitleCasePipe } from '@angular/common';
import { Component, DestroyRef, inject, OnInit } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Store } from '@ngrx/store';
import { distinctUntilChanged, map } from 'rxjs';
import { PageHeader } from '../../shared/components/ui/page-header/page-header';
import { projectDetailsActions } from '../store/project-details/project-details.actions';
import { projectDetailsFeature } from '../store/project-details/project-details.reducer';
import { ErrorPanel } from '../../shared/components/ui/error-panel/error-panel';

@Component({
  selector: 'app-project-details-page',
  imports: [PageHeader, RouterLink, TitleCasePipe, ErrorPanel],
  templateUrl: './project-details.html',
  styleUrl: './project-details.scss',
})
export class ProjectDetailsPage implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly store = inject(Store);
  private readonly destroyRef = inject(DestroyRef);
  private projectId = '';

  protected readonly project = this.store.selectSignal(projectDetailsFeature.selectProject);
  protected readonly status = this.store.selectSignal(projectDetailsFeature.selectStatus);
  protected readonly error = this.store.selectSignal(projectDetailsFeature.selectError);

  ngOnInit(): void {
    this.route.paramMap
      .pipe(
        map((params) => params.get('projectId') ?? ''),
        distinctUntilChanged(),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe((id) => {
        this.projectId = id;
        this.retry();
      });
  }

  protected retry(): void {
    this.store.dispatch(projectDetailsActions.loadRequested({ id: this.projectId }));
  }
}
