import { formatXof } from '@/helpers/format'
import { strings } from '@/locales/fr/PlanningView'

export const ExpenseCorrectionSummary = ({ amendment }) => (
  <section className="grid gap-3 rounded-md border border-border p-4">
    <h3>{strings.expenseCorrectionTitle}</h3>
    <p className="whitespace-pre-wrap">{amendment.reason}</p>
    {amendment.expense_items.map((row) => (
      <div
        key={row.subtask_id || row.task_id}
        className="grid gap-1 border-b border-border pb-2"
      >
        <strong>{row.name}</strong>
        <span>
          {strings.expenseCurrent} : {formatXof(row.old_amount)}
        </span>
        <span>
          {strings.expenseProposed} : {formatXof(row.new_amount)}
        </span>
      </div>
    ))}
    <p>
      {strings.formatString(
        strings.expenseTotals,
        formatXof(amendment.correction_amount),
      )}
    </p>
  </section>
)
