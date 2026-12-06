import type { Register } from 'claude-code'

// /tidy: runs at once, even mid-turn (immediate). It starts worker/tidy-chats.py in the
// background, which types /rename and /color into every open chat that lacks a name or a
// colour. What it says goes in toasts, not in the command's output: an output row is shown
// only when the turn ends, and the chat's model reads it (seen 6 Dec 2026).
const PYTHONS = ['/opt/homebrew/bin/python3', '/usr/local/bin/python3', '/usr/bin/python3']
const WATCH_MS = 11 * 60 * 1000
const EVERY_MS = 5000

type Status = { started?: number; finished?: number | null; line?: string | null }

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: 'tidy',
      description: 'Name and colour your open chats in the background (keeps names and colours already set)',
      immediate: true,
      isTerminalOnly: true,
    })
    return next(e)
  })

  on('command.run', { command: 'tidy' }, async $ => {
    let python = ''
    for (const p of PYTHONS) {
      try {
        await $.fs.stat(p)
        python = p
        break
      } catch {
        // not here; try the next
      }
    }
    if (!python) {
      $.ui.toast('Tidy needs python3 (Homebrew or the Xcode command line tools).', { timeoutMs: 8000 })
      return {}
    }

    let first = ''
    let statusPath = ''
    try {
      const r = await $.process.run([python, '-I', `${$.plugin.root}/worker/tidy-chats.py`, '--detach'], {
        timeoutMs: 20000,
      })
      const lines = r.stdout.trim().split('\n')
      first = (lines[0] ?? '').trim()
      statusPath = (lines.find(l => l.startsWith('status=')) ?? '').slice('status='.length)
      if (!first) first = `Tidy could not start (exit ${r.exitCode}). ${r.stderr.trim().split('\n').pop() ?? ''}`
    } catch (err) {
      first = `Tidy could not start: ${String(err).slice(0, 200)}`
    }
    $.ui.toast(first, { timeoutMs: 8000 })

    // Watch for the background run's last line and show it once.
    if (statusPath && first.includes('in the background')) {
      const until = Date.now() + WATCH_MS
      let startedAt = 0
      const look = (): void => {
        $.clock.after(EVERY_MS, () => {
          void (async () => {
            let s: Status = {}
            try {
              s = JSON.parse(await $.fs.read(statusPath)) as Status
            } catch {
              s = {}
            }
            if (!startedAt && s.started) startedAt = s.started
            if (s.finished && s.started === startedAt) {
              if (s.line) $.ui.toast(s.line, { timeoutMs: 12000 })
              return
            }
            if (Date.now() < until) look()
          })()
        })
      }
      look()
    }

    return {}
  })
}
