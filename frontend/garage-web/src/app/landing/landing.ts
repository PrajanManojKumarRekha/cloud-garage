import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-landing',
  imports: [RouterLink],
  templateUrl: './landing.html',
  styleUrl: './landing.scss',
})
export class Landing {
  readonly stars = Array.from({ length: 28 }, (_, i) => ({
    x: (i * 37 + 7) % 100,
    y: (i * 23 + 11) % 100,
  }));
}
