import { strings } from '@/locales/fr/PlanningView'

export function attachmentError(file) {
  if (!file) return ''
  if (file.size > 30 * 1024 * 1024) return strings.attachmentSizeError
  if (!file.size) return strings.attachmentRequiredError
  if (!['application/pdf', 'image/jpeg', 'image/png'].includes(file.type))
    return strings.attachmentTypeError
  return ''
}
