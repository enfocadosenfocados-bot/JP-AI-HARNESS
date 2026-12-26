import type { GlobalSettings } from '../../../../../shared/settings/global-settings-types'
import { AndromedaPluginsSkillsHub } from './AndromedaPluginsSkillsHub'
import { PluginsSectionFrame } from './PluginsSectionFrame'
import { usePluginPageNavigation } from '../state/use-plugin-page-navigation'

type PluginsSettingsSectionProps = {
  mounted: boolean
  settings: GlobalSettings
  updateSettings: (updates: Partial<GlobalSettings>) => Promise<void>
  railPage?: { onClose: () => void }
}

export function PluginsSettingsSection({
  railPage
}: PluginsSettingsSectionProps): React.JSX.Element {
  const page = usePluginPageNavigation(() => {})
  return (
    <PluginsSectionFrame
      railPage={railPage}
      page={page}
      featureEnabled={true}
      count={null}
      headerAction={null}
    >
      <AndromedaPluginsSkillsHub />
    </PluginsSectionFrame>
  )
}
