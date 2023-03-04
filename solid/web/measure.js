const el = (id) => document.getElementById(id)
const canvas = el('image')
const ctx = canvas.getContext('2d')
let marks = [],
  image
let generation = 0

function paint() {
  ctx.drawImage(image, 0, 0, canvas.width, canvas.height)
  ctx.lineWidth = 2
  ctx.strokeStyle = '#ed6521'
  ctx.fillStyle = '#ed6521'
  marks.forEach(([x, y], i) => {
    ctx.beginPath()
    ctx.arc(x, y, 4, 0, Math.PI * 2)
    ctx.fill()
    if (i % 2) {
      ctx.beginPath()
      ctx.moveTo(...marks[i - 1])
      ctx.lineTo(x, y)
      ctx.stroke()
    }
  })
}

function distance(i) {
  return Math.hypot(...marks[i].map((x, j) => x - marks[i + 1][j]))
}

function update() {
  el('use').disabled = true
  el('instruction').textContent =
    marks.length < 2 ? 'Mark the two ends of a known length.' : 'Mark the length to measure.'
  if (marks.length === 4 && distance(0) > 0 && distance(2) > 0 && Number(el('scale').value) > 0) {
    const length = (Number(el('scale').value) * distance(2)) / distance(0)
    el('instruction').textContent = 'Estimated ' + length.toFixed(3) + ' mm. Click again to reset.'
    el('use').disabled = false
    el('use').onclick = () =>
      el('target').dispatchEvent(new CustomEvent('measure', { detail: length.toFixed(3) }))
  }
}

el('photo').onchange = async (e) => {
  const file = e.target.files[0]
  if (!file) return
  const id = ++generation
  image?.close()
  image = null
  marks = []
  canvas.hidden = true
  el('use').disabled = true
  try {
    if (file.size > 5_000_000 || !['image/png', 'image/jpeg'].includes(file.type)) throw Error()
    const bitmap = await createImageBitmap(file)
    if (generation !== id || bitmap.width * bitmap.height > 12_000_000) {
      bitmap.close()
      if (generation !== id) return
      throw Error()
    }
    image = bitmap
    const scale = Math.min(1, 900 / Math.max(image.width, image.height))
    canvas.width = image.width * scale
    canvas.height = image.height * scale
    canvas.hidden = false
    paint()
    update()
  } catch {
    if (id !== generation) return
    el('instruction').textContent = 'Choose a PNG or JPEG under 5 MB and 12 megapixels.'
  }
}
canvas.onclick = (e) => {
  if (marks.length === 4) marks = []
  marks.push([
    (e.offsetX * canvas.width) / canvas.clientWidth,
    (e.offsetY * canvas.height) / canvas.clientHeight,
  ])
  paint()
  update()
}
el('scale').oninput = update
