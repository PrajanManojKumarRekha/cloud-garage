import { Component, signal } from '@angular/core';
import { RouterOutlet } from '@angular/router';

@Component({
  selector: 'app-shell',
  imports: [RouterOutlet],
  templateUrl: './app-shell.html',
  styleUrl: './app-shell.scss',
})
export class AppShell {
  // Only routes that declare a `sidebar` outlet entry get the two-column layout.
  protected readonly hasSidebar = signal(false);
}
