import { strings } from '@/locales/fr/AuditHistoryView'
import {
  activityEventPresentation,
  formatAuditValue,
} from './auditPresentation'

export function EventDetails({ event, inline = false, changesOnly = false }) {
  if (
    !event.reason &&
    !event.changes?.length &&
    (changesOnly || !event.facts?.length)
  )
    return null
  const presentation =
    typeof event.action === 'string'
      ? activityEventPresentation(event)
      : {
          direct: event.facts || [],
          comparisons: event.changes || [],
        }
  const content = (
    <div className="grid gap-2 py-1 text-sm">
      {event.reason && (
        <p className="whitespace-pre-wrap break-words">
          <strong>{strings.reason} :</strong> {event.reason}
        </p>
      )}
      {!changesOnly &&
        presentation.direct.map((fact) => (
          <p key={fact.field} className="break-words">
            {fact.label || fact.field} :{' '}
            {formatAuditValue(fact.after, fact.field)}
          </p>
        ))}
      {presentation.comparisons.length > 0 && (
        <div className="grid gap-2 overflow-x-auto">
          <div className="grid grid-cols-3 gap-3 border-b border-border pb-2 text-xs font-semibold">
            <span>{strings.information}</span>
            <span>{strings.before}</span>
            <span>{strings.after}</span>
          </div>
          {presentation.comparisons.map((change) => (
            <div
              key={change.field}
              className="grid grid-cols-3 gap-3 border-b border-border py-2 text-sm wrap-anywhere"
            >
              <span>
                <strong>{change.label || change.field}</strong>
                <br />
                {change.removed ? strings.removed : strings.change}
              </span>
              <span className="break-words">
                {formatAuditValue(change.before, change.field)}
              </span>
              <span className="break-words">
                {change.removed
                  ? '—'
                  : formatAuditValue(change.after, change.field)}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
  if (inline) return content
  return (
    <details className="mt-2 whitespace-normal break-words">
      <summary className="cursor-pointer text-primary font-medium">
        {strings.details}
      </summary>
      {content}
    </details>
  )
}
