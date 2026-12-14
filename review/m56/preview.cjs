// Use only M5.5's isolated web tools. Keep the M4 native dependency graph intact.
const path=require('node:path');
const fs=require('node:fs');
const mobile=path.resolve(__dirname,'../../prototypes/mobile-diagnostic');
const tools=path.resolve(mobile,'../mobile-employee/node_modules');
const {buildSync}=require(path.join(tools,'esbuild'));
const ts=require(path.join(mobile,'node_modules/typescript'));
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
console.log('Native employee source graph',Array.from(seen).sort());
for(const development of [true,false]){
 const result=buildSync({
   absWorkingDir:mobile,stdin:{resolveDir:mobile,loader:'tsx',contents:`
    import {createRoot} from 'react-dom/client';
    import {Dashboard} from './src/Dashboard';
    import {Session} from './src/session';
    ${development ? "import {Mobile} from './src/Mobile'; import {createSimulator} from './src/management';" :
      "import {Connected} from './src/Connected';"}
    const fake={
      async scan(found){found({id:'preview',name:'PD-Lab preview',rssi:-48})},
      stopScan(){},async connect(){},disconnect(){},value:'READY',
      async read(){return this.value},async write(op){this.value=op==='HELLO'?'WORLD':'PONG'}
    };
    const diagnostics=<Dashboard session={new Session(fake)}/>;
    createRoot(document.getElementById('app')).render(${development ?
      '<Mobile management={createSimulator()} diagnostics={diagnostics}/>' :
      '<Connected origin={location.origin} diagnostics={diagnostics}/>'});
   `},bundle:true,metafile:true,jsx:'automatic',write:false,
   define:{'process.env.NODE_ENV':'"production"',__DEV__:'false'},
   alias:{react:path.join(tools,'react'),'react-dom':path.join(tools,'react-dom'),
    'react-native':path.join(tools,'react-native-web'),
    'react-native-svg':path.join(__dirname,'vectors.js'),
    'react-native-safe-area-context':path.join(__dirname,'safe.js')},
   resolveExtensions:['.web.tsx','.web.ts','.web.js','.tsx','.ts','.js','.json']
 });
 const text=result.outputFiles[0].text;
 if(text.includes('Simulation Lab')!==development)throw Error('Wrong entry');
 if(!development){
   if(/EnrollmentPanel|createSimulator|\/api\/v1\/admin/.test(text))throw Error('Lab controls present');
   fs.mkdirSync(resolve('preview-dist'),{recursive:true});
   fs.writeFileSync(resolve('preview-dist/employee.js'),text);
 }
}
console.log('PASS independent development and employee web graphs');
