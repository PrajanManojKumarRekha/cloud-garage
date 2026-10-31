import { Component, input } from '@angular/core';
import { RouterLink } from '@angular/router';

/** Repository code the diagnosis could not read; the run still uses everything else. */
@Component({
  selector: 'app-diagnosis-warnings',
  imports: [RouterLink],
  templateUrl: './diagnosis-warnings.html',
  styleUrl: './diagnosis-warnings.scss',
})
export class DiagnosisWarnings {
  readonly warnings = input.required<string[]>();
  readonly projectId = input.required<string>();
}
