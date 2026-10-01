import { Component, inject, OnInit } from '@angular/core';
import { RouterLink } from '@angular/router';
import { CommonModule } from '@angular/common';
import { Store } from '@ngrx/store';

import { PageHeader } from '../../shared/components/ui/page-header/page-header';
import { projectListActions } from '../store/project-list/project-list.actions';
import { projectListFeature } from '../store/project-list/project-list.reducer';
import { ErrorPanel } from '../../shared/components/ui/error-panel/error-panel';

@Component({
  selector: 'app-project-list-page',
  imports: [CommonModule, RouterLink, PageHeader, ErrorPanel],
  templateUrl: './project-list.html',
  styleUrl: './project-list.scss',
})
export class ProjectListPage implements OnInit {
  private readonly store = inject(Store);
  protected readonly result = this.store.selectSignal(projectListFeature.selectResult);
  protected readonly status = this.store.selectSignal(projectListFeature.selectStatus);
  protected readonly error = this.store.selectSignal(projectListFeature.selectError);
  protected readonly skeletonCards = Array.from({ length: 6 });
  private readonly requestedPage = this.store.selectSignal(projectListFeature.selectRequestedPage);

  ngOnInit(): void {
    this.loadPage(0);
  }

  protected loadPage(page: number): void {
    if (page >= 0) this.store.dispatch(projectListActions.loadRequested({ page }));
  }

  protected retry(): void {
    this.loadPage(this.requestedPage());
  }
}
