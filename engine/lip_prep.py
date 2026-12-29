"""Cổng 3, phần làm trên máy. KHÔNG gọi API nào: gửi HeyGen là việc của AI qua HeyGen MCP.
  python -X utf8 lip_prep.py cat  <dự án> [L1 L2 L3]   đọc plan/lip.json, cắt work/lip/v_L1.mp4 + a_L1.wav, in tham số gửi HeyGen
  python -X utf8 lip_prep.py kiem <dự án> [L1 L2 L3]   sau khi có work/lip/L_L1.mp4: dải miệng 8 fps, chênh độ dài, lệch màu
plan/lip.json: {"L1":{"clip":"noi_thich-loai-da-nay","tai":0,"t":[0,3.4],"khung":[cx,cy,cao],"dem":0.15,"du":0.5,"cham":1}}
  t: đoạn giọng (giây trong voice.mp3); khung: tâm và phần chiều cao lấy của clip (0-1); dem: đệm lặng hai đầu tiếng;
  du: hình dài hơn tiếng; cham: tốc độ nguồn (từ 0,92). Lúc ghép, vip.nhan tự bù phần đệm."""
import json,sys,subprocess,pathlib,numpy as np,cv2
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));import cau_hinh as CH
KHO={c['id']:c for c in json.loads((CH.ENGINE/'kho_clip_vang.json').read_text(encoding='utf8'))['clips']}
HEYGEN=dict(mode='precision',fpsMode='cfr',enableDynamicDuration=False,keepTheSameFormat=True,enableWatermark=False)
def tim_clip(id):
    assert id in KHO,f'clip "{id}" không nằm trong 4 video lipsync được dùng: {", ".join(KHO)}'
    return CH.LIP/'chuan-duy-nhat'/KHO[id]['file']   # chỉ thư mục này, không tìm chỗ khác
def run(a): r=subprocess.run(a,capture_output=True);assert r.returncode==0,r.stderr.decode('utf8','replace')[-900:];return r.stdout
def dai(f,s='v:0'): return float(run(['ffprobe','-v','error','-select_streams',s,'-show_entries','stream=duration','-of','csv=p=0',str(f)]).split()[0].rstrip(b','))
def can(q):   # số giây clip nguồn cần có cho đoạn này
    L=round((q['t'][1]-q['t'][0])*30)/30;dem=q.get('dem',.15);return round((L+2*dem+q.get('du',.5))*30)/30*q.get('cham',1)
def cat(P,ten):
    O=P/'work/lip';O.mkdir(parents=True,exist_ok=True);J=json.loads((P/'plan/lip.json').read_text(encoding='utf8'));J={k:v for k,v in J.items() if not ten or k in ten}
    def lam(x):
        n,q=x;f=tim_clip(q['clip']);c=KHO[q['clip']];a,b=q['t'];L=round((b-a)*30)/30;cx,cy,ch=q['khung'];dem=q.get('dem',.15);du=q.get('du',.5);v=q.get('cham',1);LA=L+2*dem;NV=round((LA+du)*30);LV=NV/30
        assert q['tai']+LV*v<=c['dur']+.05,f"{n}: clip {q['clip']} dài {c['dur']}s, cần tới {q['tai']+LV*v:.2f}s. Rút ngắn t, giảm du hoặc đổi clip cùng bộ"
        xo=c['xoay']+',' if c['xoay'] else '';cham=f'setpts=PTS/{v},' if v!=1 else '';noi=',minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1' if v!=1 else ''
        W,H=(2160,3840) if c['w']>=2160 or c['h']>=3840 else (1080,1920);h=round(H*ch/2)*2;w=round(h*9/16/2)*2;x0=round(min(max(0,cx*W-w/2),W-w));y0=round(min(max(0,cy*H-h/2),H-h))
        run(['ffmpeg','-v','error','-y','-ss',str(q['tai']),'-i',str(f),'-vf',f"{xo}{cham}{'' if noi else 'fps=30,'}crop={w}:{h}:{x0}:{y0},scale=1080:1920:flags=lanczos,setsar=1{noi},tpad=stop_mode=clone:stop=12",'-t',f'{LV:.3f}','-frames:v',str(NV),*(['-af',f'atempo={v}'] if v!=1 else []),'-c:v','libx264','-preset','fast','-crf','14','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-ac','2',str(O/f'v_{n}.mp4')])
        run(['ffmpeg','-v','error','-y','-ss',str(a),'-t',f'{L:.3f}','-i',str(P/'voice/voice.mp3'),'-af',f'adelay={round(dem*1000)}:all=1,apad=whole_dur={LA:.3f}','-ar','48000','-ac','1','-c:a','pcm_s16le',str(O/f'a_{n}.wav')])
        I=[]
        for u in np.linspace(.03,.96,7): I.append(cv2.imdecode(np.frombuffer(run(['ffmpeg','-v','error','-ss',f'{LV*u:.2f}','-i',str(O/f'v_{n}.mp4'),'-frames:v','1','-vf','scale=216:384','-f','image2pipe','-c:v','mjpeg','-']),np.uint8),1))
        r=np.hstack(I);cv2.putText(r,f"{n} {q['clip']}@{q['tai']} {L:.2f}s",(4,20),0,.6,(0,255,0),2);return n,{**q,'dem':dem,'du':du,'do_dai':round(L,3),'file_nguon':f.name,'heygen':HEYGEN},r
    with ThreadPoolExecutor(3) as e: R=list(e.map(lam,J.items()))
    m=O/'manifest.json';M=json.loads(m.read_text(encoding='utf8')) if m.exists() else {}
    for n,q,_ in R: M[n]={**M.get(n,{}),**q}
    m.write_text(json.dumps(M,ensure_ascii=False,indent=1),encoding='utf8');cv2.imwrite(str(O/'xem_nguon.jpg'),np.vstack([r for *_,r in R]),[1,85])
    print('Đã cắt',len(R),'cặp. MỞ work/lip/xem_nguon.jpg xem mặt trước khi gửi.\n\n| Đoạn | video gửi | audio gửi | dài tiếng | lưu kết quả về |\n|---|---|---|---|---|')
    for n,q,_ in R: print(f"| {n} | work/lip/v_{n}.mp4 | work/lip/a_{n}.wav | {q['do_dai']+2*q['dem']:.2f}s | work/lip/L_{n}.mp4 |")
    print('\nHeyGen MCP: create_asset_upload_batch → PUT từng file → complete_asset_batch → create_lipsync từng đoạn với tham số:\n '+json.dumps(HEYGEN)+'\n → get_lipsync tới khi xong → tải về đúng tên L_<đoạn>.mp4. Đặt tên file, title chung chung (clip1, audio1).\n Báo "Video asset not found" ngay sau complete: chờ vài giây gửi lại, không tải lên lại. Mỗi lần gọi đều tốn credit.')
def doc(f):
    c=cv2.VideoCapture(str(f));F=[]
    while True:
        ok,im=c.read()
        if not ok: return F
        F.append(im if im.shape[:2]==(1920,1080) else cv2.resize(im,(1080,1920),interpolation=cv2.INTER_AREA))
def tim_mieng(L,V):
    """HeyGen chỉ vẽ lại vùng quanh miệng, nên chỗ khác clip gốc nhiều nhất (trừ phần lệch màu chung) là miệng"""
    n=min(len(L),len(V));S=np.zeros((240,135),np.float32)
    for k in np.linspace(0,n-1,min(n,24)).astype(int):
        a,b=[cv2.GaussianBlur(cv2.resize(x[k],(135,240),interpolation=cv2.INTER_AREA).astype(np.float32),(0,0),1) for x in(L,V)];d=np.abs((a-a.mean((0,1)))-(b-b.mean((0,1)))).sum(2);S+=d
    S[:36]=0;S[180:]=0;S=cv2.GaussianBlur(S,(0,0),4);_,mx,_,(x,y)=cv2.minMaxLoc(S);return x*8+4,y*8+4,mx/max(1e-6,float(np.median(S)))
def kiem(P,ten):
    from PIL import Image,ImageDraw,ImageFont
    O=P/'work/lip';M=json.loads((O/'manifest.json').read_text(encoding='utf8'));f=P/'work/align/words.json';W=json.loads(f.read_text(encoding='utf8')) if f.exists() else [];W=W if isinstance(W,list) else W.get('words',[]);loi=0
    for n in ten or [k for k in json.loads((P/'plan/lip.json').read_text(encoding='utf8'))]:
        q=M.get(n);fl=O/f'L_{n}.mp4'
        if not q or not fl.exists(): print(f"[FAIL] {n}: chưa có {'manifest (chạy lip-prep)' if not q else fl.name+' (tải kết quả HeyGen về đúng tên này)'}");loi+=1;continue
        L,V=doc(fl),doc(O/f'v_{n}.mp4');da=dai(O/f'a_{n}.wav','a:0');dl=len(L)/30;can_=q['do_dai']+2*q.get('dem',0);E=[]
        if dl<can_-.07: E.append(f'video trả về {dl:.2f}s ngắn hơn tiếng {can_:.2f}s')
        if abs(da-can_)>.05: E.append(f'tiếng gửi {da:.2f}s khác manifest {can_:.2f}s: đã cắt lại sau khi gửi?')
        k=min(len(L),len(V));I=np.linspace(0,k-1,12).astype(int);mau=float(np.mean([np.abs(cv2.resize(L[i],(68,120),interpolation=3).astype(np.float32)-cv2.resize(V[i],(68,120),interpolation=3)).mean() for i in I]))
        if mau>25: E.append(f'khung hình khác clip gốc quá nhiều ({mau:.0f}): tải nhầm file?')
        x,y,ro=tim_mieng(L,V);w,h=400,300;x0=int(min(max(0,x-w/2),1080-w));y0=int(min(max(0,y-h/2-20),1920-h));t0=q['t'][0]-q.get('dem',0);ft=ImageFont.truetype(CH.font_he(True),22);B=[]
        for i in range(int(min(dl,can_)*8+1e-6)):
            j=min(round(i*30/8),len(L)-1);t=t0+j/30;c=next((str(w_.get('word') or w_.get('text')) for w_ in W if w_['start']-.02<=t<w_['end']+.02),'-')
            im=Image.fromarray(cv2.resize(L[j][y0:y0+h,x0:x0+w],(280,210),interpolation=cv2.INTER_AREA)[:,:,::-1].copy());d=ImageDraw.Draw(im);moi=c.lower()[:1] in 'mbp' and c!='-';d.text((6,3),f'{j/30:.2f} {c}',font=ft,fill=(255,120,90) if moi else (255,235,0),stroke_width=2,stroke_fill=(0,0,0));B.append(np.array(im)[:,:,::-1])
        while len(B)%8: B.append(B[0]*0)
        o=O/f'{n}_mieng_8fps.jpg';cv2.imwrite(str(o),np.vstack([np.hstack(B[i:i+8]) for i in range(0,len(B),8)]),[1,88])
        print(f"[{'FAIL' if E else 'PASS'}] {n}: hình {dl:.2f}s, tiếng {da:.2f}s, dư {dl-da:+.2f}s; lệch màu {mau:.1f}/255 ({'lúc ghép tự khớp về màu gốc' if mau>1.5 else 'không đáng kể'}); dải miệng {o.name}"+(' | vùng miệng dò chưa chắc, xem lại ảnh' if ro<3 else ''));[print('       ',e) for e in E];loi+=bool(E)
    print('\nMáy chỉ kiểm được độ dài và màu. PHẢI MỞ từng ảnh L*_mieng_8fps.jpg: chữ đỏ (m, b, p) môi phải khép; miệng không đứng yên khi đang có chữ; răng, cằm không méo. Rồi nghe cả clip. Sai thì gọi lại HeyGen, không ghép tạm.');return loi
if __name__=='__main__':
    if len(sys.argv)<3 or sys.argv[1] not in('cat','kiem'): sys.exit(__doc__)
    P=pathlib.Path(sys.argv[2]).resolve();sys.exit(1 if (cat if sys.argv[1]=='cat' else kiem)(P,sys.argv[3:]) else 0)
