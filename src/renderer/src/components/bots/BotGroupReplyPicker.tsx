import { botErrorText } from './bot-presentation'
import { callBotGroupRpc } from '@/lib/bot-group-rpc'
import { updateBot } from '@/lib/bot-catalog'
import { useTranslate } from '@/i18n/use-translate'
import { useState } from 'react'
import { ChevronDown, Check } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import type { Bot } from '../../../../shared/bot-types'
import type { BotGroup, BotGroupReplyMode } from '../../../../shared/bots/bot-group'
import { toast } from 'sonner'
import { BotAvatar } from './BotAvatar'

export function BotGroupReplyPicker({
  group,
  bots,
  label,
  onChange
}: {
  group: BotGroup
  bots: readonly Bot[]
  label: string
  onChange: (group: BotGroup) => void
}): React.JSX.Element {
  const t = useTranslate()
  const [open, setOpen] = useState(false)
  const [engineOpen, setEngineOpen] = useState(false)
  const mode = group.replyMode
  const activeBot = mode.kind === 'bot' ? bots.find((b) => b.id === mode.botId) : bots[0]
  const engineLabels: Record<string, string> = {
    opencode2: 'OpenCode',
    opencode: 'OpenCode',
    claude: 'Claude',
    codex: 'Codex',
    antigravity: 'Antigravity'
  }
  const activeEngineLabel = activeBot ? (engineLabels[activeBot.agent] ?? activeBot.agent) : 'OpenCode'
  const choose = async (replyMode: BotGroupReplyMode) => {
    try {
      const result = await callBotGroupRpc<{ group: BotGroup }>(group, 'bots.groups.update', {
        groupId: group.id,
        revision: group.revision,
        replyMode
      })
      // The host's bots-changed refreshes the catalog; the room takes the result now so its next send carries the new revision.
      onChange(result.group)
      setOpen(false)
    } catch (error) {
      toast.error(botErrorText(error))
    }
  }
  return (
    <div className="flex items-center gap-1">
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          variant="ghost"
          size="xs"
          aria-label={t('bots.groups.repliesValue', 'Replies: {{value0}}', {
            value0: label
          })}
          className="max-w-64"
        >
          <span className="text-chat-foreground-faint">
            {t('bots.groups.repliesPrefix', 'Replies:')}
          </span>
          <span className="truncate text-chat-foreground">{label}</span>
          <ChevronDown className="size-3" />
        </Button>
      </PopoverTrigger>
      <PopoverContent align="start" className="flex w-56 flex-col" wheelScroll>
        <div className="px-2 py-1.5 text-xs font-semibold text-muted-foreground">
          {t('bots.groups.whoAnswers', 'Who answers your messages')}
        </div>
        <div className="popover-scroll-content scrollbar-sleek">
          {bots.map((bot) => (
            <Button
              key={bot.id}
              variant="ghost"
              size="sm"
              className="w-full justify-start"
              onClick={() => void choose({ kind: 'bot', botId: bot.id })}
            >
              <BotAvatar bot={bot} className="size-5" />
              <span className="flex-1 truncate text-left">{bot.name}</span>
              {mode.kind === 'bot' && mode.botId === bot.id ? <Check className="size-4" /> : null}
            </Button>
          ))}
        </div>
        {(['all', 'mentions'] as const).map((kind) => (
          <Button
            key={kind}
            variant="ghost"
            size="sm"
            className="w-full justify-start"
            onClick={() => void choose({ kind })}
          >
            <span className="flex-1 text-left">
              {kind === 'all'
                ? t('bots.groups.allBots', 'All bots')
                : t('bots.groups.onlyWhenMentioned', 'Only when mentioned')}
            </span>
            {mode.kind === kind ? <Check className="size-4" /> : null}
          </Button>
        ))}
        {mode.kind === 'bot' ? (() => {
          const activeBot = bots.find((b) => b.id === mode.botId)
          if (!activeBot) return null
          return (
            <div className="mt-1 border-t border-border/60 pt-1.5">
              <div className="px-2 py-1 text-[11px] font-semibold text-muted-foreground">
                Motor / Proveedor del bot
              </div>
              <div className="grid grid-cols-2 gap-1 px-1.5 pb-1">
                {([
                  ['opencode2', 'OpenCode'],
                  ['claude', 'Claude'],
                  ['codex', 'Codex'],
                  ['antigravity', 'Antigravity']
                ] as const).map(([agentId, agentLabel]) => (
                  <Button
                    key={agentId}
                    variant={activeBot.agent === agentId ? 'secondary' : 'ghost'}
                    size="xs"
                    className="justify-start text-[11px]"
                    onClick={() => {
                      void updateBot(activeBot, { agent: agentId }).then(
                        () => {
                          toast.success(`${activeBot.name} → ${agentLabel}`)
                          setOpen(false)
                        },
                        (err) => toast.error(botErrorText(err))
                      )
                    }}
                  >
                    {agentLabel}
                  </Button>
                ))}
              </div>
            </div>
          )
        })() : null}
      </PopoverContent>
    </Popover>
    {activeBot ? (
      <Popover open={engineOpen} onOpenChange={setEngineOpen}>
        <PopoverTrigger asChild>
          <Button
            variant="ghost"
            size="xs"
            aria-label="Cambiar motor del bot"
            className="gap-1 text-emerald-400 hover:bg-emerald-500/15 hover:text-emerald-300"
          >
            <span className="truncate font-medium">{activeEngineLabel}</span>
            <ChevronDown className="size-3" />
          </Button>
        </PopoverTrigger>
        <PopoverContent align="start" className="flex w-44 flex-col p-1" wheelScroll>
          <div className="px-2 py-1 text-[11px] font-semibold text-muted-foreground">
            Motor / Proveedor
          </div>
          {([
            ['opencode2', 'OpenCode (DeepSeek/Ollama)'],
            ['claude', 'Claude Code'],
            ['codex', 'OpenAI Codex'],
            ['antigravity', 'Antigravity (agy)']
          ] as const).map(([agentId, agentTitle]) => (
            <Button
              key={agentId}
              variant="ghost"
              size="sm"
              className="w-full justify-start text-xs"
              onClick={() => {
                void updateBot(activeBot, { agent: agentId }).then(
                  () => {
                    toast.success(`${activeBot.name} → ${agentTitle}`)
                    setEngineOpen(false)
                  },
                  (err) => toast.error(botErrorText(err))
                )
              }}
            >
              <span className="flex-1 truncate text-left">{agentTitle}</span>
              {activeBot.agent === agentId ? <Check className="size-3.5" /> : null}
            </Button>
          ))}
        </PopoverContent>
      </Popover>
    ) : null}
    </div>
  )
}
