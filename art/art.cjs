// SPDX-License-Identifier: GPL-3.0-or-later
// Optional rebuild of the original island icon and diagnostic screen.
// Run with npm run render from the art directory.
const {Resvg} = require('@resvg/resvg-js')
const {PNG} = require('pngjs')
const fs = require('fs'), path = require('path')
process.chdir(path.join(__dirname, '..'))
const art = fs.readFileSync('assets/island.svg','utf8')
const opts = {font: require('./font.cjs')}
function draw(input, output) {
  const img = new Resvg(input,opts).render()
  const data = Buffer.from(img.pixels)
  for(let i=3;i<data.length;i+=4) if (data[i] !== 255) throw Error('non-opaque pixel')
  fs.writeFileSync(output,PNG.sync.write({width:img.width,height:img.height,data},{colorType:2,inputColorType:6}))
  return data
}
fs.mkdirSync('assets',{recursive:true})
draw(art,'assets/icon.png')
const tags = [['R1','Schulter'],['L2','Trigger'],['R3','Stick-Klick'],['×','Testton']]
const rows = tags.map(([k,label],i)=>{
  const x = 90+i*280
  return '<g transform="translate('+x+' 486)"><rect width="260" height="88" rx="18" fill="#13374C" stroke="#29556B" stroke-width="2"/>'+
    '<rect x="14" y="20" width="52" height="48" rx="13" fill="#254F65"/>'+
    '<text x="40" y="'+(i===3?55:52)+'" text-anchor="middle" font-size="'+(i===3?36:24)+'" font-weight="700">'+k+'</text>'+
    '<text x="80" y="52" font-size="22" font-weight="600">'+label+'</text>'+
    '<circle cx="237" cy="44" r="8" fill="#637D8C"/></g>'
}).join('\n')
const screen = fs.readFileSync('art/testbild.svg','utf8')
  .replace('<!-- ART -->',art.slice(art.indexOf('>')+1, art.lastIndexOf('</svg>')))
  .replace('<!-- BUTTONS -->',rows)
const pixels = draw(screen,'assets/test.png')
if(pixels.length!==1280*720*4) throw Error('unexpected dimensions')
