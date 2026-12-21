// SPDX-License-Identifier: GPL-3.0-or-later
// Debian's fonts-lato package, or set LATO_DIR to the corresponding TTF directory.
const path = require('node:path')
const fs = require('node:fs')
const dir = process.env.LATO_DIR || '/usr/share/fonts/truetype/lato'
const fontFiles = ['Regular', 'Medium', 'Semibold', 'Bold'].map(weight => {
  const name = path.join(dir, 'Lato-' + weight + '.ttf')
  fs.accessSync(name, fs.constants.R_OK)
  return name
})
module.exports = {loadSystemFonts: false, fontFiles, defaultFontFamily: 'Lato'}
