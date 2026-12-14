const path=require('node:path');
const fs=require('node:fs');
const mobile=path.resolve(__dirname,'..');
const ts=require('typescript');
if(require('../package.json').main!=='index.ts') throw Error('Unexpected entry');
const resolve=file=>path.join(mobile,file);
const allowed=new Set(['index.ts','EmployeeApp.tsx','src/Connected.tsx','src/Frame.tsx',
 'src/Diagnostics.tsx','src/native.ts','src/session.ts','src/Dashboard.tsx','src/theme.ts',
 'src/connection.ts','src/client.ts']);
// Parse static native application imports, including type-only imports conservatively.
const seen=new Set();
function inspect(file){
 if(seen.has(file))return;
 if(!allowed.has(file))throw Error('Unreviewed employee source '+file);
 seen.add(file);
 const src=ts.createSourceFile(file,fs.readFileSync(resolve(file),'utf8'),ts.ScriptTarget.Latest);
 function visit(node){
   if(ts.isCallExpression(node) && (node.expression.getText(src)==='require'||node.expression.kind===ts.SyntaxKind.ImportKeyword))
     throw Error('Review dynamic import '+file);
   if((ts.isImportDeclaration(node)||ts.isExportDeclaration(node)) && node.moduleSpecifier){
     const name=node.moduleSpecifier.text;
     if(name.startsWith('.')){
       const partial=path.posix.join(path.posix.dirname(file),name);
       const candidate=[partial,partial+'.ts',partial+'.tsx'].find(x=>fs.existsSync(resolve(x)));
       inspect(candidate);
     }
   }
   ts.forEachChild(node,visit);
 }
 visit(src);
}
inspect('index.ts');
if(seen.size!==allowed.size) throw Error('Unexpected source graph');
console.log('PASS employee graph',seen.size);
