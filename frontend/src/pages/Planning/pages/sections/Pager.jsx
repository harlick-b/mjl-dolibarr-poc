import { Pagination } from '@/components/shared/Pagination'

export function Pager({ result, onPage }) {
  return (
    <Pagination
      label="Pagination"
      canPrevious={Boolean(result?.previous)}
      canNext={Boolean(result?.next)}
      onPrevious={() => onPage(result.previous)}
      onNext={() => onPage(result.next)}
    />
  )
}
