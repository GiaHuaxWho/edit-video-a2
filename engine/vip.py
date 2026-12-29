"""Phần thêm cho dung_ghep.py khi plan/dung.json có "vip": cảnh chị Nhạn nhép miệng (loai 'nhan'), khung chia đôi, lớp dán trong suốt, tiếng động và nhạc có dâng.
canh.json: {"loai":"nhan","lip":"L1","che":130,"z":[1.0,1.05],"tam":[0.5,0.45]}            toàn khung
           {"loai":"nhan","lip":"L3a","y0":330,"tren":{"src":..,"tai":..,"tam":0.4}}          chia đôi: trên 0-CHIA, dưới chị Nhạn lấy từ dòng y0 của clip
Lớp dán: "lop": {tieu_de, vat, manh, nguon} như một cảnh cắt giấy nhưng không có nền; cảnh 'that' cũng dùng được.
Clip nhép miệng: work/lip/L_<ten>.mp4; chưa có thì lấy v_<ten>.mp4 (clip gốc) và in cảnh báo. che = dòng y mà phía trên bị làm mờ tối (kệ có dáng túi nhạy cảm)."""
import json,subprocess,pathlib,numpy as np,cv2
import cau_hinh as CH
from encoder import auto_encoder
CHIA=720;SR=48000
PHIM="eq=contrast=1.09:saturation=.80:brightness=-.030:gamma=.96,huesaturation=saturation=-.45:colors=c+b+g:strength=1,colorbalance=rs=.035:bs=-.045:rm=.03:bm=-.04:rh=.02:bh=-.03,vignette=PI/4.8"
PHIM_NHAN="eq=contrast=1.05:saturation=.93:gamma=.98,colorbalance=rs=.015:bs=-.025:rm=.01:bm=-.02,vignette=PI/6"
def che(im,y):
    h=int(y+30);t=im[:h].astype(np.float32);b=cv2.GaussianBlur(cv2.resize(t,(108,max(4,h//10)),interpolation=cv2.INTER_AREA),(0,0),11);b=cv2.resize(b,(im.shape[1],h),interpolation=cv2.INTER_CUBIC)*.62
    a=np.clip((y-np.arange(h))/24,0,1)[:,None,None].astype(np.float32);o=im.copy();o[:h]=np.clip(t*(1-a)+b*a,0,255).astype(np.uint8);return o
def _nv(o): return ['-an',*auto_encoder('trung_gian',qp=14),o]
def _khop_mau(F,goc,ten):
    """HeyGen có lúc trả về lệch màu hoặc nhảy tông giữa clip: kéo từng khung về đúng màu clip gốc (hệ số tuyến tính 3x3, khớp trên toàn khung thu nhỏ, bỏ điểm khác nhiều như vùng miệng)"""
    cap=cv2.VideoCapture(str(goc));O=[];lech=[]
    for im in F:
        ok,g=cap.read()
        if not ok: O.append(im);continue
        x=cv2.resize(im,(68,120),interpolation=cv2.INTER_AREA).reshape(-1,3).astype(np.float64);y=cv2.resize(g,(68,120),interpolation=cv2.INTER_AREA).reshape(-1,3).astype(np.float64);X=np.c_[x,np.ones(len(x))];w=np.ones(len(x),bool)
        for _ in range(3): B=np.linalg.lstsq(X[w],y[w],rcond=None)[0];e=np.abs(X@B-y).sum(1);w=e<np.percentile(e,85)
        lech.append(np.abs(x[w]-y[w]).mean());O.append(cv2.transform(im,B.T.astype(np.float32)))
    print('khớp màu',ten,'lệch trước',round(float(np.mean(lech)),1),'max',round(float(max(lech)),1));return O
def nhan(P,c,o):
    """ghi cảnh chị Nhạn đúng c['n'] khung, khớp giọng theo mốc cắt trong work/lip/manifest.json"""
    M=json.loads((P/'work/lip/manifest.json').read_text(encoding='utf8'))[c['lip']];f=P/f"work/lip/L_{c['lip']}.mp4"
    if not f.exists(): f=P/f"work/lip/v_{c['lip']}.mp4";print('CHƯA CÓ LIPSYNC, dùng clip gốc:',c['lip'])
    cap=cv2.VideoCapture(str(f));F=[]
    while True:
        ok,im=cap.read()
        if not ok: break
        F.append(im if im.shape[:2]==(1920,1080) else cv2.resize(im,(1080,1920),interpolation=cv2.INTER_AREA))
    if f.name[0]=='L': F=_khop_mau(F,P/f"work/lip/v_{c['lip']}.mp4",c['lip'])
    s=c['f0']-round((M['t'][0]-M.get('dem',0))*30);assert s>=-1 and s+c['n']<=len(F)+15,(c['lip'],s,c['n'],len(F))
    T=None
    if c.get('tren'):
        q=c['tren'];g=CH.duong(q['src']);tm=str(o)+'_tren.mp4';ig=g.suffix.lower() in('.jpg','.png');subprocess.run(['ffmpeg','-v','error','-y',*(['-loop','1','-framerate','30'] if ig else ['-ss',str(q['tai'])]),'-i',str(g),'-vf',f"fps=30,scale=1080:{CHIA+40}:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:{CHIA+40}:(iw-ow)/2:(ih-oh)*{q.get('tam',.5)},{'colorchannelmixer=.42:.40:.10:0:.34:.34:.08:0:.24:.25:.06' if ig else PHIM_NHAN}",'-frames:v',str(c['n']),'-c:v','libx264','-crf','14','-preset','fast','-an',tm],check=True);tc=cv2.VideoCapture(tm);T=[]
        while True:
            ok,im=tc.read()
            if not ok: break
            T.append(im)
        assert len(T)==c['n'],(len(T),c['n'])
    # hai lần ghi: màu phim áp riêng cho phần chị Nhạn
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-r','30','-i','-','-vf',PHIM_NHAN+',format=yuv420p',*_nv(str(o))],stdin=subprocess.PIPE);z0,z1=c.get('z',[1.0,1.045]);tx,ty=c.get('tam',[.5,.42])
    for k in range(c['n']):
        im=F[min(max(0,s+k),len(F)-1)]
        if c.get('che'): im=che(im,c['che'])
        if c.get('dy'): im=np.vstack([np.repeat(im[:1],c['dy'],0),im[:-c['dy']]])  # hạ hình xuống khi tiêu đề chạm tóc; phần hở nằm trong vùng kệ đã mờ
        z=z0+(z1-z0)*k/max(1,c['n']-1)
        if c.get('y0') is not None:
            h=1920-CHIA+20;im=im[c['y0']:c['y0']+h] if c['y0']+h<=1920 else im[1920-h:];A=np.float32([[z,0,(1-z)*540],[0,z,(1-z)*h*.35]]);b=cv2.warpAffine(im,A,(1080,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE);u=np.zeros((1920,1080,3),np.uint8);u[1920-h:]=b
            if T is not None: u[:CHIA+10]=T[k][:CHIA+10]
            im=u
        elif abs(z-1)>1e-4: im=cv2.warpAffine(im,np.float32([[z,0,(1-z)*tx*1080],[0,z,(1-z)*ty*1920]]),(1080,1920),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        p.stdin.write(im.tobytes())
    p.stdin.close();assert p.wait()==0
def tieng(SF,CAT,C,moc_twist,dur):
    """mảng 48k stereo: giấy khi vào cảnh cắt giấy, mộc dập, tiếng khóa búa chỉ ở cảnh xưởng (c['tieng']=[[id,giây trong cảnh,dB]]), sub-boom ở cú twist"""
    A=np.zeros((int((dur+4)*SR),2),np.float32);L=[];CA={}
    def lay(q,af=None):
        if (q,af) not in CA:
            f=next(SF.glob(f'*_{q}_*.mp3'));b=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(f),*(['-af',af] if af else []),'-f','f32le','-ac','2','-ar',str(SR),'-']),np.float32).reshape(-1,2);CA[q,af]=b/max(1e-6,abs(b).max())
        return CA[q,af]
    def dat(q,t,db,neo='peak_s',dai=None,af=None,ten=''):
        b=lay(q,af);b=b[:int(dai*SR)] if dai else b;n=min(len(b),int(.12*SR));b=b.copy();b[-n:]*=np.linspace(1,0,n)[:,None]
        s=int((t-CAT[q].get(neo,0))*SR);o=max(0,-s);s=max(0,s);m=min(len(b)-o,len(A)-s)
        if m>0: A[s:s+m]+=b[o:o+m]*10**(db/20);L.append((round(t,2),ten,q,db))
    giay=[1530,1105,2380,2384];i=0
    for c in C:
        if c['loai']=='cat_giay' or c.get('y0') is not None: dat(giay[i%4],c['t0']+.04,-23,ten='giấy');i+=1
        S=c.get('spec2') or c.get('lop2') or {};cu=-9
        for v in sorted((v for v in S.get('vat',[]) if (v.get('vao') or -1)>=0),key=lambda v:v['vao']):
            t=c['t0']+v['vao']
            if v['loai'] in('dau','moc','sap'): dat(2182,t+.16,-20 if v['loai']=='sap' else -16 if c['loai']=='cat_giay' else -19,ten='mộc');dat(2384,t+.19,-27,ten='giấy');cu=t
            elif t-cu>.6 and v['vao']>.3 and v['loai']!='mua': dat([2384,2380,1530][i%3],t+.08,-29,ten='giấy');i+=1;cu=t
        for q,dt,db in c.get('tieng',[]): dat(q,c['t0']+dt,db,ten='xưởng')
    for t in moc_twist: dat(1143,t-.10,-9,dai=3.2,af='lowpass=f=115:p=2,lowpass=f=160',ten='sub-boom')
    return A,L
def nhac_dang(bgm,ss,d,C,tw,len=3,lang=2):
    """nhạc có dâng: lắng 2 dB dưới chị Nhạn, hụt trước cú twist 0,35 s rồi dâng 3 dB trong 4 s"""
    b=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-ss',str(ss),'-stream_loop','-1','-i',str(bgm),'-t',str(d),'-f','f32le','-ac','2','-ar',str(SR),'-']),np.float32).reshape(-1,2).copy();t=np.arange(b.shape[0])/SR;g=np.zeros(b.shape[0])
    for c in C:
        if c['loai']=='nhan' and c['t0']>5: g-=lang*np.clip(np.minimum((t-c['t0']+.3)/.4,(c['t0']+c['dai_that']+.2-t)/.4),0,1)
    for x in tw: g-=9*np.clip(np.minimum((t-(x-.55))/.12,(x-.08-t)/.08),0,1);g+=len*np.clip(np.minimum((t-x)/.25,(x+4.5-t)/2.5),0,1)
    g=np.maximum(g,-11);return (b*10**(g/20)[:,None]).astype(np.float32)
