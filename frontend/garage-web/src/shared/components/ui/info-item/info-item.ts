import { Component, input } from '@angular/core';

export type InfoItemState = 'ready' | 'loading' | 'unavailable' | 'error';

@Component({
  selector: 'app-info-item',
  templateUrl: './info-item.html',
  styleUrl: './info-item.scss',
})
export class InfoItem {
  readonly label = input.required<string>();
  readonly value = input<string | null>(null);
  readonly caption = input<string | null>(null);
  readonly state = input<InfoItemState>('ready');
}
