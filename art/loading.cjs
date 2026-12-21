// SPDX-License-Identifier: GPL-3.0-or-later
// Run with the dependencies pinned in art/package-lock.json.
const { Resvg } = require('@resvg/resvg-js')
const { PNG } = require('pngjs')
const fs = require('node:fs')
const path = require('node:path')
process.chdir(path.join(__dirname, '..'))
const art = fs.readFileSync('assets/island.svg', 'utf8')
const template = fs.readFileSync('art/testbild.svg', 'utf8')
const svg = template.slice(0, template.indexOf(' <text x="90" y="316"'))
  .replace('FUNKTIONSTEST', 'ULTRASONNE')
  .replace('<!-- ART -->', art.slice(art.indexOf('>') + 1, art.lastIndexOf('</svg>'))) +
  `<text x="90" y="320" font-size="35" font-weight="600">Spiel wird geladen …</text>
  <text x="90" y="374" font-size="26" fill="#C5D8E4">Bitte warte einen Moment.</text>
  <rect x="90" y="512" width="1100" height="8" rx="4" fill="#244B61"/>
  <g font-size="21" font-weight="600" fill="#B5CDDD">
    <text x="90" y="568">Bildausgabe</text><text x="440" y="568">Spieldaten</text>
    <text x="801" y="568">Start</text>
  </g>
  <path d="M90 607H1190" stroke="#315164" stroke-width="2"/>
  <text x="90" y="657" font-size="23" font-weight="600" fill="#C6DBE6">Mit dem Touchpad erreichst du den unteren Bildschirm.</text>
  <text x="1190" y="657" text-anchor="end" font-size="21" font-weight="700" fill="#78D7CE" letter-spacing="2">PS5  0.4</text>
  </g></svg>`
const font = require('./font.cjs')
const image = new Resvg(svg, {font}).render()
const rgba = Buffer.from(image.pixels)
if (image.width !== 1280 || image.height !== 720) throw Error('loading screen size mismatch')
for (let i=3;i<rgba.length;i+=4) if (rgba[i] !== 255) throw Error('non-opaque pixel')
fs.writeFileSync('assets/loading.png', PNG.sync.write({width:image.width,height:image.height,data:rgba},{colorType:2,inputColorType:6}))
const intro = svg.slice(0, svg.indexOf('<text x="90" y="320"')) +
  `<text x="90" y="320" font-size="35" font-weight="600">Ultrasonne erkannt</text>
  <text x="90" y="374" font-size="26" fill="#C5D8E4">Du kannst jetzt das Spiel starten.</text>
  <rect x="90" y="480" width="528" height="90" rx="20" fill="#72E4D4"/>
  <path d="M132 514l22 22m0 -22l-22 22" fill="none" stroke="#092139" stroke-width="5" stroke-linecap="round"/>
  <text x="182" y="535" font-size="30" fill="#092139" font-weight="700">Spiel starten</text>
  <rect x="662" y="480" width="528" height="90" rx="20" fill="#13374C" stroke="#396779" stroke-width="2"/>
  <circle cx="716" cy="525" r="14" fill="none" stroke="#F4F7F9" stroke-width="4"/>
  <text x="756" y="535" font-size="30" font-weight="600">Zurück zur PS5</text>
  <path d="M90 607H1190" stroke="#315164" stroke-width="3"/>
  <text x="90" y="657" font-size="23" font-weight="600" fill="#C6DBE6">Ohne Eingabe schließt sich die App nach einer Minute.</text>
  <text x="1190" y="657" text-anchor="end" font-size="21" font-weight="700" fill="#78D7CE" letter-spacing="2">PS5  0.4</text>
  </g></svg>`
const ready = new Resvg(intro, {font}).render()
const prompt = Buffer.from(ready.pixels)
if (ready.width !== 1280 || ready.height !== 720) throw Error('intro size mismatch')
// Store only the changed rows. The remaining artwork is shared.
const rows = new Set()
for (let i=0;i<prompt.length;i++) if (prompt[i] !== rgba[i]) rows.add(Math.floor(i/5120))
if ([...rows].some(y => y<280 || y>=680)) throw Error('cropped artwork')

fs.writeFileSync('assets/start.png', PNG.sync.write({width:ready.width,height:ready.height,data:prompt},{colorType:2,inputColorType:6}))
