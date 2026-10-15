import { Component, input } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-overview-header',
  imports: [RouterLink],
  templateUrl: './overview-header.html',
  styleUrl: './overview-header.scss',
})
export class OverviewHeader {
  readonly projectId = input.required<string>();
  readonly name = input.required<string>();
  readonly description = input<string | null>(null);
}
