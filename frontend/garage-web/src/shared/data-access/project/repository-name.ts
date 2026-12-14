import { RepositoryDto } from './project.types';

/** "owner/name" from the repository's web address, which GitHub and Bitbucket both use. */
export function repositoryFullName(repository: RepositoryDto): string {
  try {
    return new URL(repository.repositoryUrl).pathname.replace(/^\/+|\/+$/g, '') || repository.name;
  } catch {
    return repository.name;
  }
}
