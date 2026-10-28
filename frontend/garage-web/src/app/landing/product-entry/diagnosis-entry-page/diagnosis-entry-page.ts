import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ArchitectureAnimation } from '../components/animations/architecture-animation/architecture-animation';
import { DiagnosisAnimation } from '../components/animations/diagnosis-animation/diagnosis-animation';
import { RepositoryAnimation } from '../components/animations/repository-animation/repository-animation';
import { ProductFeatureCard } from '../../../../shared/components/ui/product-feature-card/product-feature-card';

@Component({
  selector: 'app-diagnosis-entry-page',
  imports: [
    ArchitectureAnimation,
    DiagnosisAnimation,
    ProductFeatureCard,
    RepositoryAnimation,
    RouterLink,
  ],
  templateUrl: './diagnosis-entry-page.html',
  styleUrl: './diagnosis-entry-page.scss',
})
export class DiagnosisEntryPage {}
