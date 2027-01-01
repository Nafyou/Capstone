import {stripTypeScriptTypes} from 'node:module'
import {readFileSync,writeFileSync} from 'node:fs'
writeFileSync('dist/app.js',stripTypeScriptTypes(readFileSync('app.ts','utf8')))
writeFileSync("dist/challenge.js",stripTypeScriptTypes(readFileSync("challenge.ts","utf8")))
