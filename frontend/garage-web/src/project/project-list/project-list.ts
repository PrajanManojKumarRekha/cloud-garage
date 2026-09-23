import { Component, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { CommonModule } from '@angular/common';

import { PageHeader } from '../../shared/components/ui/page-header/page-header';
import { Project } from '../shared/project-types';

@Component({
    selector: 'app-project-list-page',
    standalone: true,
    imports: [CommonModule, RouterLink, PageHeader],
    templateUrl: './project-list.html',
    styleUrl: './project-list.scss',
})
export class ProjectListPage {
    // Mock initial list of projects for UI rendering
    protected readonly projects = signal<Project[]>([
        {
        id: 'proj-101',
        name: 'Order Processing Service',
        description: 'Distributed payment and checkout microservice cluster.',
        repositoryUrl: 'https://github.com/example/order-service',
        },
        {
        id: 'proj-102',
        name: 'Authentication Gateway',
        description: 'OAuth2 and JWT token validation service for external clients.',
        repositoryUrl: 'https://github.com/example/auth-gateway',
        },
    ]);
}