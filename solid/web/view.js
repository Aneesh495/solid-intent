const byId = (id) => document.getElementById(id)
const canvas = byId('mesh')
const sketch = byId('sketch')
const gl = canvas.getContext('webgl', { antialias: true, alpha: true })
let model,
  center,
  view = 'solid',
  azimuth,
  elevation,
  zoom,
  renderer

function shader(type, source) {
  const id = gl.createShader(type)
  gl.shaderSource(id, source)
  gl.compileShader(id)
  if (!gl.getShaderParameter(id, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(id))
  return id
}

function initialize() {
  if (!gl) return null
  const program = gl.createProgram()
  gl.attachShader(
    program,
    shader(
      gl.VERTEX_SHADER,
      `
    attribute vec3 position;
    attribute vec3 normal;
    uniform mat3 frame;
    uniform vec3 scale;
    uniform vec3 center;
    varying float illumination;
    void main() {
      gl_Position = vec4((frame * (position-center))*scale,1.);
      illumination = .38 + .55*max(0.,dot(normal,normalize(vec3(-.4,-.7,1.))));
    }`,
    ),
  )
  gl.attachShader(
    program,
    shader(
      gl.FRAGMENT_SHADER,
      `
    precision mediump float;
    varying float illumination;
    void main() {
      gl_FragColor=vec4(vec3(.14,.73,.65)*illumination+vec3(.04,.09,.1),1.);
    }`,
    ),
  )
  gl.linkProgram(program)
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program))
  gl.useProgram(program)
  gl.enable(gl.CULL_FACE)
  gl.enable(gl.DEPTH_TEST)
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
  for (const [name, offset] of [
    ['position', 0],
    ['normal', 12],
  ]) {
    const index = gl.getAttribLocation(program, name)
    gl.enableVertexAttribArray(index)
    gl.vertexAttribPointer(index, 3, gl.FLOAT, false, 24, offset)
  }
  return (name) => gl.getUniformLocation(program, name)
}

function upload(parts) {
  const values = []
  for (const { points, faces } of parts) {
    for (const face of faces) {
      const [a, b, c] = face.map((i) => points[i])
      const [x, y, z] = b.map((v, i) => v - a[i])
      const [u, v, w] = c.map((v, i) => v - a[i])
      const normal = [y * w - z * v, z * u - x * w, x * v - y * u]
      const length = Math.hypot(...normal)
      for (const point of [a, b, c]) values.push(...point, ...normal.map((n) => n / length))
    }
  }
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(values), gl.STATIC_DRAW)
  return values.length / 6
}

function fit(canvas) {
  const ratio = Math.min(devicePixelRatio, 2)
  canvas.width = canvas.clientWidth * ratio
  canvas.height = canvas.clientHeight * ratio
  return ratio
}

function solid() {
  fit(canvas)
  const { width, height } = canvas
  const [x, y, z] = model.report.size_um
  const radius = Math.hypot(x, y, z) / 2
  const factor = (0.88 * zoom * Math.min(width, height)) / radius
  const a = Math.cos(azimuth),
    b = Math.sin(azimuth)
  const c = Math.cos(elevation),
    d = Math.sin(elevation)
  gl.viewport(0, 0, width, height)
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT)
  gl.uniformMatrix3fv(renderer('frame'), false, [a, -b * d, -b * c, b, a * d, a * c, 0, c, -d])
  gl.uniform3f(renderer('scale'), factor / width, factor / height, 1 / radius)
  gl.uniform3f(renderer('center'), ...(center || [x / 2, y / 2, z / 2]))
  gl.drawArrays(gl.TRIANGLES, 0, model.count)
}

function section() {
  const ratio = fit(sketch)
  const ctx = sketch.getContext('2d')
  const axis = { front: 1, top: 2, side: 0 }[view]
  const size = model.report.size_um
  const station = (size[axis] * Number(byId('cut').value)) / 1000
  byId('plane').textContent = 'XYZ'[axis] + ' = ' + (station / 1000).toFixed(2) + ' mm'
  const axes = [0, 1, 2].filter((n) => n !== axis)
  const [w, h] = axes.map((i) => size[i])
  const scale = Math.min((sketch.width - 70 * ratio) / w, (sketch.height - 90 * ratio) / h)
  const left = (sketch.width - w * scale) / 2,
    bottom = (sketch.height + h * scale) / 2
  const project = (point) => [left + point[axes[0]] * scale, bottom - point[axes[1]] * scale]
  const planes = model.report.parts.flatMap((p) => p.planes_um[axis])
  const cut = Math.min(size[axis] - 0.25, station + (planes.includes(station) ? 0.25 : 0))
  ctx.strokeStyle = '#164b49'
  ctx.lineWidth = 2 * ratio
  ctx.beginPath()
  for (const { points, faces } of model.mesh) {
    for (const face of faces) {
      const hits = []
      for (let i = 0; i < 3; i++) {
        const a = points[face[i]],
          b = points[face[(i + 1) % 3]]
        if (a[axis] < cut === b[axis] < cut) continue
        const t = (cut - a[axis]) / (b[axis] - a[axis])
        hits.push(project(a.map((n, j) => n + (b[j] - n) * t)))
      }
      if (hits.length === 2) {
        ctx.moveTo(...hits[0])
        ctx.lineTo(...hits[1])
      }
    }
  }
  ctx.stroke()
  ctx.fillStyle = '#335b56'
  ctx.font = 13 * ratio + 'px system-ui'
  ctx.textAlign = 'center'
  ctx.fillText(w / 1000 + ' mm', sketch.width / 2, bottom + 26 * ratio)
  ctx.translate(left - 18 * ratio, sketch.height / 2)
  ctx.rotate(-Math.PI / 2)
  ctx.fillText(h / 1000 + ' mm', 0, 0)
}

function support() {
  const ratio = fit(sketch)
  const ctx = sketch.getContext('2d')
  const [w, d] = model.report.size_um
  const scale = Math.min((sketch.width - 60 * ratio) / w, (sketch.height - 100 * ratio) / d)
  const left = (sketch.width - w * scale) / 2
  const bottom = (sketch.height + d * scale) / 2
  ctx.fillStyle = '#afc9c4'
  for (const part of model.report.parts) {
    const [[x0, y0], [x1, y1]] = part.bounds_um
    ctx.fillRect(left + x0 * scale, bottom - y1 * scale, (x1 - x0) * scale, (y1 - y0) * scale)
    for (const region of part.orientations.Z.regions) {
      const [a, b, c, d] = region.rect_um
      ctx.fillStyle = region.blocked_from_bed ? '#b84323' : '#e7a140'
      ctx.fillRect(left + a * scale, bottom - d * scale, (c - a) * scale, (d - b) * scale)
    }
  }
  ctx.font = 13 * ratio + 'px system-ui'
  ctx.fillStyle = '#304c49'
  ctx.textAlign = 'center'
  ctx.fillText(
    'Top view · Unsupported undersides',
    sketch.width / 2,
    bottom - d * scale - 20 * ratio,
  )
  ctx.fillText(
    'Amber · open to bed     Red · blocked from bed',
    sketch.width / 2,
    bottom + 26 * ratio,
  )
}

function draw() {
  if (!model) return
  if (view === 'solid') solid()
  else if (view === 'support') support()
  else section()
}

function select(name) {
  view = name
  canvas.hidden = view !== 'solid'
  sketch.hidden = view === 'solid'
  document.querySelector('.station').hidden = view === 'solid' || view === 'support'
  for (const button of byId('views').children)
    button.classList.toggle('selected', button.dataset.view === view)
  draw()
}

export function show(result) {
  model = result?.mesh ? result : null
  center = null
  byId('empty').hidden = Boolean(model)
  byId('views').querySelector('[data-view=solid]').disabled = !gl
  if (!model) {
    if (gl) gl.clear(gl.COLOR_BUFFER_BIT)
    sketch.getContext('2d').clearRect(0, 0, sketch.width, sketch.height)
    return
  }
  if (gl) {
    renderer ??= initialize()
    model.count = upload(model.mesh)
  } else if (view === 'solid') select('front')
  draw()
}

export function focus(frame) {
  center = frame.center2_um.map((n) => n / 2)
  zoom = 1.45
  if (gl) select('solid')
  else {
    byId('cut').value = Math.round((1000 * center[1]) / model.report.size_um[1])
    select('front')
  }
}

function reset() {
  center = null
  azimuth = 0.58
  elevation = 0.46
  zoom = 1
  byId('cut').value = 500
  draw()
}
reset()
byId('reset').onclick = reset
byId('cut').oninput = draw
byId('views').onclick = (e) => {
  if (e.target.dataset.view) select(e.target.dataset.view)
}
canvas.onpointerdown = (e) => canvas.setPointerCapture(e.pointerId)
canvas.onpointermove = (e) => {
  if (!canvas.hasPointerCapture(e.pointerId)) return
  azimuth += e.movementX * 0.009
  elevation = Math.max(-1.55, Math.min(1.55, elevation + e.movementY * 0.009))
  draw()
}
canvas.onwheel = (e) => {
  e.preventDefault()
  zoom = Math.max(0.4, Math.min(4, zoom * Math.exp(-e.deltaY * 0.001)))
  draw()
}
new ResizeObserver(draw).observe(canvas.parentElement)
