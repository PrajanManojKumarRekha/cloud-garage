import {
  COMPONENT_TYPES,
  ComponentType,
  CreateProjectComponentRequest,
  ProjectComponentDto,
} from '../../shared/data-access/project/project.types';
import { ComponentDraft } from '../project-details/components/component-form/component-form';

const CREATE_COMPONENT_TYPE: Partial<Record<ComponentType, CreateProjectComponentRequest['componentType']>> =
  {
    SERVICE: 'service',
    FRONTEND: 'frontend',
    GATEWAY: 'gateway',
    WORKER: 'worker',
    DATABASE: 'database',
  };

export function toCreateProjectComponentRequest(
  draft: ComponentDraft,
): CreateProjectComponentRequest {
  return {
    repositoryId: draft.repositoryId,
    name: draft.name,
    componentType: CREATE_COMPONENT_TYPE[draft.componentType] ?? 'other',
    description: draft.description,
    technology: draft.technology,
    sourcePath: draft.sourcePath,
  };
}

export function mapProjectComponentResponse(component: ProjectComponentDto): ProjectComponentDto {
  const raw = component.componentType;
  const normalized =
    typeof raw === 'string'
      ? (raw.toUpperCase().replace(/-/g, '_') as ComponentType)
      : raw;
  const componentType = COMPONENT_TYPES.includes(normalized) ? normalized : raw;
  return { ...component, componentType };
}
