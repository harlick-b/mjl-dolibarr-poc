export function periodSpansYears(start, end) {
  const startYear = calendarYear(start)
  const endYear = calendarYear(end)
  return startYear !== null && endYear !== null && startYear !== endYear
}

export function activityPeriodSpansYears(row) {
  const start = row?.approved_revision_id
    ? row.approved_planned_start
    : row?.planned_start
  const end = row?.approved_revision_id
    ? row.approved_planned_end
    : row?.planned_end
  return periodSpansYears(start, end)
}

export function activityDetailPeriodSpansYears(item) {
  const period = item?.approved ?? item
  return periodSpansYears(period?.planned_start, period?.planned_end)
}

function calendarYear(value) {
  const match = /^(\d{4})-(\d{2})-(\d{2})(?:$|T)/.exec(value || '')
  if (!match) return null
  const year = Number(match[1])
  const month = Number(match[2])
  const day = Number(match[3])
  const date = new Date(Date.UTC(year, month - 1, day))
  return date.getUTCFullYear() === year &&
    date.getUTCMonth() + 1 === month &&
    date.getUTCDate() === day
    ? year
    : null
}
