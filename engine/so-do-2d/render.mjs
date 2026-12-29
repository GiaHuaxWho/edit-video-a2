import { spawn } from 'node:child_process';
import { readFileSync, renameSync, rmSync } from 'node:fs';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { resolve, join } from 'node:path';

import { FONTS as fontDir, moTrinhDuyet, coNvenc } from '../cau_hinh.mjs';
const fps = 30;
const [file, flag, list, ...extra] = process.argv.slice(2);
if (!file || (flag && (flag !== '--still' || !list)) || extra.length) {
  throw Error('Dùng node render.mjs demo/nm13.json [--still 1,2,3]');
}
const spec = JSON.parse(readFileSync(file, 'utf8').replace(/^\uFEFF/, ''));
const base = resolve(file).replace(/\.json$/i, '');
const required = {
  quiz: ['bags question tags labels count', 'tag question', 'labels', 2],
  'xe-lop': ['slab cut split top bottom', 'top bottom'],
  'so-mat-cat': ['sections labels measure film bend crack peel', 'film', 'labels', 2],
  nguong: ['zoom ruler mark below grow above source', 'mark below above source'],
  'ba-viec': ['rows', 'question', 'items', 3],
  'rung-vun': ['bag peel fall label', 'label']
};
const nonempty = x => typeof x === 'string' && x.trim().length;
const samples = [];
let seconds = 0;
if (!Array.isArray(spec.scenes) || !spec.scenes.length) throw Error('Thiếu scenes');
for (const [i,s] of spec.scenes.entries()) {
  const check = (ok, key) => { if (!ok) throw Error(`Cảnh ${i+1} (${s.type}) sai hoặc thiếu ${key}`); };
  check(Object.hasOwn(required,s.type),'type');
  let [cues, keys, arr, n] = required[s.type];
  // Đố có thể thêm ô mép cắt (edges); lượt trả lời (answer 0 hoặc 1) thì không đếm số.
  if (s.type==='quiz' && s.edges) { check(nonempty(s.edges),'edges'); cues+=' edges'; }
  if (s.type==='quiz' && s.answer!=null) { check([0,1].includes(s.answer),'answer'); cues=cues.replace(' count','')+' answer'; }
  check(Number.isFinite(s.duration) && s.duration >= 3/fps, 'duration');
  check(/^#[\da-f]{6}$/i.test(s.accent ?? spec.accent),'accent');
  for (const k of keys.split(' ')) check(nonempty(s[k]),k);
  if (arr) check(Array.isArray(s[arr]) && s[arr].length===n && s[arr].every(nonempty),arr);
  const ordered = v => Array.isArray(v) && v.every((x,j) =>
    Number.isFinite(x) && x>=0 && x<=s.duration && (!j || x>v[j-1]));
  const interval = v => ordered(v) && v.length===2;
  for (const key of cues.split(' ')) {
    const v=s.cues?.[key];
    if (key==='rows') check(Array.isArray(v) && v.length>=1 && v.length<=3 && v.every(interval),'cues.rows');
    else if (key==='count') {
      check(Array.isArray(s.count) && s.count.length && s.count.every(nonempty),'count');
      check(ordered(v) && v.length===s.count.length && v.at(-1)<s.duration,'cues.count');
    } else check(interval(v),'cues.'+key);
  }
  const first = Math.ceil(seconds*fps-1e-7);
  seconds += s.duration;
  const end = Math.ceil(seconds*fps-1e-7);
  samples.push(first+Math.floor((end-first)*.25), Math.floor((first+end)/2), end-1);
}
const total = Math.ceil(seconds*fps-1e-7);
const stills = list?.split(',').map(value=>{
  const t=Number(value);
  if (!value.trim() || !Number.isFinite(t) || t<0 || t>=seconds) throw Error(`Mốc ảnh phải nằm trong [0, ${seconds}) giây`);
  return Math.floor(t*fps+1e-7);
});
const fonts = [[500,'Medium'],[700,'Bold'],[900,'Black']].map(([weight,name])=>
  [weight, readFileSync(join(fontDir,`DTPhudu-${name}.otf`),'base64')]);
const input = ['-f','image2pipe','-framerate',String(fps),'-c:v','png','-i','pipe:0'];
const nvenc = ['-c:v','h264_nvenc','-preset','p6','-rc','vbr','-cq','16','-b:v','0'];
const x264 = ['-c:v','libx264','-crf','16','-preset','medium'];
const guides = ['drawbox=x=80:y=250:w=860:h=1130:color=0x61efb3@0.85:t=3',
  'drawbox=x=0:y=1420:w=1080:h=160:color=0xe86969@0.28:t=fill'];
const jpg = ['-frames:v','1','-q:v','2','-pix_fmt','yuvj444p','-update','1'];
async function ffmpeg(args,frames) {
  const proc=spawn('ffmpeg',['-hide_banner','-loglevel','error','-y',...args],
    {stdio:[frames?'pipe':'ignore','ignore','pipe'],windowsHide:true});
  let err='';
  proc.stderr.on('data',d=>err+=d);
  const done=new Promise((res,rej)=>{
    proc.on('error',rej);
    proc.on('close',code=>code===0?res():rej(Error(`FFmpeg (${code}) ${err}`)));
  });
  const [exit,write]=await Promise.allSettled([done,frames && pipeline(Readable.from(frames),proc.stdin)]);
  if (write.reason && write.reason.code!=='EPIPE') throw write.reason;
  if (exit.reason) throw exit.reason;
  if (write.reason) throw write.reason;
}

const started=Date.now();
const browser = await moTrinhDuyet(
  // Raster SVG bằng CPU để kết quả không phụ thuộc bộ đệm GPU khi tua ngược.
  ['--force-color-profile=srgb','--hide-scrollbars','--disable-gpu','--disable-partial-raster']);
try {
  const page = await browser.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1,offline:true});
  let runtimeError;
  page.on('pageerror',e=>runtimeError=e);
  page.on('console',m=>{if(m.type()==='error') runtimeError=Error(m.text());});
  await page.goto(new URL('./runtime.html',import.meta.url).href);
  await page.evaluate(([s,f])=>window.init(s,f),[spec,fonts]);
  const session=await page.context().newCDPSession(page);
  async function* capture(indices) {
    for(const i of indices) {
      await page.evaluate(t=>window.seek(t),i/fps);
      if(runtimeError) throw runtimeError;
      const {data}=await session.send('Page.captureScreenshot',{format:'png',optimizeForSpeed:true});
      yield Buffer.from(data,'base64');
      if(!stills && (i+1)%90===0) console.log(`${i+1}/${total} khung`);
    }
  }
  if(stills) {
    const cols=Math.min(3,stills.length);
    const filters=[...guides,`tile=${cols}x${Math.ceil(stills.length/cols)}:color=0x050f0e`];
    await ffmpeg([...input,'-vf',filters.join(','),...jpg,base+'_check.jpg'],capture(stills));
  } else {
    const tmp=base+`.${process.pid}.part.mp4`;
    const available=coNvenc();
    const encode=async codec=>{
      console.log(codec[1],total,'khung');
      await ffmpeg([...input,...codec,'-an','-pix_fmt','yuv420p','-movflags','+faststart',tmp],
        capture(Array.from({length:total},(_,i)=>i)));
    };
    try {
      if(available) {
        try { await encode(nvenc); }
        catch(e) {
          if(runtimeError || !/nvenc|encoder|cuda/i.test(e.message)) throw e;
          console.warn('NVENC lỗi, chuyển qua libx264.',e.message);
          await encode(x264);
        }
      } else await encode(x264);
      renameSync(tmp,base+'.mp4');
    } finally { rmSync(tmp,{force:true}); }
    // Lấy mẫu từ chính file đã nén, mỗi hàng ứng với một cảnh.
    const filters=[`select='${samples.map(i=>`eq(n,${i})`).join('+')}'`,...guides,
      `drawtext=fontfile='${fontDir.replaceAll('\\','/').replace(':','\\:')}/DTPhudu-Medium.otf':text='%{pts\\:hms}':fontsize=40:fontcolor=0xb4ccc4:x=80:y=1730`,
      'scale=432:768:flags=lanczos',`tile=3x${spec.scenes.length}:padding=4:color=0x32403e`];
    await ffmpeg(['-i',base+'.mp4','-vf',filters.join(','),...jpg,base+'_check.jpg']);
    console.log(base+'.mp4',seconds,'s');
  }
  console.log(base+'_check.jpg',`(${((Date.now()-started)/1000).toFixed(1)} s)`);
} finally { await browser.close(); }
