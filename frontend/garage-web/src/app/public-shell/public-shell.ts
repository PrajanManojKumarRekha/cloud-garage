import { Component, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, NavigationEnd, Router, RouterOutlet } from '@angular/router';
import { filter } from 'rxjs';

@Component({
  selector: 'app-public-shell',
  imports: [RouterOutlet],
  templateUrl: './public-shell.html',
  styleUrl: './public-shell.scss',
  host: { '[class.flush]': 'flush()' },
})
export class PublicShell {
  private readonly route = inject(ActivatedRoute);

  // Landing opts out of the 45px inset via `data.flush` on its route, not DOM detection.
  protected readonly flush = signal(this.readFlush());

  constructor() {
    inject(Router)
      .events.pipe(
        filter((event): event is NavigationEnd => event instanceof NavigationEnd),
        takeUntilDestroyed(),
      )
      .subscribe(() => this.flush.set(this.readFlush()));
  }

  private readFlush(): boolean {
    let current = this.route.snapshot;
    while (current.firstChild) {
      current = current.firstChild;
    }
    return current.data['flush'] === true;
  }
}
