import { Button } from '@/components/ui/button'
import { strings } from '@/locales/fr/PlanningView'
import { useRef, useState } from 'react'
import { ActivityWorkflowDialog } from '../../components/ActivityWorkflowDialog'

export function useActivityWorkflowActions({
  item,
  user,
  blocked,
  programmingIncomplete,
  executionContext,
  execution,
  executionReady = true,
  executionLoading = false,
  executionError = false,
  onRetryExecution = () => {},
  onSubmit,
}) {
  const [action, setAction] = useState('')
  const opener = useRef(null)
  const open = (event, nextAction) => {
    opener.current = event.currentTarget
    setAction(nextAction)
  }
  const administrativeActions = [
    ['open_amendment', strings.openAmendment],
    ['cancel_amendment', strings.cancelAmendment],
    [
      'request_withdrawal',
      item.withdrawal ? strings.correctWithdrawal : strings.requestWithdrawal,
    ],
    ['cancel_withdrawal', strings.cancelWithdrawal],
    [
      'request_transfer',
      item.transfer ? strings.correctTransfer : strings.requestTransfer,
    ],
    ['cancel_transfer', strings.cancelTransfer],
  ]

  return {
    reviewActions: ['return', 'prevalidate', 'approve'].some((candidate) =>
      item.allowed_actions.includes(candidate),
    ) ? (
      <div className="grid gap-3 border-t border-border p-5">
        {item.allowed_actions.includes('return') && (
          <Button
            type="button"
            variant="outline"
            disabled={blocked}
            onClick={(event) => open(event, 'return')}
          >
            {strings.returnCorrection}
          </Button>
        )}
        {[
          ['prevalidate', strings.prevalidate],
          ['approve', strings.approve],
        ].map(([candidate, label]) =>
          item.allowed_actions.includes(candidate) ? (
            <Button
              type="button"
              key={candidate}
              disabled={blocked}
              onClick={(event) => open(event, candidate)}
            >
              {label}
            </Button>
          ) : null,
        )}
      </div>
    ) : null,
    administrativeActions: administrativeActions.some(([candidate]) =>
      item.allowed_actions.includes(candidate),
    ) ? (
      <div className="grid gap-3 border-t border-border p-5">
        {administrativeActions.map(([candidate, label]) =>
          item.allowed_actions.includes(candidate) ? (
            <Button
              type="button"
              key={candidate}
              variant="outline"
              disabled={
                blocked ||
                (candidate === 'request_transfer' && executionLoading)
              }
              onClick={(event) => open(event, candidate)}
            >
              {label}
            </Button>
          ) : null,
        )}
      </div>
    ) : null,
    submissionAction:
      (!executionContext || item.amendment?.expense_items?.length > 0) &&
      item.allowed_actions.includes('submit') &&
      (!programmingIncomplete || item.amendment?.expense_items?.length > 0) ? (
        <div className="mt-8 flex justify-end">
          <Button disabled={blocked} onClick={(event) => open(event, 'submit')}>
            {strings.submitReview}
          </Button>
        </div>
      ) : null,
    dialog: (
      <ActivityWorkflowDialog
        key={action}
        action={action}
        item={item}
        user={user}
        blocked={blocked}
        execution={execution}
        executionReady={executionReady}
        executionError={executionError}
        onRetryExecution={onRetryExecution}
        opener={opener}
        onClose={() => setAction('')}
        onSubmit={onSubmit}
      />
    ),
  }
}
