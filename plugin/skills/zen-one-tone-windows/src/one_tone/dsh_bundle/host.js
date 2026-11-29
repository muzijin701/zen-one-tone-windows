import { readFileSync } from 'node:fs'
import { join } from 'node:path'

export const inject = ['profileContext']

export function apply(ctx) {
  if (ctx.profileContext.name !== 'desktop') return
  const filename = join(ctx.profileContext.dir, 'one-tone-theme.json')
  ctx.on('webserver/index-inject', (table) => {
    let payload
    try {
      payload = JSON.parse(readFileSync(filename, 'utf8'))
    } catch (error) {
      if (error.code !== 'ENOENT') ctx.logger.warn('Unable to read One-Tone theme data')
      return
    }
    if (payload?.schema !== 1 || !payload.tokens) return
    const entries = Object.entries(payload.tokens)
    const valid = entries.every(([name, pair]) =>
      /^--dsw-[a-z0-9-]+$/.test(name) && pair &&
      ['light', 'dark'].every(mode => typeof pair[mode] === 'string' &&
        (/^#[0-9a-f]{6}$/i.test(pair[mode]) || (name === '--dsw-menu-backdrop-filter' && pair[mode] === 'none')))
    )
    if (valid && entries.length > 0) {
      table.push({ kind: 'global', name: '__ONE_TONE_DSH_PALETTE__', value: payload.tokens })
    }
  })
}
