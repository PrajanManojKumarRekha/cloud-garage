import { Component, input } from '@angular/core';

import { ProjectComponentDto } from '../../../../shared/data-access/project/project.types';

@Component({
  selector: 'app-project-components',
  imports: [],
  templateUrl: './project-components.html',
  styleUrl: './project-components.scss',
})
export class ProjectComponents {
  readonly components = input.required<ProjectComponentDto[]>();
}
