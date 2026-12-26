import React from 'react'
import { cn } from '@/lib/class-names'

/** Andromeda Galaxy Spiral Logo SVG (replaces Andromeda branding). */
export function AndromedaLogo({ className }: { className?: string }): React.JSX.Element {
  return (
    <svg
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-label="Andromeda"
      className={cn('size-5 shrink-0', className)}
    >
      <defs>
        <linearGradient id="andromeda-grad" x1="2" y1="2" x2="30" y2="30" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#38BDF8" />
          <stop offset="50%" stopColor="#818CF8" />
          <stop offset="100%" stopColor="#34D399" />
        </linearGradient>
      </defs>
      <circle cx="16" cy="16" r="14" fill="#0B1020" stroke="url(#andromeda-grad)" strokeWidth="1.6" />
      <ellipse
        cx="16"
        cy="16"
        rx="11"
        ry="4.8"
        transform="rotate(-28 16 16)"
        stroke="url(#andromeda-grad)"
        strokeWidth="1.8"
      />
      <ellipse
        cx="16"
        cy="16"
        rx="8"
        ry="3.2"
        transform="rotate(32 16 16)"
        stroke="#A78BFA"
        strokeWidth="1.2"
        strokeOpacity="0.85"
      />
      <circle cx="16" cy="16" r="3" fill="url(#andromeda-grad)" />
      <circle cx="23.5" cy="10.5" r="1.2" fill="#34D399" />
      <circle cx="8.5" cy="21" r="1" fill="#38BDF8" />
    </svg>
  )
}

const PALETTES = [
  { bg1: '#0F172A', bg2: '#1E3A8A', accent: '#38BDF8', visor: '#67E8F9' },
  { bg1: '#1E1B4B', bg2: '#4C1D95', accent: '#C084FC', visor: '#F0ABFC' },
  { bg1: '#064E3B', bg2: '#0F766E', accent: '#34D399', visor: '#A7F3D0' },
  { bg1: '#3B0764', bg2: '#831843', accent: '#F472B6', visor: '#FBCFE8' },
  { bg1: '#172554', bg2: '#0E7490', accent: '#22D3EE', visor: '#BAE6FD' },
  { bg1: '#312E81', bg2: '#1D4ED8', accent: '#60A5FA', visor: '#DBEAFE' },
  { bg1: '#1F2937', bg2: '#065F46', accent: '#10B981', visor: '#6EE7B7' },
  { bg1: '#451A03', bg2: '#9A3412', accent: '#FB923C', visor: '#FED7AA' }
] as const

function hashSeed(input: string): number {
  let h = 2166136261
  for (let i = 0; i < input.length; i++) {
    h ^= input.charCodeAt(i)
    h = Math.imul(h, 16777619)
  }
  return Math.abs(h)
}

/** Custom Andromeda Cosmic Android / Star-Bot SVG Avatar (replaces Andromeda sea mascots). */
export function AndromedaCosmicAvatar({
  seed,
  className,
  style
}: {
  seed: string
  className?: string
  style?: React.CSSProperties
}): React.JSX.Element {
  const h = hashSeed(seed || 'andromeda')
  const p = PALETTES[h % PALETTES.length]
  const variant = (h >> 3) % 4
  const gradId = `and-av-${h % 99999}`

  return (
    <span
      className={cn(
        'inline-flex shrink-0 items-center justify-center overflow-hidden rounded-md select-none',
        className
      )}
      style={style}
    >
      <svg viewBox="0 0 40 40" className="size-full" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id={gradId} x1="0" y1="0" x2="40" y2="40" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor={p.bg1} />
            <stop offset="100%" stopColor={p.bg2} />
          </linearGradient>
        </defs>
        <rect width="40" height="40" rx="8" fill={`url(#${gradId})`} />
        {/* Subtle starfield */}
        <circle cx="7" cy="8" r="1" fill="#fff" fillOpacity="0.6" />
        <circle cx="33" cy="9" r="0.9" fill={p.visor} fillOpacity="0.8" />
        <circle cx="32" cy="31" r="1" fill="#fff" fillOpacity="0.5" />

        {/* Antenna / Crown */}
        {variant === 0 ? (
          <>
            <line x1="20" y1="5" x2="20" y2="10" stroke={p.accent} strokeWidth="2" strokeLinecap="round" />
            <circle cx="20" cy="4.5" r="2" fill={p.visor} />
          </>
        ) : variant === 1 ? (
          <>
            <line x1="14" y1="6" x2="16" y2="11" stroke={p.accent} strokeWidth="1.8" strokeLinecap="round" />
            <line x1="26" y1="6" x2="24" y2="11" stroke={p.accent} strokeWidth="1.8" strokeLinecap="round" />
            <circle cx="14" cy="5.5" r="1.6" fill={p.visor} />
            <circle cx="26" cy="5.5" r="1.6" fill={p.visor} />
          </>
        ) : variant === 2 ? (
          <path d="M13 10 L20 4.5 L27 10" stroke={p.visor} strokeWidth="1.8" fill="none" strokeLinecap="round" />
        ) : (
          <ellipse cx="20" cy="7.5" rx="7" ry="2.2" stroke={p.visor} strokeWidth="1.4" fill="none" />
        )}

        {/* Robot Head */}
        <rect x="9" y="10" width="22" height="19" rx="6" fill="#0B1120" stroke={p.accent} strokeWidth="1.6" />
        {/* Side Ears */}
        <rect x="6.5" y="16" width="2.5" height="7" rx="1.2" fill={p.accent} />
        <rect x="31" y="16" width="2.5" height="7" rx="1.2" fill={p.accent} />
        {/* Visor */}
        <rect x="12.5" y="14.5" width="15" height="7.5" rx="3.5" fill={p.bg1} stroke={p.visor} strokeWidth="1.1" />
        {/* Eyes */}
        {variant % 2 === 0 ? (
          <>
            <circle cx="16.8" cy="18.2" r="2" fill={p.visor} />
            <circle cx="23.2" cy="18.2" r="2" fill={p.visor} />
          </>
        ) : (
          <>
            <rect x="14.8" y="17" width="3.8" height="2.4" rx="1.1" fill={p.visor} />
            <rect x="21.4" y="17" width="3.8" height="2.4" rx="1.1" fill={p.visor} />
          </>
        )}
        {/* Mouth / Core indicator */}
        <path d="M16.5 25 Q20 27.2 23.5 25" stroke={p.accent} strokeWidth="1.6" fill="none" strokeLinecap="round" />
        {/* Shoulders */}
        <path d="M11 36 C11 31.5 15 30 20 30 C25 30 29 31.5 29 36" fill={p.accent} fillOpacity="0.85" />
      </svg>
    </span>
  )
}
