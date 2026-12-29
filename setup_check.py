"""Kiểm môi trường trước khi làm video. python -X utf8 setup_check.py
In [PASS] / [WARN] / [FAIL] kèm cách sửa. Thoát 1 khi còn FAIL. WARN là phần tùy chọn, vẫn dựng được video."""
import sys,time
T0=time.time()
if sys.version_info<(3,10): sys.exit(f'[FAIL] Python {sys.version.split()[0]}: cần 3.10 trở lên. Cài từ python.org rồi tạo lại .venv')
import json,os,pathlib,re,shutil,subprocess
from concurrent.futures import ThreadPoolExecutor
KIT=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(KIT/'engine'))
for _o in(sys.stdout,sys.stderr):
    try: _o.reconfigure(encoding='utf8')
    except AttributeError: pass
try: import cau_hinh as CH
except SystemExit as e: print(e);sys.exit(1)   # kit.config.json hỏng: cau_hinh đã nói rõ dòng nào
P,W,F='PASS','WARN','FAIL'
def chay(a,t=25,**k):
    try: r=subprocess.run(a,capture_output=True,encoding='utf8',errors='replace',timeout=t,**k);return r.returncode,r.stdout,r.stderr
    except FileNotFoundError: return 127,'',f'không thấy lệnh {a[0]}'
    except (subprocess.TimeoutExpired,OSError) as e: return 1,'',type(e).__name__
def cuoi(s): return (s.strip().splitlines() or [''])[-1][:160]
# ---------- mỗi mục trả về [(mức, tên, chi tiết, cách sửa)]
def python():
    O=[(P,'Python',f'{sys.version.split()[0]} ({sys.executable})','')]
    for m,goi in(('numpy','numpy'),('cv2','opencv-python-headless'),('PIL','pillow')):
        try: O.append((P,m,__import__(m).__version__,''))
        except Exception as e: O.append((F,m,type(e).__name__,f'cài {goi}: .venv\\Scripts\\python -m pip install -r requirements.txt, rồi chạy bằng python trong .venv'))
    return O
def node():
    k,o,e=chay(['node','-v']);m=re.match(r'v(\d+)',o)
    if not m: return [(F,'Node',e or 'không chạy được','cài Node 20 trở lên từ nodejs.org, mở lại cửa sổ lệnh')]
    O=[(P if int(m[1])>=20 else F,'Node',o.strip(),'' if int(m[1])>=20 else 'nâng lên Node 20 trở lên')]
    k,o,e=chay(['node',str(KIT/'engine/cau_hinh.mjs'),'kiem'])
    if k: g=re.search(r'Error: (.*)',e);O.append((F,'Trình duyệt',(g[1] if g else cuoi(e))[:200],'chạy "npm install" trong thư mục này; cài Chrome hoặc "npx playwright-core install chromium"'))
    else: O.append((P,'Trình duyệt',f'Playwright mở được, bản {cuoi(o)}',''))
    return O
def ffmpeg():
    S='cài FFmpeg bản full rồi thêm vào PATH, hoặc khai "ffmpeg_dir" trong kit.config.json'
    for x in('ffmpeg','ffprobe'):
        k,o,e=chay([x,'-version'])
        if k: return [(F,x,e or 'không chạy được',S)]
    v=chay(['ffmpeg','-version'])[1].split('\n')[0].split(' Copyright')[0];f=chay(['ffmpeg','-hide_banner','-filters'])[1];c=chay(['ffmpeg','-hide_banner','-encoders'])[1]
    co={l.split()[1] for l in f.splitlines() if len(l.split())>2};th=[x for x in('ass','drawtext','minterpolate','loudnorm','ebur128','alimiter','overlay') if x not in co]+[x for x in('libx264','qtrle','aac') if not re.search(rf'\s{x}\s',c)]
    return [(F,'FFmpeg',f"{v}; thiếu {', '.join(th)}",'bản FFmpeg này thiếu thành phần, tải bản "full"') if th else (P,'FFmpeg',v+', đủ bộ lọc và libx264','')]
def nen():
    if not shutil.which('ffmpeg'): return []
    from encoder import co_nvenc,E
    if E.get('che_do')=='x264': return [(P,'Bộ nén','libx264 (kit.config.json chọn)','')]
    if co_nvenc(): return [(P,'Bộ nén','h264_nvenc chạy thật trên GPU','')]
    if E.get('che_do')=='nvenc': return [(F,'Bộ nén','config ép nvenc nhưng máy không chạy được','đổi encoder.che_do thành "auto"')]
    return [(W,'Bộ nén','không có NVENC, sẽ dùng libx264 -crf 20','vẫn dựng được, chậm hơn; có card NVIDIA thì cập nhật driver')]
def font():
    t=[f for f in('DTPhudu-Black.otf','DTPhudu-Bold.otf','DTPhudu-Medium.otf','DTPhudu-Black.woff2','DTPhudu-Bold.woff2') if not (CH.FONTS/f).exists()]
    s=pathlib.Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/seguibl.ttf'
    return [(F,'Font DT Phudu','thiếu '+', '.join(t),'git checkout engine/fonts') if t else (P,'Font DT Phudu','đủ 5 file kèm repo',''),
            (P,'Font Segoe UI Black','có','') if s.exists() else (W,'Font Segoe UI Black','không có, chữ Y nhìn giống V','cài font Segoe UI Black (seguibl.ttf)')]
def cau_hinh():
    if CH.FILE and CH.FILE.name!='kit.config.example.json': return [(P,'Cấu hình',CH.FILE.name,'')]
    return [(F,'Cấu hình','chưa có kit.config.json','copy kit.config.example.json kit.config.json, rồi sửa "assets_root"')]
def media():
    S='chép theo ASSETS_SYNC.md, rồi kiểm "assets_root" trong kit.config.json';O=[]
    co=lambda d,*m:d.is_dir() and any(next(d.rglob(x),None) for x in m)
    bgm=co(CH.BGM,'*.mp3','*.MP3');cat=CH.SFX/'_catalog.json'
    try: n=len(json.loads(cat.read_text(encoding='utf8')))
    except (OSError,ValueError): n=0
    O.append((P,'Media 1: âm thanh','nhạc và tiếng động, có _catalog.json','') if bgm and n else (F,'Media 1: âm thanh',f"{CH.AM_THANH}: thiếu {'nhạc bgm' if not bgm else 'sfx/mixkit/_catalog.json'}",S))
    k=sum(1 for f in CH.TU_LIEU.glob('*') if f.suffix.lower() in('.jpg','.png')) if CH.TU_LIEU.is_dir() else 0
    O.append((P,'Media 2: ảnh tư liệu',f'{k} ảnh','') if k else (F,'Media 2: ảnh tư liệu',f'{CH.TU_LIEU} trống hoặc không có',S))
    ds=json.loads((CH.ENGINE/'kho_clip_vang.json').read_text(encoding='utf8'))['clips']
    try: from lip_prep import tim_clip
    except ImportError: tim_clip=lambda i:next((f for c in ds if c['id']==i for f in(CH.LIP/c['file'],CH.LIP/'_cu'/c['file']) if f.exists()),CH.LIP/'_')   # máy chưa cài cv2
    t=[c['id'] for c in ds if not tim_clip(c['id']).exists()];b=[x for x in('m1','m2') if not (CH.POSE/f'{x}.jpg').exists()]
    O.append((F,'Media 3: clip chị Nhạn',f'thiếu {len(t)}/{len(ds)} clip vàng: '+', '.join(t),S) if t else (P,'Media 3: clip chị Nhạn',f'đủ {len(ds)} clip vàng',''))
    O.append((F,'Ảnh bìa pose','thiếu '+', '.join(b),'chép m1.jpg, m2.jpg vào pose/ cạnh clip vàng (ASSETS_SYNC.md, mục 3)') if b else (P,'Ảnh bìa pose','m1, m2',''))
    O.append((P,'Media 4: B-roll xưởng',str(CH.BROLL),'') if co(CH.BROLL,'*.mp4','*.MP4') else (F,'Media 4: B-roll xưởng',f'{CH.BROLL} trống hoặc không có',S))
    m=sorted(x.name for x in CH.HANG.iterdir() if x.is_dir()) if CH.HANG.is_dir() else []
    O.append((P,'Media 5: hàng tồn',f'{len(m)} mã: '+', '.join(m[:6])+(' ...' if len(m)>6 else ''),'') if m else (F,'Media 5: hàng tồn',f'{CH.HANG} chưa có mã nào','chép ít nhất mã đang làm (ASSETS_SYNC.md, mục 5)'))
    return O
def lenh(khoa,ten,trong,cwd=None):   # lệnh ngoài, tùy chọn: chỉ kiểm lệnh và các file nó trỏ tới, không chạy
    a=CH.CFG.get(khoa)
    if not a: return [(W,ten,f'"{khoa}" để trống',trong)]
    if not isinstance(a,list) or not all(isinstance(x,str) for x in a): return [(F,ten,f'"{khoa}" phải là mảng chuỗi','xem kit.config.example.json')]
    t=[] if shutil.which(a[0]) or pathlib.Path(a[0]).exists() else [a[0]]
    t+=[x for x in a[1:] if pathlib.PureWindowsPath(x).is_absolute() and not pathlib.Path(x).exists()]
    if cwd and not pathlib.Path(cwd).is_dir(): t.append(str(cwd))
    return [(F,ten,'không thấy '+', '.join(t),f'sửa "{khoa}" trong kit.config.json, hoặc để trống []')] if t else [(P,ten,'đường dẫn đúng (chưa chạy thử)','')]
def giong(): return lenh('voice_cmd','Lệnh thu giọng','máy không có lệnh thu giọng: đặt sẵn voice/voice.mp3 vào dự án',CH.CFG.get('voice_cwd'))
def whisper():
    p=CH.CFG.get('whisper_python') or sys.executable;k,o,e=chay([p,'-c','import importlib.util as u,sys;sys.exit(0 if u.find_spec("faster_whisper") and u.find_spec("ctranslate2") else 3)'])
    if k==0: return [(P,'Whisper căn chữ','có faster-whisper','')]
    return [(F,'Whisper căn chữ',f'python này chưa có faster-whisper' if k==3 else (cuoi(e) or f'lỗi {k}'),'pip install -r requirements.txt, hoặc sửa "whisper_python"')]
def vqc(): return lenh('vqc_cmd','Máy soát vqc','bỏ qua bước soát máy; phải tự xem kỹ video hơn')
def gate2(): return lenh('gate2_cmd','Soát lời gate2','bỏ qua soát lời tự động; phải tự đọc soát lời')
MUC=[python,cau_hinh,node,ffmpeg,nen,font,media,giong,whisper,vqc,gate2]
def lam(f):
    try: return f()
    except Exception as e: return [(F,f.__name__,f'{type(e).__name__}: {str(e)[:160]}','lỗi ngoài dự tính trong setup_check.py')]
def main():
    with ThreadPoolExecutor(len(MUC)) as e: R=[x for r in e.map(lam,MUC) for x in r]
    for m,t,c,s in R: print(f'[{m}] {t}: {c}'+(f'\n       SỬA: {s}' if s and m!=P else ''))
    f=sum(x[0]==F for x in R);w=sum(x[0]==W for x in R)
    print(f"\n{'FAIL' if f else 'PASS'}: {len(R)} mục, {f} lỗi, {w} nhắc, {time.time()-T0:.1f} giây");return 1 if f else 0
if __name__=='__main__': sys.exit(main())
