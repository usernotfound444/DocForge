import {cpSync} from 'node:fs'
cpSync('node_modules/pdfjs-dist/cmaps','dist/cmaps',{recursive:true})
