import * as Popover from '@radix-ui/react-popover'
import { ChevronDown, Download } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { useProtectedDownload } from '@/hooks/useProtectedDownload'
import { ApiUrls } from '@/data/ApiUrls'
import { strings } from '@/locales/fr/PlanningView'

export function ActivityFicheDownload({ activityId, onDenied }) {
  const [open, setOpen] = useState(false)
  const pdf = useProtectedDownload({
    path: ApiUrls.activityFiche(activityId),
    onDenied,
  })
  const excel = useProtectedDownload({
    path: ApiUrls.activityFicheXlsx(activityId),
    onDenied,
  })
  const pending = pdf.isPending || excel.isPending
  const choose = (download) => {
    setOpen(false)
    download.mutate()
  }
  return (
    <div className="flex items-stretch">
      <Button
        type="button"
        disabled={pending}
        onClick={() => pdf.mutate()}
        variant="activityHeader"
        className="rounded-r-none"
      >
        <Download aria-hidden="true" size={16} />
        {strings.downloadActivityFiche}
      </Button>
      <Popover.Root open={open} onOpenChange={setOpen}>
        <Popover.Trigger asChild>
          <Button
            type="button"
            variant="activityHeader"
            size="icon"
            className="rounded-l-none border-l-0 px-0"
            aria-label={strings.chooseActivityFicheFormat}
            aria-expanded={open}
          >
            <ChevronDown aria-hidden="true" size={16} />
          </Button>
        </Popover.Trigger>
        <Popover.Portal>
          <Popover.Content
            align="end"
            sideOffset={6}
            className="z-50 grid min-w-44 gap-1 rounded-panel border border-border bg-white p-1 shadow-lg"
          >
            <Button
              type="button"
              disabled={pending}
              onClick={() => choose(pdf)}
              variant="unstyled"
              className="justify-start rounded-control px-3 py-2 hover:bg-selected"
            >
              {strings.downloadActivityFichePdf}
            </Button>
            <Button
              type="button"
              disabled={pending}
              onClick={() => choose(excel)}
              variant="unstyled"
              className="justify-start rounded-control px-3 py-2 hover:bg-selected"
            >
              {strings.downloadActivityFicheXlsx}
            </Button>
          </Popover.Content>
        </Popover.Portal>
      </Popover.Root>
    </div>
  )
}
