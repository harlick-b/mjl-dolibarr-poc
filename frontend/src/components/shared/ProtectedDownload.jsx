import { useProtectedDownload } from '@/hooks/useProtectedDownload'
import { Button } from '@/components/ui/button'

export function ProtectedDownload({
  path,
  children,
  className,
  size,
  variant = 'outline',
  onDenied,
  scope,
}) {
  const download = useProtectedDownload({ path, onDenied, scope })
  return (
    <Button
      className={className}
      disabled={download.isPending}
      onClick={() => download.mutate()}
      type="button"
      variant={variant}
      size={size}
    >
      {children}
    </Button>
  )
}
