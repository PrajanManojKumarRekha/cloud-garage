const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/** The Project Service accepts UUIDs; malformed links cannot identify a project. */
export function isProjectId(value: string): boolean {
  return UUID_PATTERN.test(value);
}
