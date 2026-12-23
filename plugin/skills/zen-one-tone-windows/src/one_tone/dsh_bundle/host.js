import { readFileSync } from 'node:fs'
import { join } from 'node:path'

const colors = new Set([
  '--dsw-alias-bg-base',
  '--dsw-alias-bg-layer-1',
  '--dsw-alias-bg-layer-2',
  '--dsw-alias-bg-layer-3',
  '--dsw-alias-bg-overlay',
  '--dsw-alias-border-l1',
  '--dsw-alias-border-l2',
  '--dsw-alias-brand-primary',
  '--dsw-alias-button-primary-hover',
  '--dsw-alias-label-primary',
  '--dsw-alias-label-primary-foreground',
  '--dsw-alias-label-secondary',
  '--dsw-alias-label-tertiary',
  '--dsw-alias-state-error-primary',
  '--dsw-alias-state-success-primary',
  '--dsw-alias-state-warn-label',
  '--dsw-alias-state-warn-primary',
  '--dsw-focus-ring-color',
  '--dsw-menu-surface-fill',
  '--dsw-specific-bubble',
  '--dsw-specific-input-major',
  '--dsw-specific-sidebar-fill',
  '--dsw-specific-sidebar-nav-item-active',
  '--dsw-specific-sidebar-nav-item-active-accent',
])
const families = new Set([
  '--dsw-font-family',
  '--dsh-font-family-text',
  '--dsw-font-mono',
  '--dsh-font-family-code',
  '--ds-font-family-code',
  '--dsh-font-family-terminal',
])
const sizes = new Set([
  '--dsh-content-font-size',
  '--dsh-content-font-size-secondary',
  '--dsh-code-font-size',
  '--dsh-terminal-font-size',
])

function validToken(name, value) {
  if (typeof value !== 'string') return false
  if (colors.has(name)) return /^#[0-9a-f]{6}$/i.test(value)
  if (families.has(name)) return value.trim().length > 0 && !/[\x00-\x1f;{}()<>\\]/.test(value)
  if (sizes.has(name)) return /^(?:[89]|[1-6]\d|7[0-2])px$/.test(value)
  return name === '--dsw-menu-backdrop-filter' && value === 'none'
}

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
      pair && Object.keys(pair).length === 2 &&
      ['light', 'dark'].every(mode => validToken(name, pair[mode]))
    )
    if (valid && entries.length > 0) {
      table.push({ kind: 'global', name: '__ONE_TONE_DSH_PALETTE__', value: payload.tokens })
    }
  })
}
