import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import useAPI from '@/hooks/useAPI'
import { ApiUrls } from '@/data/ApiUrls'
import { PartnerLinkModal } from './PartnerLinkModal'
import { Pagination } from '@/components/shared/Pagination'

export function PartnerLink({ account, session, onClose, opener }) {
  const { api } = useAPI()
  const client = useQueryClient()
  const [search, setSearch] = useState('')
  const [cursor, setCursor] = useState('')
  const options = useQuery({
    queryKey: ['partner-link-options', session.user.id, search, cursor],
    queryFn: ({ signal }) =>
      api.request(
        `${ApiUrls.partnerOptions}?${new URLSearchParams({ q: search, ...(cursor ? { cursor } : {}) })}`,
        { signal },
      ),
    retry: false,
  })
  const save = useMutation({
    mutationFn: ({ user_id, partner_id, version }) =>
      api.request(ApiUrls.userPartner(user_id), {
        method: 'POST',
        csrf: session.csrf,
        body: { partner_id, expected_version: version },
      }),
    meta: { localError: true },
  })
  const page = (url) => {
    setCursor(new URL(url, 'http://local').searchParams.get('cursor') ?? '')
  }
  return (
    <PartnerLinkModal
      account={account}
      search={search}
      onSearch={(value) => {
        setSearch(value)
        setCursor('')
      }}
      partners={options.data?.data ?? []}
      loading={options.isFetching}
      loadError={options.isError}
      onRetry={() => options.refetch()}
      pagination={
        <Pagination
          label="Pagination des partenaires"
          canPrevious={Boolean(options.data?.previous)}
          canNext={Boolean(options.data?.next)}
          busy={options.isFetching}
          onPrevious={() => page(options.data.previous)}
          onNext={() => page(options.data.next)}
        />
      }
      onConfirm={async (body) => {
        try {
          await save.mutateAsync(body)
          await client.invalidateQueries({ queryKey: ['access'] })
          await client.invalidateQueries({ queryKey: ['audit-history'] })
          toast.success('Partenaire associé.')
        } catch (error) {
          if (error.status === 409)
            await client.invalidateQueries({ queryKey: ['access'] })
          throw error
        }
      }}
      onClose={onClose}
      opener={opener}
    />
  )
}
