import { createElement } from 'react'
import type { LucideProps } from 'lucide-react'
import logo from '../../../../../../resources/logo.svg'
import { cn } from '@/lib/class-names'

export function OrcaLogoSettingsIcon({ className }: LucideProps): React.JSX.Element {
  return createElement('img', {
    src: logo,
    alt: 'Andromeda',
    'aria-hidden': true,
    className: cn('object-contain', className)
  })
}
