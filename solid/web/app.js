import { show, focus } from './view.js'
import './measure.js'

const el = (id) => document.getElementById(id)
const node = (tag, text = '', cls = '') => {
  const item = document.createElement(tag)
  item.textContent = text
  item.className = cls
  return item
}
const button = (text, action) => {
  const item = node('button', text)
  item.onclick = action
  return item
}
const mm = (value) => value / 1000
const templates = await fetch('/templates').then((r) => r.json())
let history = [],
  cursor = -1,
  current,
  sequence = 0
const controls = el('slots')
const prompt = el('text')
const profile = el('profile')
const choice = el('template')
const status = el('status')
const save = el('save')
const error = el('error')
const target = el('target')
const storage = 'solid-intent-v1'

function displayReport(result) {
  const { report, program } = result
  for (const id of [
    'profileInfo',
    'fit',
    'warnings',
    'orientation',
    'features',
    'alternatives',
    'checks',
    'size',
  ])
    el(id).replaceChildren()
  if (!report) return
  const { fit, parts } = report
  const machine = report.profile
  el('size').textContent = report.size_um.map(mm).join(' × ') + ' mm'
  el('profileInfo').append(
    node('p', machine.material + ' · ' + mm(machine.layer) + ' mm layers'),
    node('p', 'Bed ' + machine.bed.map(mm).join(' × ') + ' mm'),
    node('p', 'Minimum wall ' + mm(report.min_wall_um) + ' mm'),
    node(
      'p',
      parts.length +
        (parts.length === 1 ? ' shell · ' : ' shells · ') +
        parts.reduce((n, p) => n + p.triangles, 0) +
        ' triangles',
    ),
  )
  if (fit) {
    const [lo, hi] = fit.interval_um
    const label = [...new Set(fit.mating_surfaces?.map((s) => mm(s.opening_um)))].join(' / ')
    const gauge = node('div', '', 'gauge')
    const range = node('span', '', lo <= 0 ? 'risk' : '')
    const marker = node('i')
    const extent = Math.max(hi, Math.abs(lo)) * 1.1
    range.style.left = 50 + (lo / extent) * 50 + '%'
    range.style.width = ((hi - lo) / extent) * 50 + '%'
    marker.style.left = '50%'
    gauge.append(range, marker)
    if (fit.channels)
      el('fit').append(node('p', fit.channels + ' channels · ' + mm(fit.pitch_um) + ' mm pitch'))
    el('fit').append(
      node('h2', label ? 'Opening' : 'Lid clearance'),
      node('strong', (label || mm(fit.per_side_um)) + ' mm'),
      node('p', 'Per side ' + mm(fit.per_side_um) + ' mm'),
      gauge,
      node('small', 'Estimated ' + mm(lo) + ' to ' + mm(hi) + ' mm · ' + fit.assumes),
    )
    if (fit.snap_required)
      el('fit').append(node('p', 'Snap required at ' + mm(fit.mouth_um) + ' mm mouth'))
  }
  for (const message of report.warnings) el('warnings').append(node('p', message))
  el('orientation').append(node('h2', 'Unsupported area'), node('small', 'Build direction +Z'))
  for (const direction of ['Z', 'Y', 'X']) {
    const options = parts.map((p) => p.orientations[direction])
    const label = options.some((o) => o.status)
      ? 'Unassessed'
      : options.reduce((s, o) => s + o.unsupported_um2, 0) / 1e6 + ' mm²'
    el('orientation').append(node('div', '+' + direction + ' · ' + label, 'item'))
  }
  for (const feature of report.features) {
    const frame = report.focus_frames.find((f) => f.feature === feature.id)
    const label = feature.id + ' · ' + feature.operation
    if (!frame) {
      el('features').append(node('div', label, 'item'))
      continue
    }
    const action = button(label, () => focus(frame))
    action.title = 'Center ' + frame.center2_um.map((v) => v / 2000).join(' × ') + ' mm'
    action.className = 'feature'
    el('features').append(action)
  }
  for (const [name, option] of Object.entries(report.substitutions)) {
    const note = option.status === 'accepted' ? option.warnings.join(' ') || 'Fits' : option.message
    el('alternatives').append(node('p', name + ' · ' + note))
  }
  for (const [name, hash] of Object.entries(result.sha256))
    el('checks').append(node('p', name + ' ' + hash))
}

function change(name, value, locked) {
  const program = structuredClone(current.program)
  if (locked !== undefined) {
    program.locked = program.locked.filter((k) => k !== name)
    if (locked) program.locked.push(name)
    program.locked.sort()
    return submit('', program, 'Lock ' + name)
  }
  if (value === '') return
  return submit('set ' + name + ' to ' + value + 'mm', program, name + ' ' + value + ' mm')
}

function parameters(result) {
  const { program, slots } = result
  controls.replaceChildren()
  target.replaceChildren()
  for (const slot of slots) {
    const name = slot.name
    const value = program.values_um[name]
    const locked = program.locked.includes(name)
    const row = node('div', '', 'slot')
    const top = node('div', '', 'row')
    const title = node('label', name)
    title.htmlFor = 'field-' + name
    const field = node('input')
    field.id = title.htmlFor
    field.type = 'number'
    field.min = mm(slot.range_um[0])
    field.max = mm(slot.range_um[1])
    field.step = 0.001
    field.value = value == null ? '' : mm(value)
    field.disabled = locked
    field.oninput = () => {
      save.disabled = true
    }
    field.onchange = () => change(name, field.value)
    const toggle = node('input')
    toggle.type = 'checkbox'
    toggle.checked = locked
    toggle.disabled = value == null
    toggle.onchange = () => change(name, null, toggle.checked)
    const lock = node('label', 'Lock', 'lock')
    lock.prepend(toggle)
    top.append(title, lock, field)
    row.append(top)
    if (value == null || slot.measured) row.append(node('small', slot.question))
    if (value != null) {
      const slider = node('input')
      slider.type = 'range'
      slider.setAttribute('aria-label', name + ' slider')
      const [low, high] = result.report?.intervals_um[name] || slot.range_um
      slider.min = mm(low)
      slider.max = Math.min(mm(high), Math.max(1, mm(value) * 2))
      slider.step = 0.001
      slider.value = field.value
      slider.disabled = locked
      slider.oninput = () => {
        field.value = slider.value
        save.disabled = true
      }
      slider.onchange = () => change(name, slider.value)
      row.append(slider)
    }
    row.dataset.name = name
    row.classList.toggle('bad', result.fields?.includes(name) ?? false)
    controls.append(row)
    if (!locked) target.add(new Option(name, name))
  }
}

function display(result) {
  current = result
  error.textContent = result.message || ''
  el('repairs').replaceChildren()
  for (const repair of result.repairs || []) {
    const value = repair.field === 'profile' ? repair.value : mm(repair.value) + ' mm'
    el('repairs').append(
      button('Try ' + repair.field + ' ' + value, () =>
        submit('', repair.program, 'Repair ' + repair.field),
      ),
    )
  }
  choice.value = result.program.family
  profile.value = result.program.profile
  parameters(result)
  displayReport(result)
  show(result)
  save.disabled = result.status !== 'verified'
  status.textContent = save.disabled ? 'Needs input' : 'Mesh verified'
}

function timeline() {
  el('undo').disabled = cursor < 1
  el('redo').disabled = cursor >= history.length - 1
  el('history').replaceChildren()
  history.forEach((item, index) => {
    const entry = button(item.label, () => restore(index))
    entry.disabled = index === cursor
    el('history').prepend(entry)
  })
  try {
    localStorage.setItem(storage, JSON.stringify({ history, cursor }))
  } catch {
    error.textContent = 'Browser storage unavailable. Export to keep the design.'
  }
}

async function submit(text, program, label, position = null) {
  const id = ++sequence
  status.textContent = 'Checking…'
  save.disabled = true
  controls.inert = true
  profile.disabled = true
  try {
    const data = { text, profile: program?.profile || profile.value, program }
    const response = await fetch('/compile', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    })
    const result = await response.json()
    if (id !== sequence) return
    if (!response.ok) {
      error.textContent = result.message || 'Request rejected.'
      status.textContent = 'Rejected'
      if (current) {
        parameters(current)
        for (const name of result.fields || [])
          controls.querySelector('[data-name="' + name + '"]')?.classList.add('bad')
        save.disabled = current.status !== 'verified'
      }
      return
    }
    if (position === null) {
      history = history.slice(0, cursor + 1)
      history.push({ label, program: result.program })
      history = history.slice(-30)
      cursor = history.length - 1
    } else cursor = position
    display(result)
    timeline()
    prompt.value = ''
  } catch {
    if (id === sequence) {
      error.textContent = 'Editor unavailable. Restart solid serve and retry.'
      status.textContent = 'Disconnected'
    }
  } finally {
    if (id === sequence) {
      controls.inert = false
      profile.disabled = false
    }
  }
}

function restore(index) {
  const item = history[index]
  return submit('', item.program, item.label, index)
}

for (const name of Object.keys(templates)) choice.add(new Option(name, name))
choice.onchange = () => {
  prompt.value = templates[choice.value]
  prompt.focus()
}
el('prompt').onsubmit = (e) => {
  e.preventDefault()
  const text = prompt.value.trim()
  if (!text) return
  const revision = /^(change|set|update|measure|revise)\b/i.test(text)
  submit(text, revision ? current?.program : null, text.slice(0, 48))
}
el('new').onclick = () => {
  prompt.value = ''
  prompt.placeholder = 'Describe a part, for example a cable clip'
  prompt.focus()
}
el('undo').onclick = () => restore(cursor - 1)
el('redo').onclick = () => restore(cursor + 1)
profile.onchange = () => {
  if (current)
    submit('', { ...current.program, profile: profile.value }, 'Profile ' + profile.value)
}
target.addEventListener('measure', (e) => change(target.value, e.detail))
el('open').onchange = async (e) => {
  const file = e.target.files[0]
  if (!file) return
  try {
    if (file.size > 16384) throw Error()
    const program = JSON.parse(await file.text())
    submit('', program, 'Opened ' + file.name)
  } catch {
    error.textContent = 'Select a parameter JSON file.'
  }
  e.target.value = ''
}
save.onclick = () => {
  const name = el('format').value
  const bytes = Uint8Array.from(atob(current.files[name]), (c) => c.charCodeAt(0))
  const url = URL.createObjectURL(new Blob([bytes]))
  const link = node('a')
  link.download = current.program.family + '-' + name
  link.href = url
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

try {
  const saved = JSON.parse(localStorage.getItem(storage))
  if (saved?.history?.length <= 30 && saved.history[saved.cursor]?.program) {
    history = saved.history
    cursor = saved.cursor
    await restore(cursor)
  }
} catch {
  history = []
  cursor = -1
}
if (!current) await submit(templates.clip, null, 'Cable clip')
