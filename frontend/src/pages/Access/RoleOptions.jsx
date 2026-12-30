import { useAccess } from '@/context/AccessProvider'
import { ApiError } from '@/helpers/RestClient'
import { strings as t } from '@/locales/fr/UserPermissions'
import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import useAPI from '@/hooks/useAPI'
import { ApiUrls } from '@/data/ApiUrls'
import { Select } from '@/components/ui/select'
import { Button } from '@/components/ui/button'

export function RoleOptions({
  value,
  onChange,
  allowAdmin = true,
  activeOnly = false,
  emptyLabel,
  ...props
}) {
  const { api } = useAPI()
  const { user } = useAccess()
  const roles = useInfiniteQuery({
    queryKey: ['access-roles', user.id, 'options'],
    initialPageParam: '',
    queryFn: async ({ signal, pageParam }) => {
      const result = await api.request(
        ApiUrls.roles +
          (pageParam ? `?cursor=${encodeURIComponent(pageParam)}` : ''),
        { signal },
      )
      if (
        !Array.isArray(result?.data) ||
        result.data.some(
          (role) =>
            typeof role.id !== 'string' ||
            typeof role.name !== 'string' ||
            typeof role.active !== 'boolean',
        )
      )
        throw new ApiError(t.rolesError, { kind: 'malformed' })
      return result
    },
    getNextPageParam: (page) =>
      page.next
        ? new URL(page.next, 'http://local').searchParams.get('cursor')
        : undefined,
    retry: false,
  })
  const rows = roles.data?.pages.flatMap((page) => page.data ?? []) ?? []
  const missingSelection =
    Boolean(value) && !rows.some((role) => role.id === value)
  const selected = useQuery({
    queryKey: ['access-roles', user.id, 'detail', value],
    queryFn: api.retrieve(ApiUrls.roles, value),
    enabled: missingSelection && !roles.isPending,
    retry: false,
  })
  const options =
    missingSelection && selected.data ? [...rows, selected.data] : rows
  return (
    <div className="min-w-0">
      <Select
        {...props}
        value={value}
        onChange={onChange}
        disabled={roles.isPending || props.disabled}
      >
        <option value="">{emptyLabel}</option>
        {missingSelection && !selected.data && (
          <option value={value} disabled>
            {selected.isError
              ? t.selectedRoleUnavailable
              : t.selectedRoleLoading}
          </option>
        )}
        {options
          .filter(
            (role) =>
              (!activeOnly || role.active) &&
              (allowAdmin || role.profile !== 'ADMIN_PLATEFORME'),
          )
          .map((role) => (
            <option key={role.id} value={role.id}>
              {role.name}
            </option>
          ))}
      </Select>
      {roles.isError && (
        <div role="alert" className="text-sm text-danger">
          Les rôles n’ont pas pu être chargés.{' '}
          <Button variant="ghost" type="button" onClick={() => roles.refetch()}>
            {t.retry}
          </Button>
        </div>
      )}
      {missingSelection && selected.isError && (
        <div role="alert" className="text-sm text-danger">
          {t.selectedRoleError}{' '}
          <Button
            variant="ghost"
            type="button"
            onClick={() => selected.refetch()}
          >
            {t.retry}
          </Button>
        </div>
      )}
      {roles.hasNextPage && (
        <Button
          variant="ghost"
          type="button"
          disabled={roles.isFetching}
          onClick={() => roles.fetchNextPage()}
        >
          {t.moreRoles}
        </Button>
      )}
    </div>
  )
}
