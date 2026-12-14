export function requiredValue(value: string | null | undefined): string {
  return value?.trim() ?? '';
}
