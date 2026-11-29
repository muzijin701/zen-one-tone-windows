// Runs under the pinned Desktop's Node runtime with its own YAML parser.
const { readFileSync } = require('node:fs')
const yaml = require(process.argv[1])
const input = JSON.parse(readFileSync(0, 'utf8'))

function parse(text) {
  const doc = yaml.parseDocument(text, { uniqueKeys: true })
  if (doc.errors.length || (doc.contents != null && !yaml.isSeq(doc.contents))) {
    throw new Error('Expected a valid Cordis patch sequence')
  }
  return doc
}

function themeRow(doc, id) {
  const rows = doc.contents?.items.filter(row => yaml.isMap(row) && row.get('id') === id) ?? []
  if (rows.length > 1) throw new Error('Ambiguous theme patch rows')
  return rows[0]
}

function preferenceIn(row) {
  const config = row?.get('config', true)
  if (config != null && (!yaml.isMap(config) || config.tag || config.anchor || config.has('<<'))) {
    throw new Error('Unsupported theme config shape')
  }
  const pref = config?.get('preference', true)
  if (pref != null && (!yaml.isScalar(pref) || pref.tag || pref.anchor ||
      !['light', 'dark', 'system'].includes(pref.value))) {
    throw new Error('Unsupported theme preference')
  }
  return { row: row != null, config: config != null, preference: pref?.value ?? null }
}

try {
  const doc = parse(input.profile)
  const home = parse(input.home)
  const row = themeRow(doc, 'ui-theme')
  const homeRow = themeRow(home, 'ui-theme')
  const current = preferenceIn(row)
  const upper = preferenceIn(homeRow)
  const bundleId = 'one-tone-dsh-theme'
  const blocked = [row, homeRow, themeRow(doc, bundleId), themeRow(home, bundleId)]
    .some(candidate => candidate?.has('remove') ||
      (candidate?.has('disabled') && candidate.get('disabled') !== false))
  const complex = [doc, home].some(patch => {
    let relevant = false
    yaml.visit(patch, {
      Map(key, map) {
        if (map === themeRow(patch, 'ui-theme') || map === themeRow(patch, bundleId)) return
        if (['ui-theme', bundleId, 'dsh-any-background'].includes(map.get('id')) ||
            ['ui-theme', bundleId].includes(map.get('remove'))) relevant = true
      },
    })
    return relevant
  })
  const overridden = upper.config && upper.preference !== 'system' && upper.preference !== null
  let text = input.profile
  if (input.action !== 'read' && !blocked && !complex) {
    const desired = input.action === 'apply' ? 'system' : input.original.preference
    if (desired !== current.preference) {
      if (desired !== null) {
        if (row == null) {
          if (doc.contents == null) doc.contents = doc.createNode([])
          doc.add({ id: 'ui-theme', config: { preference: desired } })
        } else {
          row.setIn(['config', 'preference'], desired)
        }
      } else {
        row.deleteIn(['config', 'preference'])
        if (!input.original.config && row.get('config', true).items.length === 0) row.delete('config')
        if (!input.original.row && row.items.length === 1) {
          doc.contents.items.splice(doc.contents.items.indexOf(row), 1)
        }
      }
      text = String(doc)
      if (input.profile.includes('\r\n')) text = text.replace(/\n/g, '\r\n')
    }
  }
  process.stdout.write(JSON.stringify({ current, text, blocked: blocked || complex, overridden }))
} catch (error) {
  process.stderr.write(error.message)
  process.exitCode = 1
}
