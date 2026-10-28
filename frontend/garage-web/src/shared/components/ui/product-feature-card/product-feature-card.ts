import { Component, input } from '@angular/core';

@Component({
  selector: 'app-product-feature-card',
  imports: [],
  templateUrl: './product-feature-card.html',
  styleUrl: './product-feature-card.scss',
})
export class ProductFeatureCard {
  readonly title = input.required<string>();
  readonly description = input.required<string>();
}
