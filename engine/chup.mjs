// Chụp mỗi cảnh sơ đồ 2D một ảnh 1080x1920 (không có khung canh lề) để làm bảng phân cảnh.
// node chup.mjs <spec.json> <thư mục ra> [phần của cảnh, mặc định .9]
import {readFileSync,mkdirSync} from 'node:fs';import {join,dirname} from 'node:path';import {fileURLToPath,pathToFileURL} from 'node:url';
import {FONTS,moTrinhDuyet} from './cau_hinh.mjs';
const H=dirname(fileURLToPath(import.meta.url));
const [f,ra,k='.9']=process.argv.slice(2),spec=JSON.parse(readFileSync(f,'utf8'));mkdirSync(ra,{recursive:true});
const fonts=[[500,'Medium'],[700,'Bold'],[900,'Black']].map(([w,n])=>[w,readFileSync(join(FONTS,`DTPhudu-${n}.otf`),'base64')]);
const b=await moTrinhDuyet(),p=await b.newPage({viewport:{width:1080,height:1920}});let loi=0;p.on('pageerror',e=>{loi=1;console.error('LỖI TRANG',e.message)});
await p.goto(pathToFileURL(join(H,'so-do-2d/runtime.html')).href);await p.evaluate(([s,f])=>init(s,f),[spec,fonts]);let t=0;
for(const[i,s]of spec.scenes.entries()){await p.evaluate(x=>seek(x),t+s.duration*(s.chup??+k));t+=s.duration;await p.screenshot({path:join(ra,`c${String(i+1).padStart(2,'0')}.jpg`),type:'jpeg',quality:90})}
await b.close();console.log(spec.scenes.length,'ảnh');process.exit(loi);
