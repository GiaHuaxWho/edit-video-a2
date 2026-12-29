"""Hàng rào kiểm plan trước khi dựng. python -X utf8 validate_plan.py <thư_mục_dự_án> [--giai-doan bang|day-du] [--json]
  day-du (mặc định): cần đủ plan/canh.json, dung.json, lip.json.   bang: mới làm bảng phân cảnh, chưa có dung.json / lip.json thì chỉ nhắc.
In [FAIL] / [WARN] kèm file:dòng và cách sửa. Thoát 0 khi không có FAIL. Sửa hết FAIL rồi mới chạy bước sau; đừng sửa code để lách."""
import json,sys,re,pathlib,subprocess,difflib,unicodedata
from concurrent.futures import ThreadPoolExecutor
KIT=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(KIT/'engine'))
import cau_hinh as CH
from nhip import moc,chuan,deu
from bang_canh_uoc import uoc
LOAI={'nhan','cat_giay','that','so_do'}
VAT={'vat_that','cat_anh','anh','giay_co','moc','sap','giay','nhan','dau','chu_cat','but','mua','hinh'}
TU={'trai','phai','tren','duoi','nay','dap','tay'};MAU={'kem','nau','xanh','dem','do','kraft','xam','vang','than'}
SO_DO={'quiz':'bags question tags labels','xe-lop':'slab cut split top bottom','so-mat-cat':'sections labels measure film bend crack peel','nguong':'zoom ruler mark below grow above','ba-viec':'rows','rung-vun':'bag peel fall label'}
SO_DO_CHU={'quiz':('tag question','labels',2),'xe-lop':('top bottom','',0),'so-mat-cat':('film','labels',2),'nguong':('mark below above','',0),'ba-viec':('question','items',3),'rung-vun':('label','',0)}
HINH=set(re.findall(r'^ {2}([A-Za-z_]+):',(CH.ENGINE/'cat-giay/hinh.js').read_text(encoding='utf8').split('H={')[-1],re.M))
cl=lambda s:re.sub(r'[^\w\s]','',s).upper();so=lambda x:isinstance(x,(int,float)) and not isinstance(x,bool);chu=lambda x:isinstance(x,str) and x.strip()!=''
BON_VIDEO={'noi_thich-loai-da-nay':'Nhạn rất thích loại da này vì.mp4',
 'noi_doan-duoc-khong':'Anh chị có đoán được.mp4',
 'noi_cung-binh-luan':'Cùng bình luận chia sẻ với bạn nhé.mp4',
 'noi_gioi-thieu-19s':'c Nhan noi.mp4'}   # chủ kênh chốt 29/12: chỉ 4 video trong drive-nhan-lipsync/chuan-duy-nhat; khóa ở đây, sửa kho_clip_vang.json không nới được
NHAN_CAM=re.compile(r'^(?:nguồn|ảnh)\b[^:]{0,20}:|\bcc[ -]by\b|minh\s+h(?:ọa|oạ|oa)\b|không\s+phải\s+(?:là\s+)?mẫu|không\s+phải[^.]{0,25}(?:của|chính)\s+hãng')   # chủ kênh chốt 29/12: không in lên hình
gon=lambda x:' '.join(unicodedata.normalize('NFC',x).lower().split())
def chuoi(x): return [x] if isinstance(x,str) else [z for y in (x.values() if isinstance(x,dict) else x if isinstance(x,list) else ()) for z in chuoi(y)]
def anh(c):   # mọi ảnh tư liệu một cảnh dùng tới
    A=[]
    for ten in('spec','lop'):
        q=c.get(ten)
        if not isinstance(q,dict) or c['loai']=='so_do': continue
        na=q.get('nen_anh') or {};A+=[na.get('src'),na.get('src2')]+[v.get('src') for v in q.get('vat',[])+q.get('manh',[])]+[v.get('phu') for v in q.get('vat',[])]
        if any(v.get('tu')=='tay' for v in q.get('vat',[])): A.append(q.get('tay','tay_dat.png'))
    return {a for a in A if a}
def cc_by():   # {tên file: (tác giả, giấy phép)} của ảnh đòi ghi công, đọc từ các bảng trong NGUON_ANH.md của kit và của kho ảnh đang dùng
    O={}
    for f in dict.fromkeys((CH.ENGINE/'cat-giay/tu-lieu/NGUON_ANH.md',CH.TU_LIEU/'NGUON_ANH.md')):
        if not f.exists(): continue
        dau=[]
        for l in f.read_text(encoding='utf-8-sig').splitlines():
            o=[x.strip() for x in l.strip().strip('|').split('|')] if l.startswith('|') else []
            if 'File' in o: dau=o
            if 'File' in o or len(o)!=len(dau) or 'Giấy phép' not in dau: continue
            q=dict(zip(dau,o));g=re.search(r'CC[ -]BY(?:-[A-Z]{2})*(?: \d\.\d)?',q['Giấy phép']);than=''
            for a,b in re.findall(r'([\w\-]*)(\.(?:jpe?g|png|webp|mp4|mov))\b',q['File'],re.I):
                than=a or than;O.pop(than+b,None)
                if g: O[than+b]=(re.split(r' from | at |[;,(]',q.get('Tác giả',''))[0].strip(),g[0])
    return O
class Kiem:
    def __init__(s,P,gd='day-du'): s.P=pathlib.Path(P).resolve();s.gd=gd;s.L=[];s.raw={}
    def bao(s,muc,luat,noi,msg,sua=''):
        x=dict(muc=muc,luat=luat,noi=noi,loi=msg,sua=sua)
        if x not in s.L: s.L.append(x)
    def fail(s,*a): s.bao('FAIL',*a)
    def warn(s,*a): s.bao('WARN',*a)
    def dong(s,f,*tim):   # tìm lần lượt từng mẩu chữ, trả về 'plan/x.json:12'
        t=s.raw.get(f,'');i=0
        for q in tim:
            q=json.dumps(q,ensure_ascii=False) if not str(q).startswith('"') else q;j=t.find(q,i)
            if j<0: break
            i=j
        return f"{f}:{t.count(chr(10),0,i)+1}" if t else f
    def doc(s,f,batbuoc=True):
        p=s.P/f
        if not p.exists():
            (s.fail if batbuoc else s.warn)(1,f,'chưa có file','chép khuôn từ templates/gd02-sample/ rồi thay nội dung');return None
        t=s.raw[f]=p.read_text(encoding='utf-8-sig')
        try: j=json.loads(t)
        except json.JSONDecodeError as e: s.fail(1,f'{f}:{e.lineno}',f'JSON hỏng ở cột {e.colno}: {e.msg}','xem dòng này và dòng ngay trên: thiếu/thừa dấu phẩy, ngoặc, nháy kép');return None
        if not isinstance(j,dict): s.fail(1,f'{f}:1','phải là một object { }','so với khuôn trong templates/gd02-sample/');return None
        return j
    # ---------- luật 1: khung dữ liệu
    def goc(s,c,i,w):   # sai kiểu dữ liệu thì báo rồi bỏ phần đó ra, để các luật sau vẫn chạy tiếp được
        def la(q,k,kieu,ten,vd):
            if q.get(k) is None: q.pop(k,None);return
            if not isinstance(q[k],kieu): s.fail(1,w(k),f'cảnh {i}: "{k}" phải là {ten}, đang là {json.dumps(q[k],ensure_ascii=False)[:60]}',vd);q.pop(k)
        la(c,'spec',dict,'object { }','xem một cảnh cùng loại trong templates/gd02-sample/');la(c,'lop',dict,'object { }','"lop": {"vat": [...], "nguon": "..."}');la(c,'tren',dict,'object { }','"tren": {"src":"...","tai":0,"tam":0.5}');la(c,'tieng',list,'danh sách','"tieng": [[830, 0.2, -19]]')
        for k in('src','lip','crop','loc','mau','ghi'): la(c,k,str,'chữ trong nháy kép',f'"{k}": "..."')
        for k in('y0','dy'):
            if c.get(k) is not None and not(isinstance(c[k],int) and not isinstance(c[k],bool) and 0<=c[k]<1920): s.fail(1,w(k),f'cảnh {i}: "{k}" phải là số nguyên từ 0 đến 1919');c.pop(k)
        if c.get('che') is not None and not(so(c['che']) and 0<=c['che']<=900): s.fail(1,w('che'),f'cảnh {i}: "che" phải là số dòng, 0 đến 900','thường 80 đến 130');c.pop('che')
        if c.get('z') is not None and not(all(so(x) and 1<=x<=2 for x in c['z']) and len(c['z'])==2 if isinstance(c['z'],list) else c.get('loai')=='that' and so(c['z']) and 1<=c['z']<=2): s.fail(1,w('z'),f'cảnh {i}: "z" sai','cảnh nhan: [1.0, 1.05]; cảnh that: một số như 1.05');c.pop('z')
        if 'nghi' in c and not(so(c['nghi']) and c['nghi']>=0): s.fail(1,w('nghi'),f'cảnh {i}: "nghi" phải là số giây');c.pop('nghi')
        for ten in('spec','lop'):
            q=c.get(ten)
            if not q or c.get('loai')=='so_do': continue
            la(q,'nen_anh',dict,'object { }','"nen_anh": {"src": "pho_postes.jpg"}')
            for k in('tieu_de','nguon'): la(q,k,str,'chữ trong nháy kép',f'"{k}": "..."')
            for k in('manh','vat'):
                la(q,k,list,'danh sách [ ]',f'"{k}": []')
                if k in q:
                    for v in q[k]:
                        if not isinstance(v,dict): s.fail(1,w(ten,k),f'cảnh {i}: trong "{k}" có mục không phải object {{ }}: {json.dumps(v,ensure_ascii=False)[:60]}',"mỗi mục là một object riêng, xem templates/gd02-sample/")
                    q[k]=[v for v in q[k] if isinstance(v,dict)]
                    for v in q[k]: la(v,'src',str,'tên file trong nháy kép','"src": "ruong_tron.png"');la(v,'di',dict,'object { }','"di": {"luc":"@chữ","trong":0.5,"x":170,"y":80}')
    def canh(s,D):
        C=D.get('canh')
        if not chu(D.get('ten')): s.fail(1,'plan/canh.json:1','thiếu "ten"','ghi tên bài')
        if not chu(D.get('job_id')): s.fail(1,'plan/canh.json:1','thiếu "job_id"','vd "VID-20261229-GD04-01"')
        if not isinstance(D.get('claims',[]),list) or 'claims' not in D: s.fail(1,'plan/canh.json:1','thiếu "claims" (danh sách số liệu đã kiểm)','thêm "claims": [] nếu bài không có số liệu')
        if 'toc_do' in D and not(so(D['toc_do']) and 2<=D['toc_do']<=7): s.fail(1,s.dong('plan/canh.json','toc_do'),'"toc_do" phải là số tiếng mỗi giây, 2 đến 7','bỏ hẳn dòng này để dùng 4,17');D.pop('toc_do')
        if not isinstance(C,list) or not C: s.fail(1,'plan/canh.json:1','"canh" phải là danh sách có ít nhất 1 cảnh');return []
        O=[]
        for i,c in enumerate(C,1):
            if not isinstance(c,dict) or not chu(c.get('loi')): s.fail(1,'plan/canh.json',f'cảnh {i} thiếu "loi"','mỗi cảnh giữ nguyên văn một khúc lời thoại');continue
            c['_i']=i;w=lambda *k,c=c:s.dong('plan/canh.json',c['loi'],*k);O.append(c);l=c.get('loai');s.goc(c,i,w)
            if c['loi']!=' '.join(c['loi'].split()): s.fail(1,w(),f'cảnh {i}: "loi" thừa dấu cách hoặc xuống dòng','để đúng một dấu cách giữa các chữ')
            for x in c['loi'].split():
                if x.strip('.,?!:;').isdigit() and len(x.strip('.,?!:;'))>4: s.fail(1,w(),f'cảnh {i}: số "{x}" dài hơn 4 chữ số, bộ ước nhịp không đọc được','viết 12.000 hoặc "mười hai nghìn"')
            if not isinstance(l,str) or l not in LOAI: s.fail(1,w('loai'),f'cảnh {i}: loai "{l}" không có',f'dùng một trong {sorted(LOAI)}');c['loai']=None;continue
            if not chu(c.get('ghi')): s.fail(1,w(),f'cảnh {i} thiếu "ghi"','ghi một dòng mô tả hình')
            if l=='that':
                if not chu(c.get('src')): s.fail(1,w(),f'cảnh {i} (that) thiếu "src"')
                if not so(c.get('tai')) or c['tai']<0: s.fail(1,w(),f'cảnh {i} (that) thiếu "tai" (giây bắt đầu trong clip)','vd "tai": 0');c['tai']=0
                if 'cham' in c and not(so(c['cham']) and 1<=c['cham']<=3): s.fail(1,w('cham'),f'cảnh {i}: "cham" phải từ 1 đến 3')
            if l=='nhan':
                if not chu(c.get('lip')): s.fail(1,w(),f'cảnh {i} (nhan) thiếu "lip"','vd "lip": "L1"')
                if c.get('y0') is not None and not c.get('tren'): s.fail(1,w('y0'),f'cảnh {i} chia đôi (có y0) nhưng thiếu "tren"','"tren": {"src":"...","tai":0,"tam":0.5}')
                if c.get('tren'):
                    if not chu(c['tren'].get('src')): s.fail(1,w('tren'),f'cảnh {i}: "tren" thiếu "src"');c.pop('tren')
                    elif not c['tren']['src'].lower().endswith(('.jpg','.png')) and not so(c['tren'].get('tai')): s.fail(1,w('tren'),f'cảnh {i}: "tren" là video, thiếu "tai"','vd "tai": 0');c['tren']['tai']=0
                if c.get('y0') is None and not c.get('che'): s.warn(1,w(),f'cảnh {i} (nhan) toàn khung không có "che"','thêm "che": 80 đến 130 để làm mờ kệ trên cùng')
            if l=='cat_giay':
                if not isinstance(c.get('spec'),dict): s.fail(1,w(),f'cảnh {i} (cat_giay) thiếu "spec"');continue
                if not (c['spec'].get('manh') or c['spec'].get('bo_cuc')): s.warn(1,w('spec'),f'cảnh {i} không có "bo_cuc" hay "manh", hình sẽ phẳng','thêm "bo_cuc": "A" đến "H"')
                if not c['spec'].get('nen_anh'): s.warn(1,w('spec'),f'cảnh {i} không có "nen_anh" (tầng 0)','thêm ảnh tư liệu kín màn')
                if c['spec'].get('bo_cuc') not in (None,*'ABCDEFGH'): s.fail(1,w('bo_cuc'),f"cảnh {i}: bo_cuc \"{c['spec']['bo_cuc']}\" không có",'dùng A đến H')
            if l=='so_do':
                q=c.get('spec') or {};t=q.get('type')
                if not isinstance(t,str) or t not in SO_DO: s.fail(1,w('type'),f'cảnh {i} (so_do): type "{t}" không có',f'dùng một trong {sorted(SO_DO)}');continue
                ks,arr,n=SO_DO_CHU[t];cu=q.get('cues') if isinstance(q.get('cues'),dict) else {};ks=ks.split();can=SO_DO[t].split()
                if t=='quiz':
                    if q.get('edges'): can.append('edges')
                    if q.get('answer') is not None:
                        can.append('answer')
                        if q['answer'] not in(0,1) or isinstance(q['answer'],bool): s.fail(1,w('answer'),f'cảnh {i} (so_do quiz): answer phải là 0 (túi trái) hoặc 1 (túi phải)')
                    else:
                        n3,m3=q.get('count'),cu.get('count')
                        if not(isinstance(n3,list) and n3 and all(map(chu,n3)) and isinstance(m3,list) and len(m3)==len(n3) and all(so(x) and 0<=x<1 for x in m3) and all(a<b for a,b in zip(m3,m3[1:]))): s.fail(1,w('cues'),f'cảnh {i} (so_do quiz): count và cues.count phải cùng số mục, mốc tăng dần','"count": ["3","2","1"], cues.count: [0.7, 0.8, 0.9]; lượt trả lời thì dùng "answer"')
                for k in ks:
                    if not chu(q.get(k)): s.fail(1,w('spec'),f'cảnh {i} (so_do {t}) thiếu chữ "{k}"')
                if arr and not(isinstance(q.get(arr),list) and len(q[arr])==n and all(map(chu,q[arr]))): s.fail(1,w('spec'),f'cảnh {i} (so_do {t}): "{arr}" phải có đúng {n} dòng chữ')
                for k in can:
                    v=cu.get(k);cap=lambda y:isinstance(y,list) and len(y)==2 and all(so(x) and 0<=x<=1 for x in y) and y[0]<y[1]
                    if not(isinstance(v,list) and 1<=len(v)<=3 and all(map(cap,v)) if k=='rows' else cap(v)): s.fail(1,w('cues'),f'cảnh {i} (so_do {t}): cues.{k} thiếu hoặc nằm ngoài 0 đến 1','cặp [bắt đầu, kết thúc] tăng dần, ghi theo phần của cảnh, vd [0.1, 0.3]'+('; rows gồm 1 đến 3 cặp' if k=='rows' else ''))
            for ten in('spec','lop'):
                q=c.get(ten)
                if not isinstance(q,dict) or l=='so_do': continue
                for m in q.get('manh',[]):
                    if not all(so(m.get(k)) for k in 'xywh'): s.fail(1,w(ten,'manh'),f'cảnh {i}: một mảnh giấy thiếu x, y, w hoặc h')
                    if not isinstance(m.get('mau','kem'),str) or m.get('mau','kem') not in MAU: s.fail(1,w(ten,m['mau']),f"cảnh {i}: màu giấy \"{m['mau']}\" không có",f'dùng {sorted(MAU)}')
                for v in q.get('vat',[]):
                    t=v.get('loai');d=lambda *k:w(ten,'vat',*k)
                    if not isinstance(t,str) or t not in VAT: s.fail(1,d(t if chu(t) else 'loai'),f'cảnh {i}: vat.loai "{t}" không có',f'dùng một trong {sorted(VAT)}');continue
                    if not(so(v.get('x')) and so(v.get('y'))): s.fail(1,d(t),f'cảnh {i}: vật "{t}" thiếu x hoặc y')
                    if t in('vat_that','cat_anh','anh') and not chu(v.get('src')): s.fail(1,d(t),f'cảnh {i}: vật "{t}" thiếu "src"')
                    if t in('vat_that','cat_anh','anh','giay','but','mua') and not so(v.get('w')): s.fail(1,d(t),f'cảnh {i}: vật "{t}" thiếu "w" (bề rộng)')
                    if t in('but','mua','giay') and not so(v.get('h')): s.fail(1,d(t),f'cảnh {i}: vật "{t}" thiếu "h"')
                    if t in('nhan','dau','chu_cat') and not chu(v.get('chu')): s.fail(1,d(t),f'cảnh {i}: vật "{t}" thiếu "chu"')
                    if t=='hinh' and v.get('ten') not in HINH: s.fail(1,d(t),f'cảnh {i}: vật "hinh" có ten "{v.get("ten")}" không có',f'dùng {sorted(HINH)}')
                    if not isinstance(v.get('tu','nay'),str) or v.get('tu','nay') not in TU: s.fail(1,d(v['tu']),f"cảnh {i}: tu \"{v['tu']}\" không có",f'dùng {sorted(TU)}')
                    if v.get('tu')=='duoi': s.warn(1,d('duoi'),f'cảnh {i}: vật vào từ "duoi" lướt qua phụ đề','dùng trai, phai hoặc tren')
                    if l=='nhan' and c.get('y0') is None and so(v.get('y')) and v['y']<1160: s.warn(1,d(t),f'cảnh {i}: vật "{t}" ở y={v["y"]} dễ che miệng, cằm chị Nhạn','đặt y từ 1160 trở xuống')
        return O
    # ---------- luật 2: lời khớp tuyệt đối
    def loi(s,C):
        nối=' '.join(c['loi'] for c in C).split();n=0
        for f in('voice/loi_thoai_chot.txt','script/loi_thoai_nhap.txt','loi_thoai_nhap.txt'):
            p=s.P/f
            if not p.exists(): continue
            n+=1;G=p.read_text(encoding='utf-8-sig').split()
            if G==nối: continue
            k=next((i for i in range(min(len(G),len(nối))) if G[i]!=nối[i]),min(len(G),len(nối)));dem=0;canh=C[-1]
            for c in C:
                dem+=len(c['loi'].split())
                if k<dem: canh=c;break
            s.fail(2,s.dong('plan/canh.json',canh['loi']),f"lời lệch {f}: file có {len(G)} chữ, canh.json có {len(nối)} chữ. Lệch từ chữ thứ {k+1}, cảnh {canh['_i']}: file \"{' '.join(G[max(0,k-3):k+4])}\" | canh.json \"{' '.join(nối[max(0,k-3):k+4])}\"",'sửa "loi" của cảnh đó cho giống y file lời, kể cả dấu câu, hoa thường')
        if not (s.P/'voice/loi_thoai_chot.txt').exists() and ((s.P/'voice/voice.mp3').exists() or (s.P/'work/align/words.json').exists()): s.fail(2,'voice/loi_thoai_chot.txt','đã có giọng nhưng thiếu bản chữ chốt','chép đúng lời đã thu vào voice/loi_thoai_chot.txt')
        if not n: s.fail(2,'script/loi_thoai_nhap.txt','chưa có file lời thoại','tạo script/loi_thoai_nhap.txt')
        p=s.P/'voice/loi_doc_gensuite.txt'
        if p.exists() and len(p.read_text(encoding='utf-8-sig').split())!=len(nối): s.fail(2,'voice/loi_doc_gensuite.txt','bản chữ để đọc khác số chữ với lời hiện','tên nước ngoài phiên âm phải giữ nguyên số chữ, nối bằng gạch: Lu-i Vuýt-tông')
        p=s.P/'work/align/words.json'
        if p.exists():
            try: W=json.loads(p.read_text(encoding='utf8'));s.W=W if isinstance(W,list) and all(isinstance(x,dict) and so(x.get('start')) and so(x.get('end')) for x in W) else None
            except ValueError: s.W=None
            if s.W is None: s.fail(2,'work/align/words.json','mốc từng chữ hỏng hoặc sai khuôn, phải là [{"word","start","end"}, ...]','chạy lại: run_episode.py <dự án> --step voice --chi-can-nhip')
            elif len(s.W)!=len(nối): s.fail(2,'work/align/words.json',f'mốc từng chữ có {len(s.W or [])} chữ, lời có {len(nối)}','chạy lại: run_episode.py <dự án> --step voice --chi-can-nhip');s.W=None
        return nối
    # ---------- luật 3: mốc @chữ
    def mocchu(s,C):
        for c in C:
            tu=deu(c['loi'],10.0);T=[w for w,_ in tu]
            for ten in('spec','lop'):
                q=c.get(ten)
                if not isinstance(q,dict) or c['loai']=='so_do': continue
                for v in q.get('vat',[]):
                    for noi,x in [('vao',v.get('vao')),('ra',v.get('ra')),('di.luc',(v.get('di') or {}).get('luc'))]:
                        if x is None or so(x): continue
                        if isinstance(x,str):
                            try: moc(x,tu,1);continue
                            except AssertionError: pass
                        m=re.fullmatch(r'@([^#+\-]+)(?:#(\d+))?([+\-][\d.]+)?',x) if isinstance(x,str) else None
                        if m:
                            co=sum(chuan(w)==chuan(m[1]) for w in T);g=difflib.get_close_matches(m[1],[w.strip('.,?!:;') for w in T],2,.5);msg=f"chữ \"{m[1]}\" chỉ có {co} lần, không có lần thứ {m[2]}" if co else f"không có chữ \"{m[1]}\" trong câu";sua=f"chữ có trong câu: {' '.join(T)}"+(f" (gần nhất: {', '.join('@'+a for a in g)})" if g else '')
                        else: msg=f'mốc "{x}" sai cách viết';sua='viết "@chữ", "@chữ#2", "@chữ+0.3" (một chữ, không có dấu cách) hoặc số giây'
                        s.fail(3,s.dong('plan/canh.json',c['loi'],ten,x),f"cảnh {c['_i']}, vật \"{v.get('loai')}\", {noi}: {msg}",sua)
    # ---------- luật 4: file có thật
    def tep(s,C,K,dai):
        if not CH.ASSETS.is_dir(): s.fail(4,'kit.config.json',f'không thấy kho media {CH.ASSETS}','chép media theo ASSETS_SYNC.md rồi sửa "assets_root"');return
        V=[]
        for c in C:
            w=lambda *k:s.dong('plan/canh.json',c['loi'],*k)
            for a in anh(c):
                if not (CH.TU_LIEU/a).exists():
                    g=difflib.get_close_matches(a,[p.name for p in CH.TU_LIEU.glob('*.*')],2,.5);s.fail(4,w(a),f"cảnh {c['_i']}: không có ảnh tu-lieu/{a}",(f"gần nhất: {', '.join(g)}. " if g else '')+'Ảnh mới phải ghi vào NGUON_ANH.md')
            for q,ten in((c if c['loai']=='that' else None,'src'),(c.get('tren'),'tren')):
                if not q or not chu(q.get('src')): continue
                f=CH.duong(q['src'])
                if not f.exists(): s.fail(4,w(q['src']),f"cảnh {c['_i']}: không có file {f}",'kiểm tên file, hoặc chép kho theo ASSETS_SYNC.md')
                elif f.suffix.lower() not in('.jpg','.png'): V.append((c,q,f,w(q['src'])))
        def do(x):
            r=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,duration:stream_side_data=rotation:format=duration','-of','json',str(x[2])],capture_output=True,text=True)
            try: j=json.loads(r.stdout);v=j['streams'][0];w,h=v['width'],v['height'];xoay=any(abs(int(z.get('rotation',0)))%180==90 for z in v.get('side_data_list',[]));return float(v.get('duration') or j['format']['duration']),*((h,w) if xoay else (w,h))
            except (ValueError,KeyError,IndexError): return None
        with ThreadPoolExecutor(8) as e: R=list(e.map(do,V))
        for (c,q,f,noi),r in zip(V,R):
            d,W,H=r or (None,0,0);g=re.match(r'(\d+):(\d+)(?::|$)',str(q.get('crop') or '')) if q is c else None
            if g: W,H=min(W,int(g[1])),min(H,int(g[2]))
            be=round(min(W,H*(9/16 if q is c else 1080/760)))   # bề ngang thật còn lại sau khi cắt vừa khung (chia đôi: ô trên 1080x760)
            if d and be<1078: s.warn(4,noi,f"cảnh {c['_i']}: {f.name} sau khi cắt chỉ còn {be} px bề ngang, phải phóng lên 1080 nên sẽ mờ",'chọn clip dọc 1080x1920 hoặc 4K: B-roll xưởng, túi nhà; đừng cắt clip ngang 1080p')
            n=(q.get('tai') or 0)+dai[c['_i']]/(c.get('cham',1) if q is c else 1)
            if d is None: s.fail(4,noi,f"cảnh {c['_i']}: ffprobe không đọc được {f.name}")
            elif n>d+.03: (s.fail if s.W else s.warn)(4,noi,f"cảnh {c['_i']}: clip dài {d:.1f}s, cảnh cần tới giây {n:.1f}"+('' if s.W else ' (ước theo số chữ)'),'giảm "tai", chọn clip dài hơn, hoặc "cham": 1.3 để quay chậm')
        if K:
            if chu(K.get('bgm')) and not (CH.BGM/K['bgm']).is_file(): s.fail(4,s.dong('plan/dung.json','bgm'),f"không có nhạc {K['bgm']}",f'chọn file trong {CH.BGM}')
            h=K['thumb'] if isinstance(K.get('thumb'),dict) else {}
            if not (CH.POSE/f"{h.get('pose','m1')}.jpg").exists(): s.fail(4,s.dong('plan/dung.json','thumb'),f"không có ảnh bìa pose/{h.get('pose','m1')}.jpg trong {CH.POSE}",'dùng m1 hoặc m2, xem ASSETS_SYNC.md')
            t=CH.SFX/'_catalog.json'
            if not t.exists(): s.fail(4,'kit.config.json',f'không có {t}','chép thư mục âm thanh theo ASSETS_SYNC.md')
            else:
                j=json.loads(t.read_text(encoding='utf8'));j=j if isinstance(j,list) else j.get('items') or j.get('files') or list(j.values())[0];ID={x['id'] for x in j}
                for c in C:
                    for x in c.get('tieng',[]):
                        if not(isinstance(x,list) and len(x)==3 and all(map(so,x))): s.fail(1,s.dong('plan/canh.json',c['loi'],'tieng'),f"cảnh {c['_i']}: tieng phải là [[id, giây, dB], ...]")
                        elif x[0] not in ID: s.fail(4,s.dong('plan/canh.json',c['loi'],'tieng'),f"cảnh {c['_i']}: không có tiếng động số {x[0]}",'xem _catalog.json')
    # ---------- luật 5: Cổng 3
    def lip(s,J,C,vip):
        dung=[c for c in C if c['loai']=='nhan'];f='plan/lip.json'
        if not J:
            if dung and J is not None: s.fail(5,f,'có cảnh "nhan" nhưng lip.json trống')
            return
        kho=json.loads((CH.ENGINE/'kho_clip_vang.json').read_text(encoding='utf8'));KHO={c['id']:c for c in kho['clips'] if BON_VIDEO.get(c['id'])==c['file']};bo={};vang=lambda b:', '.join(c['id'] for c in kho['clips'] if c['bo']==b)
        if len(J)>3: s.fail(5,f'{f}:1',f'có {len(J)} đoạn lipsync ({", ".join(J)}), tối đa 3','gộp lại thành L1, L2, L3 liền mạch; không băm vụn')
        for n in J:
            if n not in('L1','L2','L3'): s.fail(5,s.dong(f,n),f'tên đoạn "{n}" sai','chỉ dùng L1, L2, L3')
        for c in dung:
            if c.get('lip') and c['lip'] not in J: s.fail(5,s.dong('plan/canh.json',c['loi'],'lip'),f"cảnh {c['_i']} gọi \"{c['lip']}\" nhưng lip.json không có",f'có sẵn: {", ".join(J)}')
        for n in J:
            if n not in {c.get('lip') for c in dung}: s.warn(5,s.dong(f,n),f'đoạn {n} không cảnh nào dùng','bỏ đi, đỡ tốn credit HeyGen')
        for n,q in J.items():
            d=lambda k:s.dong(f,n,k)
            if not isinstance(q,dict): s.fail(1,s.dong(f,n),f'{n} phải là object {{ }}','xem templates/gd02-sample/');continue
            if not chu(q.get('clip')): s.fail(1,d('clip'),f'{n} thiếu "clip"');continue
            for k,v in q.items():
                if isinstance(v,str) and k!='clip' and re.search(r'[\\/]|\.(?:mp4|mov|mkv|webm|m4v)$',v,re.I): s.fail(5,d(k),f'{n}: "{k}" trỏ tới file "{v}"','bỏ dòng này; nguồn lipsync chỉ khai bằng mã trong "clip"')
            t,k=q.get('t'),q.get('khung')
            if not(isinstance(t,list) and len(t)==2 and all(map(so,t)) and t[0]<t[1]): s.fail(1,d('t'),f'{n}: "t" phải là [giây đầu, giây cuối] trong voice.mp3');continue
            if not(isinstance(k,list) and len(k)==3 and all(so(x) and 0<=x<=1 for x in k)): s.fail(1,d('khung'),f'{n}: "khung" phải là [tâm x, tâm y, phần cao], mỗi số 0 đến 1');continue
            if not so(q.get('tai')) or q['tai']<0: s.fail(1,d('tai'),f'{n} thiếu "tai" (giây bắt đầu trong clip)');continue
            if not all(so(q.get(x,0)) and 0<=q.get(x,0)<=2 for x in('dem','du')): s.fail(1,d('dem'),f'{n}: "dem", "du" phải là số giây','để "dem": 0.15 và bỏ "du"');continue
            L=t[1]-t[0];v=q.get('cham',1)
            if not 3.0-1e-6<=L<=8.0+1e-6: s.fail(5,d('t'),f'{n} dài {L:.2f}s, phải từ 3,0 đến 8,0s','lấy trọn một câu liền hơi')
            if not so(v) or v<.92: s.fail(5,d('cham'),f'{n}: tốc độ nguồn {v} dưới 0,92, miệng sẽ lệch nhịp nghỉ','để "cham": 1, chọn clip nói dài hơn')
            elif v>1.08: s.warn(5,d('cham'),f'{n}: tốc độ nguồn {v} hơi nhanh','để gần 1')
            if not .75-1e-6<=k[2]<=.95+1e-6: s.fail(5,d('khung'),f'{n}: khung lấy {k[2]}, phải từ 0,75 đến 0,95','nhỏ quá là dí sát mặt, lộ micro')
            if q.get('dem',.15)<.1: s.fail(5,d('dem'),f"{n}: đệm {q['dem']}s quá ngắn, dễ mất âm đầu, cuối",'để "dem": 0.15')
            if q['clip'] not in KHO: s.fail(5,d('clip'),f"{n}: clip \"{q['clip']}\" "+('đã bị chủ kênh LOẠI' if re.split(r'[\\/]',q['clip'])[-1].lower().startswith('kb_c') or q['clip'] in kho['loai_bo'] else 'ghi bằng đường dẫn hoặc tên file, phải ghi mã' if re.search(r'[\\/]|\.\w{3,4}$',q['clip']) else 'chưa được duyệt'),f"chỉ được dùng 4 video. Bộ A: {vang('A')}. Bộ C: {vang('C')}");continue
            c=KHO[q['clip']];bo.setdefault(c['bo'],[]).append(n);het=q['tai']+(L+2*q.get('dem',.15)+q.get('du',.5))*(v if so(v) else 1)
            if het>c['dur']+.05: s.fail(5,d('tai'),f"{n}: clip {c['id']} dài {c['dur']}s, đoạn này cần tới giây {het:.2f}",'rút ngắn "t", đặt "tai": 0, giảm "du", hoặc đổi clip cùng bộ')
            if q['tai']<c['noi_lien'][0]-.35 or q['tai']+L*v>c['noi_lien'][1]+.45: s.warn(5,d('tai'),f"{n}: clip {c['id']} chỉ nói liền ở giây {c['noi_lien'][0]} đến {c['noi_lien'][1]}, ngoài đoạn đó miệng dễ đứng yên",'chọn đoạn nằm trong khoảng nói liền')
            import lip_prep
            if CH.ASSETS.is_dir() and not lip_prep.tim_clip(q['clip']).exists(): s.fail(4,d('clip'),f'{n}: không có file {lip_prep.tim_clip(q["clip"])}','chép Bộ Clip Vàng theo ASSETS_SYNC.md')
        if len(bo)>1: s.fail(5,s.dong(f,min(bo.items(),key=lambda x:len(x[1]))[1][0],'clip'),'TRỘN HAI BỘ TRANG PHỤC: '+'; '.join(f"Bộ {b}: {', '.join(x)}" for b,x in sorted(bo.items())),f"cả bài chỉ dùng một bộ. Bộ A: {vang('A')}. Bộ C: {vang('C')}")
        if s.W:   # đã có giọng: khung hình của cảnh phải nằm trong đoạn lipsync của nó, đúng phép tính của vip.nhan
            for k,c in enumerate(C):
                q=J.get(c.get('lip')) if c['loai']=='nhan' else None
                if not isinstance(q,dict) or not isinstance(q.get('t'),list) or len(q['t'])!=2 or not all(map(so,q['t'])): continue
                a,b=s.moc[k],s.moc[k+1];them=max(0,s.duoi-.45) if k+1==len(C) else 0;b-=them;dem,du=[q.get(x,y) if so(q.get(x,y)) else y for x,y in(('dem',.15),('du',.5))];t0,t1=q['t'];het=t1+dem+du
                if a<t0-dem-.04 or b>het+.02: s.fail(5,s.dong(f,c['lip'],'t'),f"cảnh {c['_i']} đọc ở giây {a:.2f} đến {b:.2f}, nhưng {c['lip']} chỉ phủ {t0} đến {t1}",'sửa "t" phủ hết các cảnh dùng đoạn này, rồi chạy lại lip-prep và HeyGen')
                elif them and b+them>het+.4: s.fail(5,s.dong(f,c['lip'],'du'),f"cảnh cuối còn hình tới giây {b+them:.2f} (duoi {s.duoi}), {c['lip']} chỉ có hình tới {het:.2f}",f'tăng "du" của {c["lip"]} rồi làm lại lip-prep và HeyGen, hoặc giảm "duoi" trong dung.json')
                elif b>t1+.45 and k+1<len(C): s.warn(5,s.dong(f,c['lip'],'t'),f"cảnh {c['_i']} còn {b-t1:.1f}s hình sau khi {c['lip']} hết tiếng (giây {t1})",'miệng đứng yên trong lúc giọng vẫn đọc? xem lại "t"')
        m=s.P/'work/lip/manifest.json'
        if m.exists():
            try: M=json.loads(m.read_text(encoding='utf8'))
            except ValueError: M={};s.fail(5,'work/lip/manifest.json','file hỏng','chạy lại lip-prep')
            for n,q in J.items():
                g=M.get(n) if isinstance(M,dict) else None
                if isinstance(g,dict) and isinstance(q,dict) and any(g.get(k,x)!=q.get(k,x) for k,x in(('clip',''),('t',[]),('tai',0),('khung',[]),('cham',1))): s.warn(5,s.dong(f,n),f'{n} đã đổi so với lần cắt trước','chạy lại --step lip-prep và gọi lại HeyGen cho đoạn này; bản ghép vẫn dùng mốc cũ')
    # ---------- luật 6: tỉ lệ hình
    def tile(s,C,dai,vip):
        T=sum(dai.values()) or 1;p={k:100*sum(dai[c['_i']] for c in C if c['loai']==k)/T for k in LOAI};r=[]
        s.tom=f"{T:.0f} giây, {len(C)} cảnh, "+', '.join(f'{t} {p[k]:.0f}%' for k,t in(('cat_giay','cắt giấy'),('so_do','sơ đồ'),('that','B-roll'),('nhan','lipsync')) if p[k])
        for c in C+[{'loai':None}]:
            if c['loai']=='cat_giay': r.append(c);continue
            if len(r)>4: s.fail(6,s.dong('plan/canh.json',r[4]['loi']),f"{len(r)} cảnh cắt giấy liên tiếp (cảnh {r[0]['_i']} đến {r[-1]['_i']}), tối đa 4",f"đổi một cảnh ở giữa thành \"that\" (B-roll xưởng)")
            r=[]
        if not vip: return
        for k,t,a,b,x,y in(('cat_giay','cắt giấy',30,52,22,60),('that','B-roll',20,42,12,52),('nhan','lipsync',18,38,12,45)):
            if not x<=p[k]<=y: s.fail(6,'plan/canh.json',f'{t} chiếm {p[k]:.0f}%, ngoài khoảng an toàn {x} đến {y}%','cân lại số cảnh; đích là khoảng 40 / 30 / 30')
            elif not a<=p[k]<=b: s.warn(6,'plan/canh.json',f'{t} chiếm {p[k]:.0f}%, nên ở {a} đến {b}%')
        if not 50<=T<=70: s.warn(6,'plan/canh.json',f'bài dài khoảng {T:.0f} giây, chuẩn kênh 55 đến 65')
        for a,b in zip(C,C[1:]):
            if a['loai']==b['loai']=='cat_giay' and (a.get('spec') or {}).get('bo_cuc') and a['spec']['bo_cuc']==(b.get('spec') or {}).get('bo_cuc'): s.warn(6,s.dong('plan/canh.json',b['loi'],'bo_cuc'),f"cảnh {a['_i']} và {b['_i']} trùng bố cục {a['spec']['bo_cuc']}",'đổi chữ cái khác')
    # ---------- luật 7: dung.json
    def dungj(s,K,nối,C):
        f='plan/dung.json'
        for k in('slug','prefix','phr','bgm'):
            if not chu(K.get(k)): s.fail(1,f'{f}:1',f'thiếu "{k}"')
        for k in('slug','prefix'):
            if chu(K.get(k)) and not re.fullmatch(r'[a-z0-9_]+',K[k]): s.fail(1,s.dong(f,k),f'"{k}" chỉ gồm chữ thường không dấu, số, gạch dưới','vd "lv_hoa_tiet_chong_nhai"')
        if not isinstance(K.get('meta'),dict): s.fail(1,f'{f}:1','thiếu "meta"','{"title":..., "channel":..., "series":...}')
        h=K.get('thumb')
        if not isinstance(h,dict) or not all(k in h for k in('canh','giay','crop','title')): s.fail(1,s.dong(f,'thumb'),'"thumb" thiếu canh, giay, crop hoặc title')
        elif not(isinstance(h['canh'],int) and 1<=h['canh']<=len(C)): s.fail(1,s.dong(f,'thumb','canh'),f"thumb.canh = {h['canh']}, bài có {len(C)} cảnh")
        elif isinstance(h['canh'],bool) or not so(h['giay']) or h['giay']<0 or not chu(h['title']): s.fail(1,s.dong(f,'thumb'),'thumb.giay phải là số giây tính từ đầu cảnh, thumb.title phải là chữ')
        elif not re.fullmatch(r'\d+:\d+:\d+:\d+',str(h['crop'])) or int(h['crop'].split(':')[0])>1080 or int(h['crop'].split(':')[1])>1920: s.fail(1,s.dong(f,'thumb','crop'),'thumb.crop phải là "rộng:cao:x:y"','vd "1080:893:0:400"')
        for k in('bgm_ss','bgm_lu','dang','lang','mbps','duoi','mo_ra','co_phu_de'):
            if k in K and not so(K[k]): s.fail(1,s.dong(f,k),f'"{k}" phải là số')
        for k,a,b in(('duoi',0,4),('mo_ra',0,4),('co_phu_de',.5,1.2)):
            if so(K.get(k)) and not a<=K[k]<=b: s.fail(1,s.dong(f,k),f'"{k}" = {K[k]}, phải từ {a} đến {b}')
        m,u=K.get('mo_ra',0),K.get('duoi',.45)
        if K.get('vip') and so(m) and so(u) and not K.get('am_giu'):
            if m<1: s.warn(7,s.dong(f,'mo_ra'),f'kết bài chưa mờ dần đủ 1 đến 2 giây (mo_ra {m})','thêm "duoi": 1.0 và "mo_ra": 1.0')
            elif m>u: s.warn(7,s.dong(f,'mo_ra'),f'"mo_ra" {m} dài hơn "duoi" {u}: hình mờ cả lúc giọng còn đọc','để mo_ra không dài hơn duoi')
        a=K.get('am_giu')
        if a is not None and not(chu(a) and (s.P/a).is_file() and (s.P/'edit-plan/plan.json').is_file()): s.fail(4,s.dong(f,'am_giu'),f'"am_giu": không có {a} hoặc edit-plan/plan.json của bản cũ trong dự án','chỉ dùng khi sửa hình của bài đã duyệt tiếng; bài mới thì bỏ dòng này')
        k=K.get('phu_de_kieu')
        if k is not None and k!='cu' and not(isinstance(k,dict) and (k.get('co') is None or so(k['co']) and .5<=k['co']<=1.2) and (k.get('dem') is None or isinstance(k['dem'],str) and re.fullmatch(r'\d+(\.\d+)?px( \d+(\.\d+)?px){0,3}',k['dem']))): s.fail(1,s.dong(f,'phu_de_kieu'),'"phu_de_kieu" sai khuôn','{"co": 0.8, "dem": "8px 16px 10px"} hoặc "cu"; bỏ dòng này để dùng mặc định')
        if K.get('phu_de') not in(None,'','tap_chi'): s.fail(1,s.dong(f,'phu_de'),f"phu_de \"{K['phu_de']}\" không có",'dùng "tap_chi" hoặc bỏ dòng này')
        tw=K.get('twist') or []
        if K.get('vip'):
            if not isinstance(tw,list) or not tw: s.fail(7,s.dong(f,'twist'),'bản VIP cần "twist"','ba cú lật, mỗi cú ghi vài chữ đầu câu, đúng nguyên văn');tw=[]
            elif len(tw)!=3: s.warn(7,s.dong(f,'twist'),f'có {len(tw)} twist, chuẩn là 3')
        for t in tw if isinstance(tw,list) else []:
            q=str(t).split();n=sum(nối[i:i+len(q)]==q for i in range(len(nối))) if q else 0
            if not n:
                g=next((' '.join(nối[i:i+len(q)]) for i in range(len(nối)) if q and cl(' '.join(nối[i:i+len(q)]))==cl(t)),None);s.fail(7,s.dong(f,'twist',t),f'twist "{t}" không có nguyên văn trong lời',f'viết đúng: "{g}"' if g else 'chép y mấy chữ đầu câu lật, kể cả dấu phẩy và chữ hoa')
            elif n>1: s.warn(7,s.dong(f,'twist',t),f'twist "{t}" xuất hiện {n} lần, bộ dựng lấy lần đầu','ghi thêm vài chữ cho rõ')
        if not isinstance(tw,list): tw=[]
        if not chu(K.get('phr')): return
        tc=K.get('phu_de')=='tap_chi';P_=[p.strip() for p in K['phr'].replace('\n','').split('|')];x=' '.join(cl(p) for p in P_).split();y=' '.join(map(cl,nối)).split();wh=s.dong(f,'phr')
        if x!=y:
            k=next((i for i in range(min(len(x),len(y))) if x[i]!=y[i]),min(len(x),len(y)));s.fail(7,wh,f"phr có {len(x)} chữ, lời có {len(y)}. Lệch từ chữ thứ {k+1}: phr \"{' '.join(x[max(0,k-3):k+4])}\" | lời \"{' '.join(y[max(0,k-3):k+4])}\"",'phr phải là nguyên lời, chỉ thêm dấu | và *')
        for p in P_:
            n=len(p.split())
            if not p: s.fail(7,wh,'phr có cụm rỗng (hai dấu | liền nhau hoặc | ở cuối)','bỏ dấu | thừa');continue
            if p.count('*')%2: s.fail(7,wh,f'cụm "{p}" lẻ dấu *','mở và đóng *từ khóa* trong cùng một cụm')
            if not (1 if tc else 2)<=n<=5: s.fail(7,wh,f'cụm "{p}" có {n} chữ','mỗi cụm 2 đến 5 chữ')
        if tc and '*' not in K['phr']: s.fail(7,wh,'phr chưa đánh dấu *từ khóa* nào','mỗi câu 2 đến 3 cụm')
        ct=K.get('cta',[0,0])
        if '*' in K['phr'] and not tc: s.warn(7,wh,'phr có dấu * nhưng "phu_de" không phải "tap_chi", từ khóa sẽ không bật vàng')
        if not(isinstance(ct,list) and len(ct)==2 and all(isinstance(v,int) and v>=0 for v in ct) and 0<=ct[0] and sum(ct)<=len(P_)): s.fail(7,s.dong(f,'cta'),f'"cta" = {ct} sai, phr có {len(P_)} cụm','[cụm bắt đầu tính từ 0, số cụm]')
    # ---------- luật 8: chữ trên hình. "nguon", "source" không còn được in nên chỉ nhắc; chữ thật sự lên hình mà là nhãn cấm thì FAIL
    def chuhinh(s,C):
        CC=cc_by();f='script/ghi_cong_anh.txt';p=s.P/f;ngoai=gon(p.read_text(encoding='utf-8-sig')) if p.exists() else '';cu=[]
        for c in C:
            w=lambda *k:s.dong('plan/canh.json',c['loi'],*k)
            for ten in('spec','lop'):
                q=c.get(ten)
                if not isinstance(q,dict): continue
                cu+=[c['_i']]*any(chu(q.get(k)) for k in('nguon','source'))
                for t in chuoi({k:v for k,v in q.items() if k not in('nguon','source')}):
                    if NHAN_CAM.search(gon(t)): s.fail(8,w(ten,t),f"cảnh {c['_i']}: nhãn không được in lên hình: \"{t}\"",'xóa nhãn này; nguồn và ghi chú để trong script/so_lieu_nguon.md')
            for a in sorted(anh(c)|{x for x in(c.get('src'),(c.get('tren') or {}).get('src')) if chu(x)}):
                tg,gp=CC.get(a.replace('\\','/').split('/')[-1],('',''))
                if gp and not(gon(tg) in ngoai and gon(gp) in ngoai): s.fail(8,w(a),f"cảnh {c['_i']}: ảnh {a} giấy phép {gp}, {f} chưa ghi công tác giả {tg}",f'thêm "{tg} ({gp})" vào {f} để dán vào mô tả lúc đăng, không in lên hình')
        if cu: s.warn(8,'plan/canh.json',f"cảnh {', '.join(map(str,cu))} còn trường \"nguon\" hoặc \"source\": bộ dựng không in lên hình nữa",'bỏ được; nguồn ghi trong script/so_lieu_nguon.md')
    def mocthat(s,C):   # giây bắt đầu từng cảnh, tính y như dung_ghep: bám mép cuối khoảng lặng gần nhất trong giọng
        g=s.P/'voice/voice.mp3';L=[];W=s.W
        if g.exists(): L=[(float(a),float(b)) for a,b in re.findall(r'silence_end: ([\d.]+) \| silence_duration: ([\d.]+)',subprocess.run(['ffmpeg','-hide_banner','-i',str(g),'-af','silencedetect=n=-38dB:d=0.15','-f','null','-'],capture_output=True,encoding='utf8',errors='replace').stderr)]
        def vao(i):
            t=W[i]['start'];k=[e for e,_ in L if -.12<e-t<.62 and e<W[min(i+1,len(W)-1)]['end']+.1];return min(k,key=lambda e:abs(e-t-.2)) if k else t
        i=0;m=[]
        for c in C: m.append(vao(i)-.07 if i else 0);i+=len(c['loi'].split())
        return m+[W[-1]['end']+s.duoi]
    def thu(s,luat,f,*a):   # dữ liệu lạ tới đâu cũng phải ra dòng [FAIL] đọc được, không văng traceback
        try: return f(*a)
        except Exception as e: s.fail(luat,'plan/',f'dữ liệu sai kiểu khiến luật {luat} không kiểm được ({type(e).__name__}: {e})','so từng trường với templates/gd02-sample/, sửa các lỗi khác trước rồi chạy lại')
    def chay(s):
        day=s.gd=='day-du';s.W=None;s.moc=None;s.tom='';D=s.doc('plan/canh.json');K=s.doc('plan/dung.json',day);s.duoi=K['duoi'] if K and so(K.get('duoi')) else .45;C=(s.thu(1,s.canh,D) or []) if D else []
        J=s.doc('plan/lip.json',day) if any(c['loai']=='nhan' for c in C) or (s.P/'plan/lip.json').exists() else None
        if not C: return s.L
        nối=s.thu(2,s.loi,C) or ' '.join(c['loi'] for c in C).split();s.thu(3,s.mocchu,C);td=D.get('toc_do',4.17)
        if s.W and len(s.W)==len(nối): s.moc=s.mocthat(C);dai={c['_i']:s.moc[k+1]-s.moc[k] for k,c in enumerate(C)}
        else:
            s.W=None;dai={}
            for c in C:
                try: dai[c['_i']]=uoc(c,td)
                except (KeyError,TypeError): dai[c['_i']]=len(c['loi'].split())/td
        if s.W and min(dai.values())<.07: s.fail(2,'work/align/words.json','có cảnh dài 0 giây theo mốc giọng','nghe lại giọng, căn nhịp lại, hoặc gộp cảnh quá ngắn')
        s.thu(4,s.tep,C,K,dai);vip=bool(K and K.get('vip'))
        if J is not None: s.thu(5,s.lip,J,C,vip)
        s.thu(6,s.tile,C,dai,vip)
        if K: s.thu(7,s.dungj,K,nối,C)
        s.thu(8,s.chuhinh,C)
        return s.L
def kiem(P,gd='day-du',im=False):
    k=Kiem(P,gd);k.chay();F=[x for x in k.L if x['muc']=='FAIL'];W=[x for x in k.L if x['muc']=='WARN']
    if (k.P/'STATE_AB.md').exists():   # bài thử A/B: máy tự đếm số vòng kiểm
        import datetime
        with (k.P/'NHAT_KY_MAY.txt').open('a',encoding='utf8') as f: f.write(f"{datetime.datetime.now():%H:%M:%S} validate[{gd}]: {len(F)} FAIL, {len(W)} WARN"+''.join(f"\n    luật {x['luat']} | {x['loi'][:160]}" for x in F)+'\n')
    if not im:
        for x in F+W: print(f"[{x['muc']}] luật {x['luat']} | {x['noi']} | {x['loi']}"+(f"\n       SỬA: {x['sua']}" if x['sua'] else ''))
        print((k.tom+'\n' if k.tom else '')+f"{'FAIL' if F else 'PASS'}: {k.P.name}, {len(F)} lỗi, {len(W)} nhắc")
    return F,W
if __name__=='__main__':
    a=sys.argv[1:]
    if not a or a[0].startswith('-'): sys.exit(__doc__)
    if not pathlib.Path(a[0]).is_dir(): sys.exit(f'[FAIL] không có thư mục dự án {a[0]}')
    gd=a[a.index('--giai-doan')+1] if '--giai-doan' in a else 'day-du';F,W=kiem(a[0],gd,'--json' in a)
    if '--json' in a: print(json.dumps(F+W,ensure_ascii=False,indent=1))
    sys.exit(1 if F else 0)
