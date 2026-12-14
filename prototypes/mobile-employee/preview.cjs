const {buildSync}=require('esbuild');
const result=buildSync({
  stdin:{contents:`
    import {createRoot} from 'react-dom/client';
    import Employee from './Employee';
    createRoot(document.getElementById('app')).render(<Employee origin={window.location.origin}/>);
  `,loader:'tsx',resolveDir:__dirname}, bundle:true,jsx:'automatic',metafile:true,
  define:{'process.env.NODE_ENV':'"production"',__DEV__:'false'},
  alias:{'react-native':'react-native-web'},resolveExtensions:['.web.tsx','.web.ts','.web.js','.tsx','.ts','.js','.json'],
  outfile:'preview-dist/employee.js'
});
for(const path of Object.keys(result.metafile.inputs)) {
  if(!path.startsWith('node_modules/') && !['<stdin>','Employee.tsx','theme.ts','client.ts','../mobile-diagnostic/src/client.ts'].includes(path))
    throw Error('Unexpected employee entry dependency '+path);
}
