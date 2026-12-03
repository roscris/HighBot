// Rebuild using the exact library/font assets already present in the archived console.
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root=path.dirname(fileURLToPath(import.meta.url));
let html=await fs.readFile(path.join(root,'src/imports/index.merged.html'),'utf8');
const roslib=await fs.readFile(path.join(root,'vendor/roslib-1.4.1.min.js'),'utf8');
const fonts=await fs.readFile(path.join(root,'vendor/fonts.css'),'utf8');
const scriptRe=/<script\b[^>]*\bsrc=["']https:\/\/cdn\.jsdelivr\.net\/npm\/roslib@[^"']*["'][^>]*><\/script>/i;
const fontRe=/@import url\((['"])(https:\/\/fonts\.googleapis\.com\/css2[^'"]*)\1\);?/i;
if(!scriptRe.test(html)||!fontRe.test(html)) throw new Error('Expected vendor placeholders not found');
html=html.replace(scriptRe,()=>'<script>'+roslib+'\n</script>').replace(fontRe,()=>fonts);
await fs.mkdir(path.join(root,'dist'),{recursive:true});
await fs.writeFile(path.join(root,'dist/index.html'),html);
await fs.writeFile(path.join(root,'../index.html'),html);
console.log('Built self-contained console from archived vendor assets.');
