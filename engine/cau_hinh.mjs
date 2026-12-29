// Bản Node của cau_hinh.py: đọc cùng kit.config.json, tìm Playwright, mở trình duyệt, chọn bộ nén.
import {createRequire} from 'node:module';import {spawnSync} from 'node:child_process';import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
export const ENGINE=path.dirname(fileURLToPath(import.meta.url)),KIT=path.dirname(ENGINE),FONTS=path.join(ENGINE,'fonts');
const f=[process.env.PN_MOTION_CONFIG,path.join(KIT,'kit.config.json'),path.join(KIT,'kit.config.example.json')].find(p=>p&&fs.existsSync(p));
export const CFG=f?JSON.parse(fs.readFileSync(f,'utf8').replace(/^\uFEFF/,'')):{};
const P=(k,d)=>path.resolve(KIT,CFG[k]||d);
export const ASSETS=P('assets_root','media'),TU_LIEU=P('tu_lieu',path.join(ASSETS,'_shared/motion-templates/cat-giay/tu-lieu'));
if(CFG.ffmpeg_dir)process.env.PATH=path.resolve(KIT,CFG.ffmpeg_dir)+path.delimiter+process.env.PATH;
function playwright(){for(const g of[path.join(KIT,'package.json'),CFG.playwright_from].filter(Boolean))for(const n of['playwright','playwright-core']){try{return createRequire(g)(n)}catch(e){if(e.code!=='MODULE_NOT_FOUND')throw e}}throw Error('Chưa có Playwright: chạy "npm install" trong '+KIT)}
export async function moTrinhDuyet(args=[]){const{chromium}=playwright();let loi;for(const c of[CFG.browser_channel||'chrome',null]){try{return await chromium.launch({...(c?{channel:c}:{}),headless:true,args})}catch(e){loi=e}}throw Error('Không mở được Chrome lẫn Chromium. Cài Chrome, hoặc chạy "npx playwright install chromium". '+loi.message.split('\n')[0])}
const E=typeof CFG.encoder==='string'?{che_do:CFG.encoder}:CFG.encoder||{};let nv;
export function coNvenc(){if(nv===undefined)nv=E.che_do!=='x264'&&spawnSync('ffmpeg',['-v','error','-f','lavfi','-i','color=black:s=1080x1920:r=30','-frames:v','2','-c:v','h264_nvenc','-pix_fmt','yuv420p','-f','null','-'],{windowsHide:true}).status===0;return nv}
// nvenc: cờ dùng khi máy có GPU; crf: mức libx264 khi không có
export const boNen=(nvenc,crf=E.crf??20)=>coNvenc()?nvenc:['-c:v','libx264','-preset',E.preset||'medium','-crf',String(crf)];
if(process.argv[2]==='kiem'){const b=await moTrinhDuyet();console.log(b.version());await b.close()}
