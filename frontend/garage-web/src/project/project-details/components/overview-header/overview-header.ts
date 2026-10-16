import { Component, input } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-overview-header',
  imports: [RouterLink],
  templateUrl: './overview-header.html',
  styleUrl: './overview-header.scss',
})
export class OverviewHeader {
  readonly name = input.required<string>();
}
