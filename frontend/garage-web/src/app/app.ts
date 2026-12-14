import { Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';

import { SiteHeader } from './layout/site-header/site-header';
import { NoticeBanner } from '../shared/components/ui/notice-banner/notice-banner';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, SiteHeader, NoticeBanner],
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App {}
