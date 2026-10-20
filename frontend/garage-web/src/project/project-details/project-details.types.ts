export type LatestFindingSeverity = 'HIGH' | 'MEDIUM' | 'LOW';

/** Presentation shape for the Project Details findings panel. */
export interface LatestFindingSummary {
  id: string;
  title: string;
  description: string;
  severity: LatestFindingSeverity;
  category: string;
  confidence: number;
  createdAt: string;
}
