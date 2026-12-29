"""Xóa micro cài áo trong clip lipsync: bám micro từng khung, vá bằng nền hai bên + vân da kế bên. xoa_mic.py vao.mp4 ra.mp4 x y w h [--thu anh.jpg]"""
import cv2,sys,numpy as np,subprocess
vao,ra=sys.argv[1:3];X,Y,W,H=map(int,sys.argv[3:7]);thu=sys.argv[sys.argv.index('--thu')+1] if '--thu' in sys.argv else None
c=cv2.VideoCapture(vao);fps=c.get(5);F=[]
while 1:
    k,f=c.read()
    if not k:break
    F.append(f)
G=[cv2.cvtColor(f,6) for f in F];ox,oy,tw,th=W+14,-30,125,H+75;T=G[0][Y+oy:Y+oy+th,X+ox:X+ox+tw];px,py=X,Y;P=[]
def den(g,x,y):
    z=g[y-7:y+H+7,x-7:x+W+7].astype(np.float32);t_=np.r_[z[16:-16,9:16].ravel(),z[16:-16,-16:-9].ravel(),z[9:16,16:-16].ravel(),z[-16:-9,16:-16].ravel()].mean()
    return t_-.8*np.r_[z[14:-14,:5].ravel(),z[14:-14,-5:].ravel(),z[:5,14:-14].ravel()].mean()
for g in G:
    a,b=max(0,px+ox-30),max(0,py+oy-30);r=cv2.matchTemplate(g[b:py+oy+th+30,a:px+ox+tw+30],T,5);_,v,_,(u,w)=cv2.minMaxLoc(r);px,py=a+u-ox,b+w-oy
    q=min(((den(g,px+dx,py+dy)+.35*(abs(dx)+abs(dy)),dx,dy) for dx in range(-14,15,2) for dy in range(-14,15,2)));P.append((px+q[1],py+q[2],v))
P=np.float32(P);K=np.ones(5)/5
for c_ in(0,1): P[:,c_]=np.convolve(np.pad(np.array([np.median(P[max(0,i-3):i+4,c_]) for i in range(len(P))]),2,mode='edge'),K,'valid')
P=np.float32(P);print(vao[-9:],'tin cay min',P[:,2].min().round(2),'x',P[:,0].min(),P[:,0].max(),'y',P[:,1].min(),P[:,1].max())
mL,mR,mT,mB=(14,6,19,24) if '--nghieng' in sys.argv else (15,6,11,15)
def mep(f,x,y,ben):
    """hàng đầu tiên của tạp dề (đi từ dưới lên tới khi hết màu da thuộc) ở sát trái / phải micro"""
    xs=slice(int(x)-mL-9,int(x)-mL) if ben=='L' else slice(int(x)+W+mR,int(x)+W+mR+7);z=f[int(y)-20:int(y)+H+20,xs].astype(np.float32).mean(1);l=z.mean(1);th=(z[:,2]-z[:,0]>22)&(l>52)&(l<(142 if ben=='L' else 168));r=len(th)-1;hut=0
    for k in range(len(th)-1,-1,-1):
        hut=0 if th[k] else hut+1
        if th[k]: r=k
        if hut>=5: break
    return int(y)-20+r
muot=lambda v:np.convolve(np.pad(np.array([np.median(v[max(0,i-4):i+5]) for i in range(len(v))]),3,mode='edge'),np.ones(7)/7,'valid')
EL=muot(np.float32([mep(f,x,y,'L')-y for f,(x,y,_) in zip(F,P)]));ER=muot(np.float32([mep(f,x,y,'R')-y for f,(x,y,_) in zip(F,P)]))
if '--mep' in sys.argv: q_=sys.argv.index('--mep');EL[:]=float(sys.argv[q_+1]);ER[:]=float(sys.argv[q_+2])
if '--nghieng' in sys.argv: q_=sys.argv.index('--nghieng');yv=P[:,1];ER=EL-np.interp(yv,[yv.min(),yv.max()],[float(sys.argv[q_+1]),float(sys.argv[q_+2])])
print('  mep trai',EL.min().round(),EL.max().round(),'phai',ER.min().round(),ER.max().round())
def va(f,x,y,eL,eR):
    x0,x1,y0,y1=int(round(x))-mL,int(round(x))+W+mR,int(round(y))-mT,int(round(y))+H+mB;w,h=x1-x0,y1-y0;f=f.astype(np.float32);b=8
    t=(np.arange(w)+.5)/w;yy=np.arange(h)[:,None].astype(np.float32);e=(eL+(eR-eL)*t+y-y0)[None];duoi=np.clip((yy-e)/2.4+.5,0,1)[...,None]
    pad=30;cot=lambda a_,b_:cv2.GaussianBlur(f[y0-pad:y1+pad,a_:b_].mean(1,keepdims=True),(1,0),0,sigmaY=5)[:,0] if 0 else f[y0-pad:y1+pad,a_:b_].mean(1)
    L,R=cot(x0-b,x0),cot(x1,x1+b);n=len(L);iL,iR=int(eL+y-y0)+pad,int(eR+y-y0)+pad
    # nền da thuộc: hai cột kề, xét theo khoảng cách tới mép, làm mượt dọc
    def xuong(C,i): z=C[min(i+4,n-8):];z=cv2.GaussianBlur(np.pad(z,((0,60),(0,0)),mode='edge'),(1,0),0,None,7) if len(z)>2 else z;return z
    DL,DR=xuong(L,iL),xuong(R,iR);k=np.clip(yy-e-4,0,None);lay=lambda D:np.dstack([np.interp(k,np.arange(len(D)),D[:,c]) for c in range(3)])
    tt=t[None,:,None];A=lay(DL)*(1-tt)+lay(DR)*tt
    m=int(round((eR-eL)*1.0));q=f[y0-m:y1-m,x0-w:x0]if x0-w>=0 else f[y0:y1,x1:x1+w];hf=np.clip(q-cv2.GaussianBlur(q,(0,0),6),-16,16);A=A+hf
    # nền da người: mảng da ngay phía trên micro, chỉnh màu theo cột trái
    sk=f[y0-h:y0,x0:x1];top=f[y0-20:y0-3,x0:x1].mean(0);tb=top.mean(1);ok=tb>np.median(tb)-22;top[~ok]=top[ok].mean(0);lo=cv2.GaussianBlur(np.pad(top,((60,60),(0,0)),mode='edge')[None],(0,0),16)[:,60:-60]
    sang=lambda C,i_:(lambda z:z[z.mean(1)>np.median(tb)-28] if len(z) else z)(C[pad:max(pad+1,i_-5)]);cl,cr=[(lambda z:z.mean(0) if len(z)>4 else lo[0].mean(0))(sang(C,i_)) for C,i_ in((L,iL),(R,iR))]
    g=np.clip(yy/max(iL-pad,20),0,1)[...,None]*.8;hs=sk-cv2.GaussianBlur(sk,(0,0),6);hs[np.abs(hs).max(2)>14]=0;Bn=lo*(1-g)+(cl*(1-tt)+cr*tt)*g+hs
    o=A*duoi+Bn*(1-duoi)
    # bóng nhẹ ngay dưới mép da
    al=np.zeros((h,w),np.uint8);cv2.rectangle(al,(3,3),(w-4,h-5),255,-1);al=(cv2.GaussianBlur(al,(0,0),2.2)/255.)[...,None]
    f[y0:y1,x0:x1]=f[y0:y1,x0:x1]*(1-al)+o*al;return np.clip(f,0,255).astype(np.uint8)
if thu:
    R=[]
    for k in(0,len(F)//2,len(F)-3):
        x,y,_=P[k];q=lambda z:z[int(y)-180:int(y)+H+140,int(x)-220:int(x)+W+220];R.append(np.hstack([q(F[k]),q(va(F[k],x,y,EL[k],ER[k]))]))
    cv2.imwrite(thu,np.vstack(R));sys.exit()
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-r',str(fps),'-i','-','-i',vao,'-map','0:v','-map','1:a','-c:a','copy','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','fast','-crf','13',ra],stdin=-1)
for f,(x,y,_),l_,r_ in zip(F,P,EL,ER): p.stdin.write(va(f,x,y,l_,r_).tobytes())
p.stdin.close();print('xong',p.wait())
