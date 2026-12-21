// SPDX-License-Identifier: GPL-3.0-or-later
// Local, static UI surfaces. The Vulkan presenter reuses a single texture.
const fs=require('node:fs'),path=require('node:path')
const {Resvg}=require('@resvg/resvg-js')
const {PNG}=require('pngjs')
process.chdir(path.join(__dirname,'..'))
const font=require('./font.cjs')
const art=fs.readFileSync('assets/island.svg','utf8')
const island=art.slice(art.indexOf('>')+1,art.lastIndexOf('</svg>'))
const ink='#F4F8FA', mint='#70E6CF', sub='#B0CCDC'
const txt=(x,y,label,size=27,c=ink,weight=600,anchor='start')=>
  `<text x="${x}" y="${y}" font-family="Lato" font-weight="${weight}" font-size="${size}" text-anchor="${anchor}" fill="${c}">${label}</text>`
const box=(x,y,w,h,r,c)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${c}"/>`
const group=(x,y,content)=>`<g transform="translate(${x} ${y})">${content}</g>`
const doc=(w,h,s)=>`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}">${s}</svg>`
const labels=['Weiter','Bildschirmlayout','Bildschirme tauschen','Zwischenbilder','FPS-Anzeige','Vertex-Shader','Zur PS5 zurück']
const values=['Übereinander','Ein Bildschirm','Oben groß','Nebeneinander','Aus','Ein','Nicht verfügbar','Nochmals drücken','Unten groß','CPU','GPU','CPU ab Neustart','GPU ab Neustart']
const logo=`<defs><clipPath id="hole"><circle cx="727" cy="99" r="63"/></clipPath>
<linearGradient id="ocean" x2="0.35" y2="1"><stop stop-color="#10394C"/><stop offset="1" stop-color="#06172A"/></linearGradient></defs>
<g clip-path="url(#hole)"><g transform="translate(648 20) scale(0.309)">${island}</g></g>`
const base=box(0,0,840,818,34,'url(#ocean)')+logo+
  txt(55,69,'Z A K U R O    /    P A U S E',20,mint,700)+txt(52,137,'Ultrasonne',57,ink,700)+
  box(54,184,732,2,1,'#306073')+
  labels.map((t,i)=>txt(64,241+i*69,t,29,i===6?'#FFBF99':ink,600)).join('')+
  box(54,713,732,2,1,'#306073')+
  `<g stroke="${mint}" stroke-width="3.5" stroke-linecap="round" fill="none">
  <path d="M58 757l17 17m0 -17l-17 17"/><circle cx="272" cy="765" r="11"/>
  <path d="M485 765h30m-21 -8l-9 8 9 8m12 0l9 -8 -9 -8"/></g>`+
  txt(98,773,'Auswählen',23,sub)+txt(300,773,'Zurück',23,sub)+txt(538,773,'Ändern',23,sub)
const value=i=>txt(304,35,values[i],25,i===7?'#FFBF99':mint,600,'end')
const highlight=box(0,0,760,60,15,'#77E6D1')+box(4,13,5,34,2,'#FFFFFF')
const dash=box(0,0,760,68,16,'#07182C')+txt(19,43,'Spiel',23,sub)+txt(211,43,'Zwischen',23,sub)+txt(454,43,'Code nativ',23,sub)+txt(723,43,'%',24,ink)
const digits=Array.from('0123456789–').map((c,i)=>txt(i*32+16,31,c,31,mint,700,'middle')).join('')
const dot=`<circle cx="28" cy="28" r="13" fill="none" stroke="#041729" stroke-width="7"/><path d="M28 5v46M5 28h46" stroke="#041729" stroke-width="7"/><circle cx="28" cy="28" r="13" fill="none" stroke="#fff" stroke-width="3"/><path d="M28 6v44M6 28h44" stroke="#fff" stroke-width="3"/><circle cx="28" cy="28" r="4" fill="#6DF6D3"/>`
const sprites=group(2,2,base)+group(2,830,highlight)+group(2,904,dash)+group(2,982,digits)+group(380,976,dot)+
  values.map((_,i)=>group(2+324*(i%3),1040+58*Math.floor(i/3),value(i))).join('')+
  box(994,3,14,14,0,'#fff')
const atlas=new Resvg(doc(1024,1336,sprites),{font}).render()
const rgba=Buffer.from(atlas.pixels)
if(rgba.length!==1024*1336*4)throw Error('wrong shape')
// resvg pixels are premultiplied. Keep this explicit for future renderer versions.
let straight=false
for(let i=0;i<rgba.length;i+=4) if (Math.max(rgba[i],rgba[i+1],rgba[i+2])>rgba[i+3]) {straight=true;break}
if(straight) for(let i=0;i<rgba.length;i+=4)for(let k=0;k<3;k++)rgba[i+k]=Math.round(rgba[i+k]*rgba[i+3]/255)
// Store the exact premultiplied bytes consumed by the GPU.
fs.writeFileSync('assets/menu.png', PNG.sync.write({width:1024,height:1336,data:rgba}))
const example=base+`<g opacity=".2">${group(40,201+3*69,highlight)}</g>`+
  [2,4,4,4,9].map((i,n)=>group(472,206+(n+1)*69,value(i))).join('')
const sample=new Resvg(doc(900,878,box(0,0,900,878,0,'#1D475D')+group(30,30,example)),{font}).render()
fs.writeFileSync('docs/pause.png', PNG.sync.write({width:900,height:878,data:Buffer.from(sample.pixels)},{colorType:2,inputColorType:6}))
