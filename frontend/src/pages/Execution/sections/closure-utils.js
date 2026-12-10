import { strings } from '@/locales/fr/ExecutionView'

export function closureBlockerLabel(blocker) {
  return strings.closureBlockers[blocker] || strings.closureBlockers.fallback
}
