"""Dựng bản hoàn chỉnh từ plan/canh.json khi ĐÃ có giọng: cắt giấy + cảnh thật + phụ đề + nhạc + tiếng động.
Cần: voice/voice.mp3, voice/loi_thoai_chot.txt (chữ hiện), work/align/words.json (align.py), plan/dung.json
Chạy: python -X utf8 dung_ghep.py <dự án> [--nhac] [--spec] [--xem]
  --nhac: chỉ trộn các bản nhạc thử với giọng, chưa dựng hình; --spec: chỉ ghi plan/cat_giay_that.json (kèm phụ đề) để render riêng phần cắt giấy;
  --xem: xuất work/xem_truoc.mp4, không đè lên bản final
Lần sau chạy lại chỉ render cắt giấy khi spec đổi. Đường dẫn kho hình, nhạc, tiếng động lấy từ kit.config.json; bộ nén do encoder.auto_encoder() chọn.
plan/dung.json: phu_de 'tap_chi' (phụ đề tạp chí của cat-giay, phr đánh dấu *từ khóa*; bỏ trống là phụ đề trắng cũ), slug, prefix, phr 'cụm|cụm' (2-5 chữ), cta (số cụm chữ vàng, vị trí bắt đầu), bgm, bgm_ss, bgm_lu, thumb{canh,giay,crop,title,fs,pose,py}, nhac_thu[], meta{}; tùy chọn: duoi (giây hình giữ thêm sau tiếng, mặc định .45), mo_ra (giây mờ dần về đen ở cuối), co_phu_de (tỉ lệ cỡ phụ đề tạp chí, mặc định .78 là chữ 48,4 px) hoặc phu_de_kieu {co, dem}, 'cu' là kiểu to trước 29/12; am_giu (đường dẫn trong dự án: chép nguyên luồng tiếng của bản đã duyệt, không trộn lại, dùng khi chỉ sửa hình)
"""
import json,sys,re,subprocess,pathlib,hashlib,cv2,numpy as np
from concurrent.futures import ThreadPoolExecutor
H=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import cau_hinh as CH
from encoder import auto_encoder
from nhip import neo,chuan
import phu_de as PDE
import vip as VIP
from chung import run,lu,ts,cl,ASS,FD
P=pathlib.Path(sys.argv[1]).resolve();T=P/'work/tmp';T.mkdir(parents=True,exist_ok=True);(P/'qc').mkdir(exist_ok=True)
D=json.loads((P/'plan/canh.json').read_text(encoding='utf8'));C=D['canh'];K=json.loads((P/'plan/dung.json').read_text(encoding='utf8'));FPS=30
W=json.loads((P/'work/align/words.json').read_text(encoding='utf8'));TXT=(P/'voice/loi_thoai_chot.txt').read_text(encoding='utf8').split()
assert len(W)==len(TXT)==sum(len(c['loi'].split()) for c in C) and ' '.join(TXT)==' '.join(c['loi'] for c in C),'lời, giọng, cảnh lệch nhau'
G=str(P/'voice/voice.mp3');dur=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',G]))
LANG=[(float(a),float(b)) for a,b in re.findall(r'silence_end: ([\d.]+) \| silence_duration: ([\d.]+)',run(['ffmpeg','-hide_banner','-i',G,'-af','silencedetect=n=-38dB:d=0.15','-f','null','-']))]
def vao(i):  # lúc chữ thứ i thật sự cất lên: lấy mép cuối khoảng lặng gần nhất
    if not i: return 0.0
    t=W[i]['start'];k=[e for e,d in LANG if -.12<e-t<.62 and e<W[min(i+1,len(W)-1)]['end']+.1];return min(k,key=lambda e:abs(e-t-.2)) if k else t
TAIL=K.get('duoi',.45);N=round((dur+TAIL)*FPS);i=0;c0=[]
for c in C: c0.append(i);i+=len(c['loi'].split())
fr=[0]+[round((vao(k)-.07)*FPS) for k in c0[1:]]+[N]
for k,c in enumerate(C): c['f0'],c['n']=fr[k],fr[k+1]-fr[k];c['t0']=fr[k]/FPS;c['dai_that']=c['n']/FPS;c['tu']=[(TXT[j],max(0,(vao(j) if j==c0[k] else W[j]['start'])-c['t0'])) for j in range(c0[k],c0[k]+len(c['loi'].split()))]
from bang_canh_uoc import uoc
for c in C:
    c['spec2']=neo(c['spec'],c['tu'],1 if K.get('vip') else c['dai_that']/uoc(c,D.get('toc_do',4.17))) if c['loai']=='cat_giay' else None
    if c.get('lop'): c['lop2']=neo(c['lop'],c['tu'])
TC=K.get('phu_de')=='tap_chi';KIEU=PDE.kieu(K);XEM='--xem' in sys.argv
CUE=PDE.cues(K['phr'],[vao(i) for i in range(len(W))],[w['end'] for w in W],[c['t0'] for c in C[1:]],K.get('cta',(0,0))) if TC else []
if '--spec' in sys.argv:
    (P/'plan/cat_giay_that.json').write_text(json.dumps({'phu_de_kieu':KIEU,'canh':[{'dai':c['dai_that'],**c['spec2'],'phu_de':PDE.theo_canh(CUE,c['t0'],c['dai_that'])} for c in C if c['loai']=='cat_giay']},ensure_ascii=False,indent=1),encoding='utf8');print('đã ghi spec');sys.exit()
SF=CH.SFX;CAT={x['id']:x for x in (lambda j:j if isinstance(j,list) else j.get('items') or j.get('files') or list(j.values())[0])(json.loads((SF/'_catalog.json').read_text(encoding='utf8')))}
def tieng_dong():  # một tiếng cho mỗi vật vào, cách nhau ít nhất 0,45 giây; dấu mộc ưu tiên
    E=[]
    for c in C:
        for v in (c['spec2'] or {}).get('vat',[]):
            t=v.get('vao',-1)
            if t is None or t<0 or v['loai']=='giay': continue
            E.append((c['t0']+t,'dap' if v.get('tu')=='dap' else 'nay' if v['loai'] in('nhan','but') else 'bay'))
    E.sort();O=[]
    for t,k in E:
        if O and t-O[-1][0]<.45:
            if k=='dap' and O[-1][1]!='dap': O[-1]=(t,k)
            continue
        O.append((t,k))
    return O
def dem_sfx():
    A=np.zeros((round((dur+TAIL)*48000)+48000*3,2),np.float32);w=[166,168,3115,174,175,1461];n=0;L=[]
    for t,k in tieng_dong():
        q,db,al=(2182,-15,'peak_s') if k=='dap' else (2358,-27,'onset_s') if k=='nay' else (w[n%6],-26,'peak_s');n+=k=='bay';x=CAT[q]
        f=next(SF.glob(f'*_{q}_*.mp3'));b=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(f),'-f','f32le','-ac','2','-ar','48000','-']),np.float32).reshape(-1,2)
        if k=='bay': b=b[:int(48000*1.0)]*np.linspace(1,.2,min(len(b),48000))[:,None]
        s=int((t+(.1 if k=='bay' else .16 if k=='dap' else 0)-x[al])*48000);o=max(0,-s);s=max(0,s);m=min(len(b)-o,len(A)-s);A[s:s+m]+=b[o:o+m]/max(1e-6,abs(b).max())*10**(db/20);L.append((round(t,2),k,q))
    A.tofile(T/'sfx.f32');return L
def tron(bgm,ss,luf,out,sfx=True):
    d=dur+TAIL;RA=max(1.3,K.get('mo_ra',0)+.3);v,_=lu(['-i',G])
    if K.get('vip'): VIP.nhac_dang(bgm,ss,d,C,TW,K.get('dang',4.5),K.get('lang',3)).tofile(T/'bgm.f32');run(['ffmpeg','-v','error','-y','-f','f32le','-ar','48000','-ac','2','-i',str(T/'bgm.f32'),'-c:a','pcm_f32le',str(T/'bgm.wav')]);bgm=str(T/'bgm.wav');ss=0
    b,_=lu(['-ss',str(ss),'-t',str(d),'-i',bgm]);g=v-luf-b
    run(['ffmpeg','-v','error','-y','-i',G,'-ss',str(ss),'-stream_loop','-1','-i',bgm,'-f','f32le','-ar','48000','-ac','2','-i',str(T/'sfx.f32'),'-filter_complex',f"[0:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{d}[a];[1:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{d},volume={g}dB,afade=t=in:d=0.3,afade=t=out:st={d-RA}:d={RA}[b];[2:a]atrim=0:{d},volume={v+16}dB[s];[a][b]{'[s]' if sfx else ''}amix=inputs={3 if sfx else 2}:normalize=0[o]"+('' if sfx else ';[s]anullsink'),'-map','[o]','-c:a','pcm_f32le',str(T/'mix.wav')])
    m,_=lu(['-i',str(T/'mix.wav')]);k=-12.5-m
    for _ in range(4):
        af=f'volume={k}dB,aresample=192000,alimiter=limit=0.79:attack=2:release=60:level=false,aresample=48000';i1,tp=lu(['-i',str(T/'mix.wav')],af);k+=-12.5-i1
    run(['ffmpeg','-v','error','-y','-i',str(T/'mix.wav'),'-af',af,*(['-b:a','160k'] if str(out).endswith('mp3') else ['-c:a','pcm_s16le']),str(out)]);return round(g,1)
BG=lambda f:str(CH.BGM/f);TW=[]
if K.get('vip'):  # cú twist: khai bằng mấy chữ đầu trong lời
    for p in K['twist']: q=p.split();TW.append(vao(next(j for j in range(len(TXT)) if TXT[j:j+len(q)]==q)))
    A,SL=VIP.tieng(SF,CAT,C,TW,dur+TAIL);A.tofile(T/'sfx.f32')
else: SL=dem_sfx()
if '--nhac' in sys.argv:
    (P/'work/nhac').mkdir(exist_ok=True)
    for j,(f,ss) in enumerate(K['nhac_thu'],1): print(j,f,'gain',tron(BG(f),ss,K.get('bgm_lu',15),P/f'work/nhac/mix_{j}.mp3'))
    sys.exit()
# 1. cắt giấy theo giọng thật
CG=[c for c in C if c['loai']=='cat_giay'];spec=json.dumps({'canh':[{'dai':c['dai_that'],**c['spec2']} for c in CG]},ensure_ascii=False,indent=1)
f=T/'cat_giay.json';ma=hashlib.md5((spec+(H/'cat-giay/runtime.html').read_text(encoding='utf8')+''.join((H/'cat-giay'/q).read_text(encoding='utf8') for q in('hinh.js','vat-lieu.js','canh.js'))).encode()).hexdigest()
if CG and not((T/'cat_giay.md5').exists() and (T/'cat_giay.md5').read_text()==ma and (T/'cat_giay.mp4').exists()):
    f.write_text(spec,encoding='utf8');print(subprocess.run(['node',str(H/'cat-giay/render.mjs'),str(f),'--cq','17','--luong','4'],check=True,capture_output=True,encoding='utf8').stdout.strip());(T/'cat_giay.md5').write_text(ma)
(P/'plan/cat_giay_that.json').write_text(spec,encoding='utf8')
# 1a. sơ đồ 2D theo giọng thật: mốc trong cues ghi theo phần của cảnh (0 đến 1), nhân với độ dài thật
SD=[c for c in C if c['loai']=='so_do']
if SD:
    def _co(c): f=lambda v:round(v*c['dai_that'],3) if isinstance(v,(int,float)) else [f(x) for x in v];return {**c['spec'],'duration':c['dai_that'],'cues':{a:f(b) for a,b in c['spec']['cues'].items()}}
    sp=json.dumps({'accent':D.get('accent','#e8b84a'),'scenes':[_co(c) for c in SD]},ensure_ascii=False,indent=1);ms=hashlib.md5((sp+''.join((H/'so-do-2d'/q).read_text(encoding='utf8') for q in('runtime.html','render.mjs'))).encode()).hexdigest();(P/'plan/so_do_that.json').write_text(sp,encoding='utf8')
    if not((T/'so_do.md5').exists() and (T/'so_do.md5').read_text()==ms and (T/'so_do.mp4').exists()): (T/'so_do.json').write_text(sp,encoding='utf8');print(subprocess.run(['node',str(H/'so-do-2d/render.mjs'),str(T/'so_do.json')],check=True,capture_output=True,encoding='utf8').stdout.strip().splitlines()[-1]);(T/'so_do.md5').write_text(ms)
    a=0
    for c in SD: c['a']=a;a+=c['n']
# 1b. lớp dán trong suốt cho cảnh quay thật
CL=[c for c in C if c.get('lop')]
if CL:
    sp=json.dumps({'lop':True,'canh':[{'dai':c['dai_that'],**c['lop2']} for c in CL]},ensure_ascii=False,indent=1);ml=hashlib.md5((sp+''.join((H/'cat-giay'/q).read_text(encoding='utf8') for q in('runtime.html','vat-lieu.js','canh.js','render.mjs'))).encode()).hexdigest()
    if not((T/'lop.md5').exists() and (T/'lop.md5').read_text()==ml and (T/'lop.mov').exists()): (T/'lop.json').write_text(sp,encoding='utf8');print(subprocess.run(['node',str(H/'cat-giay/render.mjs'),str(T/'lop.json'),'--luong','4'],check=True,capture_output=True,encoding='utf8').stdout.strip());(T/'lop.md5').write_text(ml)
    a=0
    for c in CL: c['la']=a;a+=c['n']
# 2. từng cảnh đúng số khung
MAU=',setsar=1,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709'  # mọi cảnh cùng nhãn màu và tỉ lệ điểm ảnh; lệch nhãn thì lúc xuất ffmpeg dựng lại bộ lọc ở chỗ chuyển cảnh và rơi khung
NV=['-an',*auto_encoder('trung_gian',qp=15)];a=0
for c in CG: c['a']=a;a+=c['n']
def canh(k):
    c=C[k];o=str(T/f's{k:02}.mp4')
    if c['loai']=='nhan': VIP.nhan(P,c,T/f'n{k:02}.mp4');vf='null';inp=['-i',str(T/f'n{k:02}.mp4')]
    elif c['loai'] in('cat_giay','so_do'): vf=f"trim=start_frame={c['a']}:end_frame={c['a']+c['n']},setpts=PTS-STARTPTS";inp=['-i',str(T/f"{c['loai']}.mp4")]
    else:
        s=CH.duong(c['src']);vf=(f"setpts={c['cham']}*PTS,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1," if c.get('cham') else 'fps=30,')+(c['loc']+',' if c.get('loc') else '')+(f"crop={c['crop']}," if c.get('crop') else '')+'scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920'+(','+c['mau'] if c.get('mau') else '')+',setsar=1';inp=['-ss',str(c['tai']),'-i',str(s)]
        if K.get('vip'): z=c.get('z',1.05);vf+=f",{VIP.PHIM},scale=w='trunc(1080*(1+{z-1:.3f}*n/{c['n']})/2)*2':h=-2:eval=frame:flags=bicubic,crop=1080:1920,setsar=1"
    if c.get('lop'): run(['ffmpeg','-nostdin','-v','error','-y',*inp,'-ss',f"{c['la']/FPS:.5f}",'-i',str(T/'lop.mov'),'-filter_complex',f"[0:v]{vf}[a];[1:v]setpts=PTS-STARTPTS[b];[a][b]overlay=0:0:eof_action=repeat:shortest=0,format=yuv420p{MAU}[o]",'-map','[o]','-frames:v',str(c['n']),*NV,o])
    else: run(['ffmpeg','-nostdin','-v','error','-y',*inp,'-vf',vf+',format=yuv420p'+MAU,'-frames:v',str(c['n']),*NV,o]);g=int(subprocess.check_output(['ffprobe','-v','error','-count_packets','-select_streams','v','-show_entries','stream=nb_read_packets','-of','csv=p=0',o]).split(b',')[0]);assert g==c['n'],(k,c.get('src'),g,c['n'])
with ThreadPoolExecutor(3) as e: list(e.map(canh,range(len(C))))
(T/'c.txt').write_text(''.join(f"file 's{k:02}.mp4'\n" for k in range(len(C))));run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(T/'c.txt'),'-c','copy',str(T/'v.mp4')])
# 3. phụ đề
phr=[p.strip() for p in K['phr'].replace('\n','').split('|')];x,y=' '.join(cl(PDE.sach(p)) for p in phr),' '.join(map(cl,TXT));assert x==y,next((x[max(0,q-30):q+30],y[max(0,q-30):q+30]) for q in range(min(len(x),len(y))) if x[q]!=y[q])
cue=[];i=0
for p in phr:
    p=PDE.sach(p);n=len(p.split());assert (1 if TC else 2)<=n<=5,p;cue.append([vao(i)-.04 if i else 0,W[i+n-1]['end'],cl(p),i,p]);i+=n
cat=[c['t0'] for c in C[1:]]
for q in cue:
    for u in cat:
        if q[0]-.02<u<q[0]+.15: q[0]=u
for k,q in enumerate(cue):
    nx=cue[k+1][0] if k+1<len(cue) else dur+TAIL;q[1]=nx if nx-q[1]<.5 else q[1]+.15
    for u in cat:
        if abs(q[1]-u)<.15: q[1]=u
        elif q[0]<u-.12 and u<q[1]-.12: print(f'CHỮ VẮT CẢNH {u:.2f}: {q[:3]}')
Y=lambda s:re.sub(r'(?<=GO)Y(?=ARD)',r'{\\fnSegoe UI Black\\fs45}Y{\\fnDT Phudu Bold\\fs51}',s)
ass=ASS.replace('DT Phudu Bold,51,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,2.4,0','DT Phudu Bold,51,&H00FFFFFF,&H00FFFFFF,&H00101010,&H70000000,0,0,0,0,100,100,0,0,1,2.4,1.6').replace('DT Phudu Black,72,&H0000DFFF,&H0000DFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,3.2,0','DT Phudu Black,72,&H0000DFFF,&H0000DFFF,&H00101010,&H60000000,0,0,0,0,100,100,0,0,1,4.6,3');cs,cn=K.get('cta',[0,0]);pop='\\fscx85\\fscy85\\t(0,120,\\fscx100\\fscy100)'
for k,(a,b,t,_,goc) in enumerate(cue):
    if cs<=k<cs+cn and goc.endswith('?'): t+='?'
    ass+=f'Dialogue: 0,{ts(a)},{ts(b)},'+(f'CTA,,0,0,0,,{{\\an5\\pos(540,1490){pop}\\fs66}}{t}\n' if cs<=k<cs+cn else f'Default,,0,0,0,,{{\\an5\\pos(540,1498)}}{Y(t)}\n')
(T/'subs.ass').write_text(ass,encoding='utf8');(P/'work/cues.txt').write_text('\n'.join(f'{a:.2f}-{b:.2f} {t}' for a,b,t,_,_ in cue)+'\n',encoding='utf8')
if TC: (T/'pd.json').write_text(json.dumps({'dai':N/FPS,'phu_de':CUE,'phu_de_kieu':KIEU},ensure_ascii=False),encoding='utf8');run(['node',str(H/'cat-giay/render.mjs'),str(T/'pd.json'),'--lop-phu-de'])
# 4. bìa: nửa trên cảnh trong bài, dải tên, nửa dưới chị Nhạn
h=K['thumb'];(T/'title.txt').write_text(h['title'],encoding='utf8');TH=P/f"thumbnail_{K['prefix']}_{K['slug']}.png";OUT=P/'work/xem_truoc.mp4' if XEM else P/f"final_{K['prefix']}_{K['slug']}.mp4";TH=P/'work/tmp/bia.png' if XEM else TH
run(['ffmpeg','-v','error','-y','-ss',str(C[h['canh']-1]['t0']+h['giay']),'-i',str(T/'v.mp4'),'-i',str(CH.POSE/f"{h.get('pose','m1')}.jpg"),'-filter_complex',f"[0:v]crop={h['crop']},scale=1080:893:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:893[a];[1:v]scale=1080:-2,crop=1080:893:0:{h.get('py',330)}[b];color=white:s=1080x134[w];[a][w][b]vstack=inputs=3,drawtext=fontfile='{FD}/DTPhudu-Bold.otf':textfile='{str(T/'title.txt').replace(chr(92),'/').replace(':',chr(92)+':')}':fontsize={h.get('fs',74)}:fontcolor=black:x=(w-text_w)/2:y=960-text_h/2,format=rgb24[o]",'-map','[o]','-frames:v','1',str(TH)])
# 5. tiếng và xuất
import os;os.chdir(P);GIU=K.get('am_giu')
if GIU: cu=json.loads(pathlib.Path('edit-plan/plan.json').read_text(encoding='utf8'));g=cu['bgm_gain_db'];SL=cu['sfx']
else: g=tron(BG(K['bgm']),K.get('bgm_ss',0),K.get('bgm_lu',15),T/'am.wav')
MO=K.get('mo_ra',0)
# -reinit_filter 0: cảnh nào lệch nhãn (màu, vị trí điểm màu) ffmpeg cũng không dựng lại bộ lọc giữa chừng; dựng lại là setpts đếm từ 0 và rơi khung
run(['ffmpeg','-v','error','-y','-reinit_filter','0','-i','work/tmp/v.mp4','-loop','1','-framerate','30','-i',str(TH),'-i',GIU or 'work/tmp/am.wav',*(['-i','work/tmp/pd.mov'] if TC else []),'-filter_complex',"[0:v]setpts=N/30/TB[v0];"+("[v0][3:v]overlay=0:1420:eof_action=pass[x];" if TC else f"[v0]ass=filename=work/tmp/subs.ass:fontsdir='{FD}'[x];")+f"[x][1:v]overlay=0:0:eof_action=pass:enable='lt(t,0.099)'"+(f",fade=t=out:st={N/FPS-MO:.3f}:d={MO}" if MO else '')+",format=yuv420p[v]",'-map','[v]','-map','2:a','-r','30','-fps_mode','cfr','-frames:v',str(N),'-t',str(N/FPS),*auto_encoder('xem' if XEM else 'xuat',mbps=K.get('mbps',2.2)),*(['-c:a','copy'] if GIU else ['-c:a','aac','-b:a','256k']),'-movflags','+faststart',str(OUT)])
g2=int(subprocess.check_output(['ffprobe','-v','error','-count_packets','-select_streams','v','-show_entries','stream=nb_read_packets','-of','csv=p=0',str(OUT)]).split(b',')[0]);assert g2==N,('bản xuất thiếu khung',g2,N)
print(OUT.name,round(N/FPS,2),'s',round(OUT.stat().st_size/1048576,1),'MB; nhạc',g,'dB; LUFS/TP',lu(['-i',str(OUT)]),'; tiếng động',len(SL))
cap=cv2.VideoCapture(str(OUT));F=[]
for k,c in enumerate(C):
    for u in (.12,.55,.96):
        cap.set(1,int(c['f0']+c['n']*u+(3 if not k and u<.2 else 0)));im=cap.read()[1];l=cv2.Laplacian(cv2.cvtColor(cv2.resize(im[:1380],(540,690)),6),cv2.CV_64F).var();im=cv2.resize(im,(252,448),interpolation=3);cv2.putText(im,f"{k+1} {c['t0']+c['dai_that']*u:.1f} n{l:.0f}",(5,18),0,.5,(0,255,0),2);F.append(im)
while len(F)%12: F.append(F[0]*0)
R=[np.hstack(F[q:q+12]) for q in range(0,len(F),12)];[cv2.imwrite(f'qc/canh_{q//3+1}.jpg',np.vstack(R[q:q+3])) for q in range(0,len(R),3)]
(P/'work/canh_that.json').write_text(json.dumps([{k:c.get(k) for k in('loi','loai','t0','dai_that','ghi','src','tai','lip','y0')} for c in C],ensure_ascii=False,indent=1),encoding='utf8')
A=[dict(t=round(c['t0'],2),den=round(c['t0']+c['dai_that'],2),loi=c['loi'],loai=c['loai'],src=c.get('src') or (f"work/lip/{c['lip']}" if c['loai']=='nhan' else f"plan/{c['loai']}_that.json"),**(lambda x:{'a':round(x,2),'b':round(x+c['dai_that'],2)})(c['tai'] if 'tai' in c else c.get('a',0)/FPS)) for c in C];pathlib.Path('edit-plan').mkdir(exist_ok=True)
pathlib.Path('edit-plan/plan.json').write_text(json.dumps(dict(canh=A,bgm=BG(K['bgm']),bgm_gain_db=g,sfx=SL),ensure_ascii=False,indent=1),encoding='utf8')
pathlib.Path('edit-plan/metadata.json').write_text(json.dumps({**K['meta'],'axis_5a':'a2','voice_id':CH.CFG.get('voice_id',''),'bgm':BG(K['bgm']),'bgm_start':K.get('bgm_ss',0),'duration':N/FPS},ensure_ascii=False,indent=2),encoding='utf8')
pathlib.Path('scenes.md').write_text('# Các cảnh dựng\n\n'+'\n'.join(f"- {x['t']:.2f}–{x['den']:.2f}: {x['loi']} | {x['src']}"+(f" @ {x['a']}" if 'a' in x else '') for x in A)+'\n',encoding='utf8')
