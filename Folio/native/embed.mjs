import {readFileSync,writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const bytes = readFileSync(process.argv[2]);
assert.deepEqual(WebAssembly.Module.imports(new WebAssembly.Module(bytes)), []);
const output = new URL('../dist/check.js',import.meta.url);
const js = readFileSync(new URL('check.template.js',import.meta.url),'utf8')
  .replace('__BLOOD_MODULE__',bytes.toString('base64'));
if (process.argv[3] === '--write') writeFileSync(output, js);
else assert.ok(js === readFileSync(output,'utf8'), 'Embedded Blood module differs. Check compiler version or rebuild via sh verify.sh --write.');
