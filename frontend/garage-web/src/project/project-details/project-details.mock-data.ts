import { LatestFindingSummary } from './project-details.types';

// Temporary UI data until an individual diagnosis finding contract is available.
export const MOCK_LATEST_FINDINGS: LatestFindingSummary[] = [
  {
    id: 'finding-n-plus-one',
    title: 'N+1 queries in predictions',
    description: 'Multiple database queries detected while loading prediction data.',
    severity: 'HIGH',
    category: 'Performance',
    confidence: 92,
    createdAt: '2026-10-19T14:05:00Z',
  },
  {
    id: 'finding-database-index',
    title: 'Inefficient database index',
    description: 'A frequently filtered database column may be missing an index.',
    severity: 'MEDIUM',
    category: 'Database',
    confidence: 78,
    createdAt: '2026-10-18T09:30:00Z',
  },
  {
    id: 'finding-bundle-size',
    title: 'Large bundle size',
    description: 'Frontend bundle size is above the recommended threshold.',
    severity: 'LOW',
    category: 'Frontend',
    confidence: 65,
    createdAt: '2026-10-16T16:45:00Z',
  },
];
