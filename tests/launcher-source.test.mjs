import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const read=name=>fs.readFileSync(path.join(root,name),'utf8');
// A mismatch is not a crash: launcher.exe would see every server as "another protocol" and hand
// each launch to PowerShell, silently losing the speed-up. This keeps the three places in step.
test('launcher.rs, bootstrap.mjs and server.mjs agree on the server protocol',()=>{
  const rust=[...read('scripts/launcher.rs').matchAll(/const PROTOCOL: u32 = (\d+);/g)].map(m=>m[1]);
  assert.equal(rust.length,1);
  const bootstrap=[...read('scripts/bootstrap.mjs').matchAll(/protocol\s*[!=]==\s*(\d+)/g)].map(m=>m[1]);
  const server=[...read('scripts/server.mjs').matchAll(/protocol:\s*(\d+)/g)].map(m=>m[1]);
  assert.ok(bootstrap.length>=2&&server.length===1,'protocol checks moved; update this test');
  assert.deepEqual([...new Set([...bootstrap,...server])],rust);
});
