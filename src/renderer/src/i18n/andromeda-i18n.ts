import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useAppStore } from '@/store'
import { normalizeUiLanguage } from '../../../shared/i18n/ui-language'

export type AndromedaLang = 'es' | 'en' | 'pt' | 'fr' | 'de' | 'zh' | 'ja'

export const ANDROMEDA_LANGUAGES: Array<{ code: AndromedaLang; label: string; short: string }> = [
  { code: 'es', label: 'Español', short: 'ES' },
  { code: 'en', label: 'English', short: 'EN' },
  { code: 'pt', label: 'Português', short: 'PT' },
  { code: 'fr', label: 'Français', short: 'FR' },
  { code: 'de', label: 'Deutsch', short: 'DE' },
  { code: 'zh', label: '中文', short: 'ZH' },
  { code: 'ja', label: '日本語', short: 'JA' }
]

import { bridgeFetch } from '@/lib/andromeda-bridge'

export function normalizeAndromedaLang(raw?: string | null): AndromedaLang {
  const base = (raw || 'es').toLowerCase().split(/[-_]/)[0]
  if (['es', 'en', 'pt', 'fr', 'de', 'zh', 'ja'].includes(base)) {
    return base as AndromedaLang
  }
  return 'es'
}

type Dict = Record<string, string>

const DICT: Record<AndromedaLang, Dict> = {
  es: {
    'nav.guide': 'Guía Maestro',
    'nav.appFactory': 'Creación de Apps',
    'nav.practicalGuide': 'Guía Práctica',
    'nav.marketplace': 'Marketplace',
    'nav.openmodel': 'OpenModel',
    'nav.mcp': 'MCP & APIs',
    'nav.superCompany': 'Super Empresa',
    'nav.research': 'Research',
    'nav.cyber': 'Cyber Lab',
    'nav.setup': 'Setup Auto',
    'nav.enterprise': 'Enterprise',
    'nav.appsec': 'AppSec',
    'nav.plan': 'Mi Plan',
    'mascot.bubble': '¡Hola! Soy Andromeda, tu Asistente Virtual. Puedo hacer todo el harness por ti.',
    'mascot.title': 'Andromeda · Asistente Virtual',
    'mascot.subtitle': '55 herramientas conectadas · Todo el harness',
    'mascot.placeholder': 'Dime qué quieres crear, investigar o automatizar...',
    'mascot.send': 'Enviar',
    'mascot.runAll': 'Construir Todo Automáticamente',
    'mascot.openSuite': 'Suite Completa',
    'mascot.directTool': 'Ejecutar herramienta directa',
    'mascot.runTool': 'Ejecutar',
    'mascot.reset': 'Reiniciar',
    'mascot.q1': 'Crear Super Empresa autónoma',
    'mascot.q2': 'Investigar ciencia multi-país',
    'mascot.q3': 'Equipo ciberseguridad GitHub',
    'mascot.q4': 'Extraer web con Blood Browser',
    'mascot.q5': 'Automatizar con Cron 24/7',
    'mascot.q6': 'Estado modelos Ollama / Free',
    'mascot.q7': 'Crear App rentable (Radar / Foros / Meta $)',
    'mascot.q8': 'Explorar Marketplace Certificado (70/30)',
    'mascot.q9': 'Agentes Móviles & Anuncio de Video',
    'mascot.q10': 'Metas MRR en Outcome Engine'
  },
  en: {
    'nav.guide': 'Master Guide',
    'nav.appFactory': 'App Factory',
    'nav.practicalGuide': 'Practical Guide',
    'nav.marketplace': 'Marketplace',
    'nav.openmodel': 'OpenModel',
    'nav.mcp': 'MCP & APIs',
    'nav.superCompany': 'Super Company',
    'nav.research': 'Research',
    'nav.cyber': 'Cyber Lab',
    'nav.setup': 'Auto Setup',
    'nav.enterprise': 'Enterprise',
    'nav.appsec': 'AppSec',
    'nav.plan': 'My Plan',
    'mascot.bubble': 'Hi! I am Andromeda, your Virtual Assistant. I can run everything in the harness for you.',
    'mascot.title': 'Andromeda · Virtual Assistant',
    'mascot.subtitle': '55 connected tools · Full harness control',
    'mascot.placeholder': 'Tell me what to build, research, or automate...',
    'mascot.send': 'Send',
    'mascot.runAll': 'Build Everything Automatically',
    'mascot.openSuite': 'Full Suite',
    'mascot.directTool': 'Run direct tool',
    'mascot.runTool': 'Run',
    'mascot.reset': 'Reset',
    'mascot.q1': 'Create autonomous Super Company',
    'mascot.q2': 'Run multi-country science lab',
    'mascot.q3': 'Build GitHub cybersecurity team',
    'mascot.q4': 'Browse with Blood Browser',
    'mascot.q5': 'Set up 24/7 Cron automation',
    'mascot.q6': 'Check Ollama / Free models',
    'mascot.q7': 'Build profitable App (Radar / Forums / $ Goal)',
    'mascot.q8': 'Explore Certified Marketplace (70/30)',
    'mascot.q9': 'Mobile Agents & Motion Studio Ad',
    'mascot.q10': 'MRR Goals in Outcome Engine'
  },
  pt: {
    'nav.guide': 'Guia Mestre',
    'nav.appFactory': 'Criação de Apps',
    'nav.practicalGuide': 'Guia Prático',
    'nav.marketplace': 'Marketplace',
    'nav.openmodel': 'OpenModel',
    'nav.mcp': 'MCP & APIs',
    'nav.superCompany': 'Super Empresa',
    'nav.research': 'Pesquisa',
    'nav.cyber': 'Cyber Lab',
    'nav.setup': 'Setup Auto',
    'nav.enterprise': 'Enterprise',
    'nav.appsec': 'AppSec',
    'nav.plan': 'Meu Plano',
    'mascot.bubble': 'Olá! Sou Andromeda, sua Assistente Virtual. Posso fazer tudo no harness por você.',
    'mascot.title': 'Andromeda · Assistente Virtual',
    'mascot.subtitle': '55 ferramentas conectadas · Controle total',
    'mascot.placeholder': 'Diga o que quer criar, pesquisar ou automatizar...',
    'mascot.send': 'Enviar',
    'mascot.runAll': 'Construir Tudo Automaticamente',
    'mascot.openSuite': 'Suite Completa',
    'mascot.directTool': 'Executar ferramenta direta',
    'mascot.runTool': 'Executar',
    'mascot.reset': 'Reiniciar',
    'mascot.q1': 'Criar Super Empresa autônoma',
    'mascot.q2': 'Pesquisa científica global',
    'mascot.q3': 'Equipe cibersegurança GitHub',
    'mascot.q4': 'Extrair web com Blood Browser',
    'mascot.q5': 'Automatizar com Cron 24/7',
    'mascot.q6': 'Status modelos Ollama / Free',
    'mascot.q7': 'Criar App lucrativo (Radar / Fóruns / Meta $)',
    'mascot.q8': 'Explorar Marketplace Certificado (70/30)',
    'mascot.q9': 'Agentes Móveis & Anúncio em Vídeo',
    'mascot.q10': 'Metas MRR no Outcome Engine'
  },
  fr: {
    'nav.guide': 'Guide Maître',
    'nav.appFactory': "Création d'Apps",
    'nav.practicalGuide': 'Guide Pratique',
    'nav.marketplace': 'Marketplace',
    'nav.openmodel': 'OpenModel',
    'nav.mcp': 'MCP & APIs',
    'nav.superCompany': 'Super Entreprise',
    'nav.research': 'Recherche',
    'nav.cyber': 'Cyber Lab',
    'nav.setup': 'Setup Auto',
    'nav.enterprise': 'Enterprise',
    'nav.appsec': 'AppSec',
    'nav.plan': 'Mon Plan',
    'mascot.bubble': 'Bonjour ! Je suis Andromeda, votre Assistant Virtuel. Je pilote tout le harness pour vous.',
    'mascot.title': 'Andromeda · Assistant Virtuel',
    'mascot.subtitle': '55 outils connectés · Contrôle complet',
    'mascot.placeholder': 'Dites-moi quoi construire, rechercher ou automatiser...',
    'mascot.send': 'Envoyer',
    'mascot.runAll': 'Tout Construire Automatiquement',
    'mascot.openSuite': 'Suite Complète',
    'mascot.directTool': 'Exécuter un outil direct',
    'mascot.runTool': 'Lancer',
    'mascot.reset': 'Réinitialiser',
    'mascot.q1': 'Créer une Super Entreprise',
    'mascot.q2': 'Recherche scientifique mondiale',
    'mascot.q3': 'Équipe cybersécurité GitHub',
    'mascot.q4': 'Naviguer avec Blood Browser',
    'mascot.q5': 'Automatiser avec Cron 24/7',
    'mascot.q6': 'Statut modèles Ollama / Free',
    'mascot.q7': 'Créer une App rentable (Radar / Forums / Objectif $)',
    'mascot.q8': 'Explorer le Marketplace Certifié (70/30)',
    'mascot.q9': 'Agents Mobiles & Pub Vidéo',
    'mascot.q10': 'Objectifs MRR (Outcome Engine)'
  },
  de: {
    'nav.guide': 'Master Guide',
    'nav.appFactory': 'App Factory',
    'nav.practicalGuide': 'Praxisleitfaden',
    'nav.marketplace': 'Marketplace',
    'nav.openmodel': 'OpenModel',
    'nav.mcp': 'MCP & APIs',
    'nav.superCompany': 'Super Firma',
    'nav.research': 'Forschung',
    'nav.cyber': 'Cyber Lab',
    'nav.setup': 'Auto Setup',
    'nav.enterprise': 'Enterprise',
    'nav.appsec': 'AppSec',
    'nav.plan': 'Mein Plan',
    'mascot.bubble': 'Hallo! Ich bin Andromeda, dein Virtueller Assistent. Ich steuere das gesamte Harness.',
    'mascot.title': 'Andromeda · Virtueller Assistent',
    'mascot.subtitle': '55 verbundene Tools · Vollkontrolle',
    'mascot.placeholder': 'Sag mir, was ich bauen, forschen oder automatisieren soll...',
    'mascot.send': 'Senden',
    'mascot.runAll': 'Alles Automatisch Erstellen',
    'mascot.openSuite': 'Volle Suite',
    'mascot.directTool': 'Tool direkt ausführen',
    'mascot.runTool': 'Starten',
    'mascot.reset': 'Zurücksetzen',
    'mascot.q1': 'Autonome Super-Firma erstellen',
    'mascot.q2': 'Globale Wissenschaftsforschung',
    'mascot.q3': 'GitHub Cybersecurity-Team',
    'mascot.q4': 'Mit Blood Browser browsen',
    'mascot.q5': '24/7 Cron-Automatisierung',
    'mascot.q6': 'Ollama / Free Modelle prüfen',
    'mascot.q7': 'Profitable App bauen (Radar / Foren / $-Ziel)',
    'mascot.q8': 'Zertifizierten Marketplace öffnen (70/30)',
    'mascot.q9': 'Mobile Agents & Video-Anzeige',
    'mascot.q10': 'MRR-Ziele im Outcome Engine'
  },
  zh: {
    'nav.guide': '总向导',
    'nav.appFactory': '应用工厂',
    'nav.practicalGuide': '实用指南',
    'nav.marketplace': '应用市场',
    'nav.openmodel': '模型',
    'nav.mcp': 'MCP/API',
    'nav.superCompany': '超级公司',
    'nav.research': '科研实验室',
    'nav.cyber': '安全实验室',
    'nav.setup': '自动配置',
    'nav.enterprise': '企业版',
    'nav.appsec': '代码审计',
    'nav.plan': '我的方案',
    'mascot.bubble': '你好！我是 Andromeda，你的虚拟助手。我可以帮你操作全部功能。',
    'mascot.title': 'Andromeda · 虚拟助手',
    'mascot.subtitle': '已连接 55 个工具 · 全功能控制',
    'mascot.placeholder': '告诉我你想构建、研究或自动化的任务...',
    'mascot.send': '发送',
    'mascot.runAll': '全部自动构建执行',
    'mascot.openSuite': '完整套件',
    'mascot.directTool': '直接执行工具',
    'mascot.runTool': '运行',
    'mascot.reset': '重置',
    'mascot.q1': '创建自动化超级公司',
    'mascot.q2': '启动多国科学研究',
    'mascot.q3': '构建 GitHub 安全团队',
    'mascot.q4': '使用 Blood Browser 抓取',
    'mascot.q5': '配置 24/7 定时任务',
    'mascot.q6': '检查 Ollama / 免费模型',
    'mascot.q7': '创建盈利应用（雷达 / 论坛 / 营收目标）',
    'mascot.q8': '浏览认证应用市场 (70/30)',
    'mascot.q9': '移动代理与视频广告',
    'mascot.q10': 'Outcome Engine MRR 目标'
  },
  ja: {
    'nav.guide': 'マスターガイド',
    'nav.appFactory': 'アプリ作成',
    'nav.practicalGuide': '実践ガイド',
    'nav.marketplace': 'マーケット',
    'nav.openmodel': 'モデル',
    'nav.mcp': 'MCP/API',
    'nav.superCompany': 'スーパー企業',
    'nav.research': '研究ラボ',
    'nav.cyber': 'セキュリティ',
    'nav.setup': '自動設定',
    'nav.enterprise': 'エンタープライズ',
    'nav.appsec': 'AppSec',
    'nav.plan': 'プラン',
    'mascot.bubble': 'こんにちは！Andromeda（バーチャルアシスタント）です。全機能を自動実行できます。',
    'mascot.title': 'Andromeda · 仮想アシスタント',
    'mascot.subtitle': '55 ツール接続済み · 完全制御',
    'mascot.placeholder': '構築・研究・自動化したい内容を入力...',
    'mascot.send': '送信',
    'mascot.runAll': 'すべて自動構築',
    'mascot.openSuite': 'フルスイート',
    'mascot.directTool': 'ツールを直接実行',
    'mascot.runTool': '実行',
    'mascot.reset': 'リセット',
    'mascot.q1': '自律型スーパー企業を作成',
    'mascot.q2': '多国間科学研究を開始',
    'mascot.q3': 'GitHub セキュリティチーム',
    'mascot.q4': 'Blood Browser で取得',
    'mascot.q5': '24/7 Cron 自動化設定',
    'mascot.q6': 'Ollama / 無料モデル確認',
    'mascot.q7': '収益アプリ作成（レーダー / フォーラム / 目標）',
    'mascot.q8': '認定マーケットプレイスを開く (70/30)',
    'mascot.q9': 'モバイルエージェント＆動画広告',
    'mascot.q10': 'Outcome Engine MRR 目標'
  }
}

export function useAndromedaI18n(): {
  lang: AndromedaLang
  tA: (key: string, fallback?: string) => string
  setGlobalLanguage: (code: AndromedaLang) => Promise<void>
} {
  const { i18n } = useTranslation()
  const [lang, setLang] = useState<AndromedaLang>(() => {
    const saved = typeof window !== 'undefined' ? window.localStorage.getItem('andromeda.lang') : null
    return normalizeAndromedaLang(saved || 'es')
  })

  useEffect(() => {
    const onChanged = (ev: Event): void => {
      const next = normalizeAndromedaLang((ev as CustomEvent<string>).detail)
      setLang(next)
    }
    window.addEventListener('andromeda:language-changed', onChanged)
    return () => window.removeEventListener('andromeda:language-changed', onChanged)
  }, [])

  useEffect(() => {
    const saved = typeof window !== 'undefined' ? window.localStorage.getItem('andromeda.lang') : null
    if (saved) return
    let cancelled = false
    void (async () => {
      try {
        const resp = await bridgeFetch(`/settings/language`)
        const data = (await resp.json()) as { ok?: boolean; language?: string }
        if (!cancelled && data.ok && data.language) {
          setLang(normalizeAndromedaLang(data.language))
        }
      } catch {
        // ignore offline
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  const tA = useCallback(
    (key: string, fallback?: string): string => {
      return DICT[lang]?.[key] ?? DICT.es[key] ?? fallback ?? key
    },
    [lang]
  )

  const setGlobalLanguage = useCallback(
    async (code: AndromedaLang): Promise<void> => {
      const next = normalizeAndromedaLang(code)
      setLang(next)
      if (typeof window !== 'undefined') {
        window.localStorage.setItem('andromeda.lang', next)
      }
      // 1. Switch core UI language (react-i18next + Zustand store)
      try {
        await i18n.changeLanguage(next)
      } catch {
        // ignore
      }
      try {
        const st = useAppStore.getState() as unknown as {
          updateSettings?: (patch: { uiLanguage: unknown }) => Promise<void> | void
        }
        if (typeof st.updateSettings === 'function') {
          await st.updateSettings({ uiLanguage: normalizeUiLanguage(next) })
        }
      } catch {
        // ignore
      }
      // 2. Persist language in backend so Guía Maestro, Research, Cyber & Bots respond in it
      try {
        await bridgeFetch(`/settings/language`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ language: next, resetWelcome: false })
        })
      } catch {
        // ignore offline
      }
      // 3. Notify all Andromeda tabs & Floating Mascot
      window.dispatchEvent(new CustomEvent('andromeda:language-changed', { detail: next }))
    },
    [i18n]
  )

  return { lang, tA, setGlobalLanguage }
}
