// Andromeda Cosmic Bot Avatars — inline SVG data URIs preserving all BotMascotId keys.
import type { BotMascotId } from '../../../../shared/bot-avatar'

function makeCosmicBotAvatar(c1: string, c2: string, eyeColor: string, orbitDeg: number, badge: string): string {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">
    <defs>
      <linearGradient id="g" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stop-color="${c1}"/>
        <stop offset="100%" stop-color="${c2}"/>
      </linearGradient>
    </defs>
    <rect width="64" height="64" rx="16" fill="#0B1020"/>
    <ellipse cx="32" cy="32" rx="25" ry="9" transform="rotate(${orbitDeg} 32 32)" stroke="url(#g)" stroke-width="2" opacity="0.65"/>
    <rect x="15" y="18" width="34" height="28" rx="11" fill="#111A33" stroke="url(#g)" stroke-width="2.5"/>
    <circle cx="25.5" cy="31" r="3.4" fill="${eyeColor}"/>
    <circle cx="38.5" cy="31" r="3.4" fill="${eyeColor}"/>
    <path d="M26 39.5c2.2 1.8 9.8 1.8 12 0" stroke="url(#g)" stroke-width="2.2" stroke-linecap="round"/>
    <circle cx="32" cy="11" r="3" fill="${eyeColor}"/>
    <line x1="32" y1="14" x2="32" y2="18" stroke="url(#g)" stroke-width="2"/>
    <text x="53" y="15" fill="${eyeColor}" font-family="system-ui,sans-serif" font-size="8" font-weight="700" text-anchor="end" opacity="0.85">${badge}</text>
  </svg>`
  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`
}

export const BOT_MASCOT_URLS: Record<BotMascotId, string> = {
  A1: makeCosmicBotAvatar('#38BDF8', '#818CF8', '#34D399', -22, '✦'),
  B1: makeCosmicBotAvatar('#34D399', '#38BDF8', '#A5F3FC', 22, '◈'),
  D1: makeCosmicBotAvatar('#818CF8', '#C084FC', '#F0ABFC', -15, '✧'),
  E1: makeCosmicBotAvatar('#F59E0B', '#38BDF8', '#FDE68A', 28, '⚡'),
  F1: makeCosmicBotAvatar('#38BDF8', '#34D399', '#6EE7B7', -28, '◎'),
  G1: makeCosmicBotAvatar('#6366F1', '#38BDF8', '#7DD3FC', 18, '◆'),
  H1: makeCosmicBotAvatar('#EC4899', '#8B5CF6', '#F9A8D4', -18, '✦'),
  H2: makeCosmicBotAvatar('#14B8A6', '#6366F1', '#5EEAD4', 32, '✧'),
  I1: makeCosmicBotAvatar('#0EA5E9', '#34D399', '#38BDF8', -30, '◈'),
  J1: makeCosmicBotAvatar('#8B5CF6', '#38BDF8', '#C4B5FD', 14, '◎'),
  K2: makeCosmicBotAvatar('#10B981', '#06B6D4', '#A7F3D0', -24, '◆'),
  L2: makeCosmicBotAvatar('#F472B6', '#38BDF8', '#FBCFE8', 25, '✦'),
  M1: makeCosmicBotAvatar('#A78BFA', '#34D399', '#DDD6FE', -20, '✧'),
  N1: makeCosmicBotAvatar('#22D3EE', '#818CF8', '#67E8F9', 20, '◈'),
  O1: makeCosmicBotAvatar('#34D399', '#A855F7', '#6EE7B7', -32, '⚡'),
  P3: makeCosmicBotAvatar('#60A5FA', '#34D399', '#BFDBFE', 16, '◎'),
  Q1: makeCosmicBotAvatar('#C084FC', '#38BDF8', '#E9D5FF', -12, '◆'),
  R3: makeCosmicBotAvatar('#2DD4BF', '#818CF8', '#99F6E4', 30, '✦'),
  S2: makeCosmicBotAvatar('#FB7185', '#6366F1', '#FECDD3', -26, '✧'),
  T1: makeCosmicBotAvatar('#38BDF8', '#F59E0B', '#BAE6FD', 24, '◈')
}
