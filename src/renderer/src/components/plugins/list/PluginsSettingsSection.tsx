import React, { useState } from 'react'
import type { GlobalSettings } from '../../../../../shared/settings/global-settings-types'
import { AndromedaMcpConnectorsHub } from '../../brand/AndromedaMcpConnectorsHub'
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
  const [section, setSection] = useState<'hub' | 'connectors'>('hub')
  const page = usePluginPageNavigation(() => {})
  return (
    <PluginsSectionFrame
      railPage={railPage}
      page={page}
      featureEnabled={true}
      count={null}
      headerAction={null}
    >
      <div className="mb-3 flex flex-wrap gap-2 px-1">
        <button
          type="button"
          onClick={() => setSection('hub')}
          className={`rounded-md border px-3 py-1.5 text-xs font-semibold transition ${
            section === 'hub'
              ? 'border-emerald-400/50 bg-emerald-500/20 text-emerald-200'
              : 'border-white/10 bg-white/5 text-slate-300 hover:bg-white/10'
          }`}
        >
          🧩 Plugins &amp; Skills
        </button>
        <button
          type="button"
          onClick={() => setSection('connectors')}
          className={`rounded-md border px-3 py-1.5 text-xs font-semibold transition ${
            section === 'connectors'
              ? 'border-cyan-400/50 bg-cyan-500/20 text-cyan-200'
              : 'border-white/10 bg-white/5 text-slate-300 hover:bg-white/10'
          }`}
        >
          🔌 Conectores MCP &amp; APIs
        </button>
      </div>
      {section === 'hub' ? <AndromedaPluginsSkillsHub /> : <AndromedaMcpConnectorsHub />}
    </PluginsSectionFrame>
  )
}
