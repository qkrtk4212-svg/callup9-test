#!/usr/bin/env node
/** Syntax-check every project JavaScript file that is part of the runtime. */
import { readdirSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { spawnSync } from 'node:child_process';

const root = process.cwd();
const roots = ['src'];
const files = ['api.js'];
function walk(dir){
  for(const name of readdirSync(dir).sort()){
    const full=join(dir,name); const st=statSync(full);
    if(st.isDirectory()) walk(full);
    else if(name.endsWith('.js')) files.push(relative(root,full));
  }
}
for(const dir of roots) walk(join(root,dir));
let failed=0;
for(const file of files){
  const r=spawnSync(process.execPath,['--check',file],{stdio:'inherit'});
  if(r.status!==0) failed++;
}
if(failed){
  console.error(`JavaScript syntax check failed: ${failed}/${files.length}`);
  process.exit(1);
}
console.log(`JavaScript syntax OK: ${files.length} files`);
