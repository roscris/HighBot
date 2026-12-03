import { readFileSync, writeFileSync } from 'node:fs';
import { transformSync } from 'esbuild';
const consoleHtml = readFileSync(new URL('src/imports/index.html', import.meta.url),'utf8');
let src = readFileSync(new URL('src/app/App.tsx', import.meta.url),'utf8');
src = src
  .replace(/^import React from 'react';\s*/m,'')
  .replace(/^import consoleHtml from '\.\.\/imports\/index\.html\?raw';\s*/m,'');
const cut = src.indexOf('export default function App()');
if(cut===-1) throw new Error('App component not found');
src = src.slice(0,cut);
const js = transformSync(src,{loader:'ts',format:'cjs'}).code;
const run = new Function('consoleHtml','module','exports', js+'\n;return finalHtml;');
const finalHtml = run(consoleHtml,{exports:{}},{});
writeFileSync(new URL('src/imports/index.merged.html', import.meta.url), finalHtml,'utf8');
console.log('OK bytes:', finalHtml.length);
