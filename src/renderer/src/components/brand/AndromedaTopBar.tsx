import React, { useEffect, useState } from 'react'
import {
  BookOpen,
  Building2,
  Cloud,
  Compass,
  Cpu,
  Globe,
  KeyRound,
  Laptop,
  Microscope,
  Plug,
  Rocket,
  Settings2,
  ShieldAlert,
  ShieldCheck,
  Smartphone,
  Store
} from 'lucide-react'
import { ANDROMEDA_LANGUAGES, type AndromedaLang, useAndromedaI18n } from '@/i18n/andromeda-i18n'
import { getBridgeConfig } from '@/lib/andromeda-bridge'
import { FreefallWindowsButton } from '../native-chat/composer/controls/FreefallWindowsButton'
import { AndromedaLogo } from './AndromedaBrand'
import { AndromedaActivityMonitor } from './AndromedaActivityMonitor'

export function AndromedaTopBar(): React.JSX.Element {
  const { lang, tA, setGlobalLanguage } = useAndromedaI18n()
  const isEs = lang === 'es'
  const [bridgeMode, setBridgeMode] = useState<'local' | 'cloud'>(() => getBridgeConfig().mode)

  useEffect(() => {
    const onChanged = (): void => setBridgeMode(getBridgeConfig().mode)
    window.addEventListener('andromeda:bridge-changed', onChanged)
    return () => window.removeEventListener('andromeda:bridge-changed', onChanged)
  }, [])

  const openTab = (tabId: string, sub?: string): void => {
    window.dispatchEvent(
      new CustomEvent('andromeda:open-tab', {
        detail: sub ? { tab: tabId, sub } : tabId
      })
    )
  }

  return (
    <header
      className="andromeda-topbar flex h-9 shrink-0 select-none items-center justify-between gap-2 overflow-hidden px-2.5 text-xs text-slate-200"
      data-andromeda-topbar="true"
    >
      <div className="flex shrink-0 items-center gap-1.5">
        <AndromedaLogo className="size-4 shrink-0" />
        <span className="andromeda-display whitespace-nowrap bg-gradient-to-r from-sky-300 via-emerald-300 to-indigo-300 bg-clip-text text-[12.5px] font-bold tracking-wider text-transparent">
          ANDROMEDA OS
        </span>
      </div>

      <nav className="flex min-w-0 flex-1 items-center justify-start gap-1 overflow-x-auto whitespace-nowrap pl-1">
        <button
          type="button"
          onClick={() => openTab('guide')}
          className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border border-cyan-400/50 bg-gradient-to-r from-cyan-500/20 to-emerald-500/20 px-1.5 py-0.5 text-[10.5px] font-bold text-cyan-200 transition hover:from-cyan-500/30 hover:to-emerald-500/30"
          title={tA('nav.guide')}
        >
          <Compass className="size-3 shrink-0 text-cyan-300" />
          <span className="hidden 2xl:inline">{tA('nav.guide')}</span>
          <span className="2xl:hidden">{isEs ? 'Guía' : 'Guide'}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('practical-guide')}
          className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border border-emerald-400/35 bg-emerald-500/10 px-1.5 py-0.5 text-[10.5px] font-semibold text-emerald-300 transition hover:bg-emerald-500/20"
          title={tA('nav.practicalGuide')}
        >
          <BookOpen className="size-3 shrink-0" />
          <span className="hidden 2xl:inline">{tA('nav.practicalGuide')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('marketplace')}
          className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border border-amber-400/45 bg-gradient-to-r from-emerald-500/20 to-amber-500/20 px-1.5 py-0.5 text-[10.5px] font-bold text-amber-200 transition hover:from-emerald-500/30 hover:to-amber-500/30"
          title={tA('nav.marketplace')}
        >
          <Store className="size-3 shrink-0 text-emerald-300" />
          <span>{tA('nav.marketplace')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('app-factory')}
          className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border border-violet-400/35 bg-violet-500/10 px-1.5 py-0.5 text-[10.5px] font-semibold text-violet-200 transition hover:bg-violet-500/20"
          title={tA('nav.appFactory')}
        >
          <Smartphone className="size-3 shrink-0 text-violet-300" />
          <span className="hidden 2xl:inline">{tA('nav.appFactory')}</span>
          <span className="hidden lg:inline 2xl:hidden">Apps</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('openmodel-ollama')}
          className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border border-teal-400/45 bg-teal-500/15 px-1.5 py-0.5 text-[10.5px] font-bold text-teal-200 transition hover:bg-teal-500/25"
          title={tA('nav.openmodel')}
        >
          <Cpu className="size-3 shrink-0 text-teal-300" />
          <span className="hidden 2xl:inline">{tA('nav.openmodel')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('mcp-connectors')}
          className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border border-indigo-400/45 bg-indigo-500/15 px-1.5 py-0.5 text-[10.5px] font-bold text-indigo-200 transition hover:bg-indigo-500/25"
          title={tA('nav.mcp')}
        >
          <Plug className="size-3 shrink-0 text-indigo-300" />
          <span className="hidden 2xl:inline">{tA('nav.mcp')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('super-company')}
          className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border border-emerald-500/35 bg-emerald-500/15 px-1.5 py-0.5 text-[10.5px] font-semibold text-emerald-200 transition hover:bg-emerald-500/25"
          title={tA('nav.superCompany')}
        >
          <Rocket className="size-3 shrink-0 text-emerald-300" />
          <span className="hidden 2xl:inline">{tA('nav.superCompany')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('research-lab')}
          className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border border-cyan-500/35 bg-cyan-500/15 px-1.5 py-0.5 text-[10.5px] font-medium text-cyan-200 transition hover:bg-cyan-500/25"
          title={tA('nav.research')}
        >
          <Microscope className="size-3 shrink-0 text-cyan-300" />
          <span className="hidden 2xl:inline">{tA('nav.research')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('cybersecurity-lab')}
          className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border border-amber-500/35 bg-amber-500/15 px-1.5 py-0.5 text-[10.5px] font-medium text-amber-200 transition hover:bg-amber-500/25"
          title={tA('nav.cyber')}
        >
          <ShieldAlert className="size-3 shrink-0 text-amber-300" />
          <span className="hidden 2xl:inline">{tA('nav.cyber')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('setup-auto')}
          className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border border-sky-500/30 bg-sky-500/10 px-1.5 py-0.5 text-[10.5px] font-medium text-sky-200 transition hover:bg-sky-500/20"
          title={tA('nav.setup')}
        >
          <Settings2 className="size-3 shrink-0" />
          <span className="hidden 2xl:inline">{tA('nav.setup')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('enterprise')}
          className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border border-violet-500/30 bg-violet-500/10 px-1.5 py-0.5 text-[10.5px] font-medium text-violet-200 transition hover:bg-violet-500/20"
          title={tA('nav.enterprise')}
        >
          <Building2 className="size-3 shrink-0" />
          <span className="hidden 2xl:inline">{tA('nav.enterprise')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('security')}
          className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border border-white/15 bg-white/5 px-1.5 py-0.5 text-[10.5px] font-medium text-slate-200 transition hover:bg-white/10"
          title={tA('nav.appsec')}
        >
          <ShieldCheck className="size-3 shrink-0 text-emerald-300" />
          <span className="hidden 2xl:inline">{tA('nav.appsec')}</span>
        </button>
        <button
          type="button"
          onClick={() => openTab('enterprise', 'license')}
          className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border border-amber-400/30 bg-amber-500/10 px-1.5 py-0.5 text-[10.5px] font-medium text-amber-200 transition hover:bg-amber-500/20"
          title={tA('nav.plan')}
        >
          <KeyRound className="size-3 shrink-0" />
          <span className="hidden 2xl:inline">{tA('nav.plan')}</span>
        </button>

        {/* Live Mission Control Pill */}
        <AndromedaActivityMonitor />

        {/* Local / Cloud 24/7 Switcher Pill */}
        <button
          type="button"
          data-bridge-mode-pill="true"
          onClick={() => openTab('enterprise', 'license')}
          className={`inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border px-1.5 py-0.5 text-[10.5px] font-semibold transition ${
            bridgeMode === 'cloud'
              ? 'border-emerald-400/55 bg-emerald-500/20 text-emerald-200 hover:bg-emerald-500/30'
              : 'border-white/15 bg-slate-800/80 text-slate-200 hover:bg-slate-700'
          }`}
          title={
            bridgeMode === 'cloud'
              ? isEs
                ? 'Conectado a Cloud 24/7 — clic para gestionar'
                : 'Connected to Cloud 24/7 — click to manage'
              : isEs
                ? 'Modo Local — clic para conectar Cloud 24/7'
                : 'Local mode — click to connect Cloud 24/7'
          }
        >
          {bridgeMode === 'cloud' ? (
            <Cloud className="size-3 shrink-0 text-emerald-300" />
          ) : (
            <Laptop className="size-3 shrink-0 text-slate-300" />
          )}
          <span className="hidden sm:inline">{bridgeMode === 'cloud' ? 'Cloud' : 'Local'}</span>
        </button>

        <button
          type="button"
          onClick={() => openTab('enterprise', 'license')}
          className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border border-emerald-500/40 bg-emerald-500/15 px-1.5 py-0.5 text-[10.5px] font-semibold text-emerald-200 transition hover:bg-emerald-500/25"
          title={isEs ? 'App Móvil PWA y Código QR' : 'Mobile PWA & QR Code'}
        >
          <Smartphone className="size-3 shrink-0" />
          <span className="hidden 2xl:inline">{isEs ? 'Móvil QR' : 'Mobile QR'}</span>
        </button>
        <label
          className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border border-sky-400/40 bg-sky-500/15 px-1.5 py-0.5 text-[10.5px] text-sky-100 transition hover:bg-sky-500/25"
          title={isEs ? 'Cambiar idioma global de Andromeda OS' : 'Change full harness language'}
        >
          <Globe className="size-3 shrink-0 text-sky-300" />
          <select
            value={lang}
            onChange={(e) => void setGlobalLanguage(e.target.value as AndromedaLang)}
            aria-label={isEs ? 'Idioma global' : 'Global Language'}
            className="cursor-pointer bg-transparent text-[10.5px] font-bold text-sky-100 outline-none"
          >
            {ANDROMEDA_LANGUAGES.map((l) => (
              <option key={l.code} value={l.code} className="bg-[#0b1120] text-white">
                {l.short}
              </option>
            ))}
          </select>
        </label>

        <div className="hidden">
          <FreefallWindowsButton listenGlobalEvent />
        </div>
      </nav>
    </header>
  )
}
