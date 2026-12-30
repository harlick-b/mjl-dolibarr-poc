import { useId, useRef, useState } from 'react'
import * as Popover from '@radix-ui/react-popover'
import { Check, ChevronDown } from 'lucide-react'
import { Modal } from '@/components/shared/BusinessModal'
import { Button } from '@/components/ui/button'
import { strings } from '@/locales/fr/PartnerLinkModal'
import { strings as common } from '@/locales/fr/common'

// S5 owns the authorized host, server search/pagination and mutation via Query.
// Mount per account/opening; onConfirm resolves only after a successful link.
export function PartnerLinkModal({
  account,
  partners,
  search,
  onSearch,
  loading = false,
  loadError = false,
  onRetry,
  pagination,
  onConfirm,
  onClose,
  opener,
}) {
  const id = useId()
  const [selected, setSelected] = useState(null)
  const [pickerOpen, setPickerOpen] = useState(false)
  const [confirming, setConfirming] = useState(false)
  const [saving, setSaving] = useState(false)
  const [failed, setFailed] = useState(false)
  const submitLock = useRef(false)
  const confirmOpener = useRef(null)

  async function confirm(event) {
    event.preventDefault()
    if (submitLock.current || !selected) return
    submitLock.current = true
    setSaving(true)
    setFailed(false)
    try {
      await onConfirm({
        user_id: account.id,
        partner_id: selected.id,
        version: account.version,
      })
      onClose()
    } catch {
      setFailed(true)
    } finally {
      submitLock.current = false
      setSaving(false)
    }
  }

  return (
    <>
      <Modal open label={strings.title} onClose={onClose} opener={opener}>
        <form
          onSubmit={(event) => {
            event.preventDefault()
            if (!selected || loading || loadError) return
            setFailed(false)
            setConfirming(true)
          }}
        >
          <div className="min-w-0 break-words">
            <p className="text-sm font-semibold text-navy">
              {account.full_name}
            </p>
            <p className="mt-1 text-[0.8125rem] text-muted-foreground">
              {account.email}
            </p>
          </div>
          <div className="grid min-w-0 gap-2">
            <span id={`${id}-label`} className="text-[0.8125rem] text-navy">
              {strings.partner}
            </span>
            <Popover.Root open={pickerOpen} onOpenChange={setPickerOpen}>
              <Popover.Trigger asChild>
                <Button
                  type="button"
                  variant="outline"
                  aria-labelledby={`${id}-label`}
                  className="w-full justify-between px-3 font-normal text-foreground hover:bg-white"
                >
                  <span className="min-w-0 truncate">
                    {selected?.name || strings.choose}
                  </span>
                  <ChevronDown
                    size={16}
                    className="shrink-0"
                    aria-hidden="true"
                  />
                </Button>
              </Popover.Trigger>
              {/* Keep the popup inside the native dialog's top layer. */}
              <Popover.Content
                align="start"
                sideOffset={8}
                className="z-50 grid max-h-[var(--radix-popover-content-available-height)] w-[var(--radix-popover-trigger-width)] overflow-y-auto rounded-panel border border-border bg-white p-1 shadow-md"
              >
                <div className="p-2">
                  <input
                    type="search"
                    maxLength={200}
                    className="min-w-0 w-full text-sm"
                    aria-label={strings.search}
                    placeholder={strings.search}
                    value={search}
                    onChange={(event) => onSearch(event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key === 'Enter') event.preventDefault()
                    }}
                  />
                </div>
                {loading ? (
                  <p
                    role="status"
                    className="px-3 py-2 text-sm text-muted-foreground"
                  >
                    {strings.loading}
                  </p>
                ) : loadError ? (
                  <div role="alert" className="grid gap-2 p-2 text-sm">
                    <p>{strings.loadFailed}</p>
                    <Button type="button" variant="outline" onClick={onRetry}>
                      {common.retry}
                    </Button>
                  </div>
                ) : partners.length ? (
                  partners.map((partner) => (
                    <Button
                      key={partner.id}
                      type="button"
                      variant="unstyled"
                      aria-pressed={selected?.id === partner.id}
                      className="min-h-10 justify-between rounded-sm px-3 py-2 text-left text-sm hover:bg-selected aria-pressed:bg-selected aria-pressed:text-primary"
                      onClick={() => {
                        setSelected(partner)
                        setPickerOpen(false)
                      }}
                    >
                      <span className="min-w-0 break-words">
                        {partner.name}
                      </span>
                      {selected?.id === partner.id && (
                        <Check
                          size={16}
                          className="shrink-0"
                          aria-hidden="true"
                        />
                      )}
                    </Button>
                  ))
                ) : (
                  <p className="px-3 py-2 text-sm text-muted-foreground">
                    {search ? strings.noMatches : strings.empty}
                  </p>
                )}
                {pagination}
              </Popover.Content>
            </Popover.Root>
          </div>
          <p className="text-sm leading-6 text-muted-foreground">
            {strings.scope}
          </p>
          <div data-ui="modal-actions">
            <Button
              type="button"
              variant="outline"
              className="font-normal"
              onClick={onClose}
            >
              {strings.cancel}
            </Button>
            <Button
              ref={confirmOpener}
              className="font-normal"
              type="submit"
              disabled={!selected || loading || loadError}
            >
              {strings.associate}
            </Button>
          </div>
        </form>
      </Modal>
      {confirming && (
        <Modal
          open
          label={strings.confirmTitle}
          opener={confirmOpener}
          closeDisabled={saving}
          onClose={() => setConfirming(false)}
        >
          <form onSubmit={confirm}>
            <p className="break-words text-sm">
              {strings.formatString(strings.confirmTarget, {
                user: account.full_name || account.email,
                partner: selected.name,
              })}
            </p>
            <p className="text-sm text-navy">{strings.irreversible}</p>
            {failed && (
              <p role="alert" className="text-sm text-danger">
                {strings.saveFailed}
              </p>
            )}
            <div data-ui="modal-actions">
              <Button
                type="button"
                variant="outline"
                className="font-normal"
                disabled={saving}
                onClick={() => setConfirming(false)}
              >
                {strings.cancel}
              </Button>
              <Button type="submit" className="font-normal" loading={saving}>
                {strings.confirmTitle}
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </>
  )
}
