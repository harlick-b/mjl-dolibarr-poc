import { BusinessForm } from '@/components/shared/BusinessForm'
import { Button } from '@/components/ui/button'
import { ApiUrls } from '@/data/ApiUrls'
import { activityLocation } from '@/helpers/activity-navigation'
import { formatDateTime } from '@/helpers/format'
import { strings } from '@/locales/fr/ExecutionView'
import { Link } from '@tanstack/react-router'
import { CheckCircle2 } from 'lucide-react'

import { closureBlockerLabel } from './closure-utils'

export function ClosureSection({ detail, pending, mutate, onCancel }) {
  const blockers = detail.closure_blockers || []
  return (
    <section aria-labelledby="closure-title" className="grid gap-5">
      <h2 id="closure-title">{strings.activityClosure}</h2>
      {detail.closure ? (
        <>
          <p className="border-l-4 border-l-primary bg-background py-3 px-4">
            <CheckCircle2 size={16} aria-hidden="true" /> Activité clôturée
          </p>
          <dl className="grid-cols-[repeat(auto-fit,_minmax(180px,_1fr))] [&_dd]:mt-1 [&_dd]:mr-0 [&_dd]:mb-0 [&_dd]:ml-0 [&_dd]:text-lg [&_dd]:font-semibold [&_dd]:text-navy">
            <div>
              <dt>{strings.closedOn}</dt>
              <dd>
                <time dateTime={detail.closure.closed_at}>
                  {formatDateTime(detail.closure.closed_at)}
                </time>
              </dd>
            </div>
            <div>
              <dt>{strings.closedBy}</dt>
              <dd>{detail.closure.closed_by_name}</dd>
            </div>
          </dl>
          <Button asChild variant="link" className="w-fit px-0">
            <Link {...activityLocation(detail, 'history')}>
              Ouvrir l’historique
            </Link>
          </Button>
        </>
      ) : (
        <>
          <p>
            La clôture confirme que les travaux et le règlement applicable sont
            terminés.
          </p>
          {blockers.length > 0 && (
            <ul>
              {blockers.map((blocker) => (
                <li key={blocker}>{closureBlockerLabel(blocker)}</li>
              ))}
            </ul>
          )}
          {detail.allowed_actions?.includes('close') && (
            <BusinessForm
              className="grid gap-5 [&_>_label]:w-full"
              onSubmit={(event) => {
                event.preventDefault()
                return mutate(ApiUrls.activityClosure(detail.id), {
                  expected_version: detail.version,
                })
              }}
            >
              <label className="grid grid-cols-[auto_1fr] items-center gap-2 [&_input]:size-5">
                <input type="checkbox" required /> Je confirme que l’Activité
                est entièrement réalisée et réglée. *
              </label>
              <div data-ui="modal-actions">
                <Button type="button" variant="outline" onClick={onCancel}>
                  Annuler
                </Button>
                <Button type="submit" disabled={pending || !navigator.onLine}>
                  Confirmer la clôture
                </Button>
              </div>
            </BusinessForm>
          )}
        </>
      )}
    </section>
  )
}
