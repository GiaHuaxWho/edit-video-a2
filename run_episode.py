"""Một lệnh điều phối cả tập, mỗi lần một bước, tự ghi STATE_SAN_XUAT.md.
  python -X utf8 run_episode.py <dự án> --step validate|preview-board|voice|lip-prep|lip-check|render|final
Cờ thêm:
  --da-duyet       bắt buộc cho voice và final: chủ kênh ĐÃ gật (lời thoại, hoặc bản xem trước). AI không tự cho là đã duyệt.
  --chi-can-nhip   bước voice: giữ voice.mp3 đang có, chỉ chạy lại căn chữ
  --lam-lai        bước voice: thu lại, giọng cũ được giữ thành voice_cu_<giờ>.mp3
Thoát 0 là được đi tiếp. Khác 0 là dừng, đọc dòng [FAIL] và sửa."""
import argparse,datetime,json,os,pathlib,re,shutil,subprocess,sys
KIT=pathlib.Path(__file__).resolve().parent;EN=KIT/'engine';sys.path[:0]=[str(KIT),str(EN)]
import cau_hinh as CH
BUOC=['validate','preview-board','voice','lip-prep','lip-check','render','final']
PY=[sys.executable,'-X','utf8'];now=lambda f='%Y-%m-%d %H:%M':datetime.datetime.now().strftime(f)
def dung(msg): print('[FAIL]',msg);sys.exit(1)
def goi(cmd,cwd=None,bat=False):
    cmd=[str(x) for x in cmd];cmd[0]=shutil.which(cmd[0]) or cmd[0]
    try: r=subprocess.run(cmd,cwd=cwd,stdout=subprocess.PIPE if bat else None,stderr=subprocess.STDOUT if bat else None,encoding='utf8',errors='replace')
    except OSError as e: dung(f'không chạy được {cmd[0]}: {e.strerror}. Kiểm kit.config.json, chạy setup_check.py')
    if bat and r.stdout: print(r.stdout.rstrip()[-3000:])
    return r.returncode
def lenh(khoa,**thay):   # điền {text}, {out}... vào lệnh khai trong config
    c=CH.CFG.get(khoa)
    if not c: return None
    if isinstance(c,str): dung(f'"{khoa}" trong kit.config.json phải là mảng ["lệnh","đối số",...]')
    for a,b in thay.items(): c=[str(x).replace('{'+a+'}',str(b)) for x in c]
    return c
# ---------- sổ trạng thái
def ma_bai(P): return P.name.split('-')[0]
def state_file(P):
    if (P/'STATE_AB.md').exists(): return P/'STATE_AB.md'   # bài thử A/B: sổ riêng trong thư mục dự án
    return pathlib.Path(CH.CFG['state_file']) if CH.CFG.get('state_file') else P.parent/'STATE_SAN_XUAT.md'
def cot(l): return [x.strip() for x in l.strip().strip('|').split('|')]
def ghi_state(P,trang_thai,cong,tiep,nhat_ky):
    """Đổi đúng dòng của tập này trong bảng, các dòng khác giữ nguyên; thêm một dòng nhật ký ở cuối file."""
    f=state_file(P);ma=ma_bai(P)
    if not f.exists(): shutil.copy2(KIT/'templates/STATE_TEMPLATE.md',f);print('Tạo sổ mới',f)
    L=f.read_text(encoding='utf8').rstrip().split('\n');dau=None;hang=None
    for i,l in enumerate(L):
        if not l.startswith('|'): continue
        c=cot(l)
        if 'Mã bài' in c and dau is None: dau=i
        if len(c)>=7 and re.sub(r'[*`\s]','',c[1])==ma: hang=i
    if hang is None:
        if dau is None: L+=['','| Thứ tự | Mã bài | Chủ đề | Trạng thái | Cổng hiện tại | Phần ĐÃ CHỐT (Khóa) | Phần CÒN VƯỚNG / Việc tiếp theo |','|---|---|---|---|---|---|---|'];dau=len(L)-2
        k=dau+2
        while k<len(L) and L[k].startswith('|'): k+=1
        try: ten=json.loads((P/'plan/canh.json').read_text(encoding='utf-8-sig')).get('ten',P.name)
        except (OSError,ValueError): ten=P.name
        L.insert(k,f"| #{k-dau-1} | **`{ma}`** | {str(ten).replace('|','/')} | | | | |");hang=k
    c=cot(L[hang]);c[3]=f'`{trang_thai}`';c[4]=f'**{cong}**';c[6]=tiep.replace('|','/');L[hang]='| '+' | '.join(c)+' |'
    L=[re.sub(r'(> - \*\*Cập nhật lần cuối:\*\*).*',rf'\1 `{now()}` (run_episode.py).',l) for l in L]
    L.append(f'- `{now()}` — `{ma}`: {nhat_ky}');tam=f.with_suffix('.tmp');tam.write_text('\n'.join(L)+'\n',encoding='utf8');os.replace(tam,f);print('Đã ghi',f.name,'→',trang_thai)
def nhac_tap_khac(P):
    f=state_file(P)
    if not f.exists(): return
    for l in f.read_text(encoding='utf8').splitlines():
        c=cot(l) if l.startswith('|') else []
        if len(c)>=7 and re.sub(r'[*`\s]','',c[1])!=ma_bai(P) and re.match(r'`(DANG_LAM|CHO_DUYET)',c[3]): print(f'[WARN] tập {c[1]} đang {c[3]}. Quy tắc là làm từng tập một.')
# ---------- các bước
def kiem_plan(P,gd='day-du'):
    import validate_plan as VP
    F,_=VP.kiem(P,gd)
    if F: dung(f'plan còn {len(F)} lỗi ở trên, sửa hết rồi chạy lại bước này')
def file_loi(P): return next((f for f in (P/'voice/loi_thoai_chot.txt',P/'script/loi_thoai_nhap.txt',P/'loi_thoai_nhap.txt') if f.exists()),None)
def gate2(P):
    c=lenh('gate2_cmd',text=file_loi(P),kenh=CH.CFG.get('kenh',''))
    if not c: print('[WARN] chưa khai gate2_cmd: bỏ qua kiểm lời thoại bằng máy, AI phải tự soát lời');return
    if goi(c,bat=True): dung('gate2 không đạt, sửa lời thoại (nhớ sửa cả canh.json và phr)')
def vqc(P,v):
    c=lenh('vqc_cmd',video=v)
    if not c: print('[WARN] chưa khai vqc_cmd: chưa có máy kiểm kỹ thuật, AI phải tự xem hết video');return 'chưa kiểm vqc'
    if goi(c,bat=True): dung(f'vqc không đạt, KHÔNG gửi chủ kênh. Video để ở {v}')
    return 'vqc PASS'
def co_giong(P):
    if not (P/'voice/voice.mp3').exists() or not (P/'work/align/words.json').exists(): dung('chưa có voice/voice.mp3 hoặc work/align/words.json: chạy --step voice trước')
def validate(P,a):
    gd='day-du' if (P/'voice/voice.mp3').exists() else 'bang';kiem_plan(P,gd);gate2(P);nhac_tap_khac(P)
    ghi_state(P,'DANG_LAM','Cổng 1 (kịch bản)' if gd=='bang' else 'Cổng 3 (đã có giọng)','Chạy --step '+('preview-board' if gd=='bang' else 'lip-prep'),'validate PASS')
def preview_board(P,a):
    kiem_plan(P,'bang');gate2(P)
    if goi(PY+[EN/'bang_canh.py',P]): dung('bang_canh.py lỗi, xem dòng trên')
    print('MỞ XEM:',P/'script/bang_phan_canh.jpg');ghi_state(P,'CHO_DUYET_LOI_VA_BANG','Cổng 1 (chờ duyệt lời)','Chủ kênh duyệt lời thoại và script/bang_phan_canh.jpg, rồi --step voice --da-duyet','xuất bảng phân cảnh, dừng chờ duyệt lời')
def voice(P,a):
    V=P/'voice';V.mkdir(exist_ok=True);mp3=V/'voice.mp3';chot=V/'loi_thoai_chot.txt';doc=V/'loi_doc_gensuite.txt'
    if not a.chi_can_nhip and not a.da_duyet: dung('thu giọng chỉ sau khi chủ kênh duyệt lời. Đã gật thật thì thêm --da-duyet')
    kiem_plan(P,'bang')
    if not chot.exists(): shutil.copy2(P/'script/loi_thoai_nhap.txt',chot)
    if a.lam_lai and mp3.exists() and not a.chi_can_nhip: mp3.rename(V/f'voice_cu_{now("%m%d%H%M%S")}.mp3')
    if mp3.exists(): print('Đã có voice.mp3, không thu lại (tránh tốn credit). Muốn thu lại: --lam-lai')
    elif a.chi_can_nhip: dung('chưa có voice/voice.mp3')
    else:
        c=lenh('voice_cmd',voice_id=CH.CFG.get('voice_id',''),text=(doc if doc.exists() else chot).resolve(),out=mp3.resolve(),speed=CH.CFG.get('voice_speed',1.1))
        if not c: dung(f'chưa khai voice_cmd. Thu giọng ở máy khác, đặt file vào {mp3} rồi chạy lại --step voice --chi-can-nhip')
        if goi(c,cwd=CH.CFG.get('voice_cwd') or None): dung('lệnh thu giọng lỗi. Xem voice.mp3.job.json: job cũ có thể vẫn chạy, đừng tạo job mới ngay')
        if not mp3.exists() or mp3.stat().st_size<10000: dung('lệnh thu giọng chạy xong nhưng không có voice.mp3 hợp lệ')
    (P/'work/align').mkdir(parents=True,exist_ok=True);w=P/'work/align/words.json'
    if goi([CH.CFG.get('whisper_python') or sys.executable,'-X','utf8',EN/'align.py',mp3,doc if doc.exists() else chot,w]): dung('căn chữ lỗi (cần faster-whisper)')
    n,m=len(json.loads(w.read_text(encoding='utf8'))),len(chot.read_text(encoding='utf8').split())
    if n!=m: dung(f'căn được {n} chữ, lời có {m}: loi_doc_gensuite.txt phải cùng số chữ với loi_thoai_chot.txt')
    print('NGHE HẾT voice.mp3: tên nước ngoài, dấu hỏi ngã, khoảng lặng 0,25 đến 0,35 giây trước 3 cú twist. Đạt thì điền "t" trong plan/lip.json theo work/align/words.json.')
    ghi_state(P,'DANG_LAM','Cổng 2 (giọng đọc)','Nghe soát giọng, điền plan/lip.json, rồi --step lip-prep','có giọng và mốc từng chữ')
def lip_prep(P,a):
    co_giong(P);kiem_plan(P)
    if goi(PY+[EN/'lip_prep.py','cat',P]): dung('cắt clip nguồn lỗi, xem dòng trên')
    ghi_state(P,'DANG_LAM','Cổng 3 (lipsync)','Gửi HeyGen MCP từng đoạn, lưu work/lip/L_L1..L3.mp4, rồi --step lip-check','cắt xong cặp hình và tiếng gửi HeyGen')
def lip_check(P,a):
    if goi(PY+[EN/'lip_prep.py','kiem',P]): dung('lipsync chưa đạt: gọi lại HeyGen hoặc đổi clip cùng bộ, không ghép tạm')
    ghi_state(P,'DANG_LAM','Cổng 3 (soi miệng)','AI mở từng work/lip/L*_mieng_8fps.jpg và nghe clip; đạt hết mới --step render','máy kiểm lipsync PASS, chờ soi mắt')
def _lip_du(P):
    J=json.loads((P/'plan/lip.json').read_text(encoding='utf-8-sig')) if (P/'plan/lip.json').exists() else {};O=P/'work/lip'
    for n,q in J.items():
        if not (O/f'L_{n}.mp4').exists(): dung(f'thiếu work/lip/L_{n}.mp4 (kết quả HeyGen). Không ghép bằng clip gốc.')
        m=json.loads((O/'manifest.json').read_text(encoding='utf8')).get(n,{}) if (O/'manifest.json').exists() else {}
        if any(m.get(k)!=q.get(k) for k in('clip','tai','t','khung')): dung(f'{n}: lip.json đã đổi sau khi cắt. Chạy lại lip-prep rồi gọi lại HeyGen cho đoạn này')
def render(P,a):
    co_giong(P);kiem_plan(P);_lip_du(P)
    if goi(PY+[EN/'dung_ghep.py',P,'--xem']): dung('dung_ghep.py lỗi, xem dòng trên')
    v=P/'work/xem_truoc.mp4';q=vqc(P,v);ten=json.loads((P/'plan/canh.json').read_text(encoding='utf-8-sig'))['ten']
    if goi(PY+[EN/'bang_canh_that.py',P,v,P/'script/bang_phan_canh_that.jpg',ten]): dung('bang_canh_that.py lỗi')
    print('TỰ SOI TRƯỚC KHI GỬI:',v,'| qc/canh_*.jpg | script/bang_phan_canh_that.jpg');ghi_state(P,'CHO_DUYET_XEM_TRUOC','Cổng 5 (chờ duyệt xem trước)','Chủ kênh duyệt work/xem_truoc.mp4, rồi --step final --da-duyet',f'dựng bản xem trước, {q}')
def final(P,a):
    v=P/'work/xem_truoc.mp4'
    if not a.da_duyet: dung('chỉ xuất final sau khi chủ kênh duyệt bản xem trước. Đã gật thật thì thêm --da-duyet')
    if not v.exists(): dung('chưa có work/xem_truoc.mp4: chạy --step render và gửi chủ kênh duyệt trước')
    moi=[f for f in [P/'plan/canh.json',P/'plan/dung.json',P/'plan/lip.json',P/'voice/voice.mp3',*(P/'work/lip').glob('L_*.mp4')] if f.exists() and f.stat().st_mtime>v.stat().st_mtime]
    if moi: dung('đã sửa sau bản xem trước: '+', '.join(f.name for f in moi)+'. Chạy lại --step render cho chủ kênh xem bản mới')
    kiem_plan(P);_lip_du(P);K=json.loads((P/'plan/dung.json').read_text(encoding='utf-8-sig'));o=P/f"final_{K['prefix']}_{K['slug']}.mp4";t=P/f"thumbnail_{K['prefix']}_{K['slug']}.png"
    for f in(o,t):   # giữ bản cũ, không ghi đè
        if f.exists(): d=P/'work/ban_cu';d.mkdir(parents=True,exist_ok=True);f.rename(d/f'{f.stem}_{now("%m%d%H%M%S")}{f.suffix}')
    if goi(PY+[EN/'dung_ghep.py',P]) or not o.exists() or not t.exists(): dung('xuất final lỗi, xem dòng trên')
    q=vqc(P,o);print('FINAL:',o,'\nBÌA:',t);ghi_state(P,'FINAL_DUYET','Cổng 6 (xong)',f'{o.name} và {t.name}. Chưa đăng, chờ chủ kênh bảo','xuất final và ảnh bìa, '+q)
def ghi_buoc(P,buoc,kq):   # chỉ bài thử A/B: máy tự ghi giờ và kết quả từng bước để so công bằng
    if (P/'STATE_AB.md').exists():
        with (P/'NHAT_KY_MAY.txt').open('a',encoding='utf8') as f: f.write(f'{now("%H:%M:%S")} step {buoc}: {kq}\n')
def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);p.add_argument('du_an');p.add_argument('--step',required=True,choices=BUOC)
    for c in('--da-duyet','--chi-can-nhip','--lam-lai'): p.add_argument(c,action='store_true')
    a=p.parse_args();P=pathlib.Path(a.du_an).resolve()
    if not (P/'plan').is_dir(): dung(f'{P} không phải thư mục dự án (thiếu plan/). Chép khuôn từ templates/gd02-sample')
    ghi_buoc(P,a.step,'bắt đầu')
    try: globals()[a.step.replace('-','_')](P,a)
    except BaseException as e: ghi_buoc(P,a.step,'DỪNG' if isinstance(e,SystemExit) else f'VĂNG {type(e).__name__}: {e}');raise
    ghi_buoc(P,a.step,'PASS');print(f'[PASS] {a.step}: {P.name}')
if __name__=='__main__': main()
