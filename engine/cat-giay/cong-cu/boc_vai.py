"""Bọc vải lên rương trống (tạo ruong_*.png, vai_*.png). Chạy trong thư mục có ruong_goc.png (chép từ kho máy cũ) và thư mục con ra/."""
import sys,pathlib,cv2,numpy as np
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]));import cau_hinh as CH
from PIL import Image,ImageDraw,ImageFont
G=cv2.GaussianBlur;hx=lambda s:tuple(int(s[i:i+2],16) for i in(1,3,5))
def hoa(d,x,y,r,mau,nen):
    for a in(45,135,225,315):
        c=np.cos(np.radians(a));s=np.sin(np.radians(a));p=[]
        for t in np.linspace(0,2*np.pi,30): u=r*.62+r*.52*np.cos(t);v=r*.34*np.sin(t);p.append((x+u*c-v*s,y+u*s+v*c))
        d.polygon(p,fill=mau)
    d.ellipse((x-r*.2,y-r*.2,x+r*.2,y+r*.2),fill=nen)
def mat(k,w,h,o=112):   # hoa văn phẳng, vẽ ở cỡ gấp đôi rồi thu lại cho mịn
    z=2;W,H=w*z,h*z;o*=z;F=lambda n:ImageFont.truetype(CH.font_he(True,'georgiab.ttf'),int(n))
    if k=='tron': im=Image.new('RGB',(W,H),'#b3ab98')
    if k=='soc':
        im=Image.new('RGB',(W,H),'#dcc79c');d=ImageDraw.Draw(im)
        for x in range(0,W,o): d.rectangle((x,0,x+o*.46,H),fill='#8a4427');d.rectangle((x+o*.68,0,x+o*.76,H),fill='#a9663f')
    if k in('o','oten'):
        im=Image.new('RGB',(W,H),'#cdb383');d=ImageDraw.Draw(im);q=o//2
        for j in range(H//q+1):
            for i in range(W//q+1):
                if (i+j)%2==0: d.rectangle((i*q,j*q,i*q+q-1,j*q+q-1),fill='#54321f')
                elif k=='oten' and j%4==1 and i%4==0: f=F(q*.27);d.text((i*q+q/2,j*q+q*.33),'TÊN',font=f,fill='#5a3a20',anchor='mm');d.text((i*q+q/2,j*q+q*.66),'HÃNG',font=f,fill='#5a3a20',anchor='mm')
    if k=='hoa':
        N='#1d463f';im=Image.new('RGB',(W,H),N);d=ImageDraw.Draw(im);f=F(o*.50);M='#dcc894';q=o*.5
        for j in range(-1,int(H/q)+2):
            for i in range(-1,int(W/q)+2):
                if (i+j)%2: continue
                X=i*q;Y=j*q
                if j%2: hoa(d,X,Y,o*.17,M,N)
                else: d.text((X,Y),'L' if ((i+j)//2)%2 else 'V',font=f,fill=M,anchor='mm')
    if k=='cham':   # mặt vải chấm: chấm sơn tay xếp chữ V ngược, không theo mẫu hãng
        im=Image.new('RGB',(W,H),'#2c2219');d=ImageDraw.Draw(im);r=np.random.default_rng(4);C=['#c98b3a','#e0cfa4','#9a5a34'];s=o*.2
        for j in range(int(H/s)+2):
            for i in range(int(W/s)+2):
                x=i*s+(s/2 if j%2 else 0)+r.normal(0,1.4);y=j*s*.86+r.normal(0,1.4);q=s*.27*r.uniform(.85,1.12);d.ellipse((x-q,y-q,x+q,y+q),fill=C[(j//3+i)%3])
    return np.asarray(im.resize((w,h),Image.LANCZOS)).astype(np.float32)[:,:,::-1]
def det(w,h,s=5):
    r=np.random.default_rng(s);y,x=np.mgrid[0:h,0:w].astype(np.float32);j=G(r.normal(0,1,(h,w)).astype(np.float32),(0,0),6);j/=j.std()
    a=np.sin(x*2*np.pi/3.6+j*.5)*np.sin(y*2*np.pi/3.6-j*.5);return 1+.085*a+.05*G(r.normal(0,1,(h,w)).astype(np.float32),(0,0),.8)
R=cv2.imread('ruong_goc.png',cv2.IMREAD_UNCHANGED).astype(np.float32);BG=R[:,:,:3];A=R[:,:,3];H,W=A.shape
def luu(n,b,a): cv2.imwrite(f'ra/{n}.png',np.dstack([np.clip(b,0,255),a]).astype(np.uint8))
warm=((BG[:,:,2]-BG[:,:,0]>22)*255).astype(np.uint8);warm=cv2.morphologyEx(warm,cv2.MORPH_OPEN,np.ones((3,3),np.uint8));giu=np.zeros((H,W),np.uint8)
for x0,y0,x1,y1 in[(148,528,264,742),(426,540,560,694),(690,480,842,724),(976,542,1110,694),(1252,528,1370,742)]:
    m=np.zeros((H,W),np.uint8);m[y0:y1,x0:x1]=warm[y0:y1,x0:x1];m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((25,25),np.uint8));c,_=cv2.findContours(m,0,2);c=max(c,key=cv2.contourArea);cv2.drawContours(giu,[cv2.convexHull(c) if cv2.contourArea(c)<1 else c],-1,255,-1)
dinh=cv2.morphologyEx(cv2.bitwise_and(warm,cv2.inRange(BG[:,:,2],70,255)),cv2.MORPH_OPEN,np.ones((7,7),np.uint8))
def boc(k):
    o=BG.copy();gray=G(BG.mean(2),(0,0),.8)
    for q,(w,h),sang,o0 in[(((87,259),(1449,257),(1446,926),(98,921)),(1360,665),1.0,136),(((212,14),(1336,17),(1421,155),(118,159)),(1360,380),1.08,136)]:
        q=np.float32(q);M=cv2.getPerspectiveTransform(np.float32([(0,0),(w,0),(w,h),(0,h)]),q);p=cv2.warpPerspective(mat(k,w,h,o0)*det(w,h)[...,None],M,(W,H),flags=cv2.INTER_AREA)
        m=np.zeros((H,W),np.uint8);cv2.fillConvexPoly(m,q.astype(np.int32),255);lo=G(gray,(0,0),60);d=np.clip((gray-lo)/40,-1,1.4)   # vết trầy thật của rương giữ nguyên trên mặt vải mới
        yy=np.linspace(1.06,.80,H)[:,None];p=p*(sang*yy*(1+.17*d))[...,None];e=G((m>0).astype(np.float32),(0,0),13);p*=(.62+.38*np.clip(e*1.5-.35,0,1))[...,None]
        al=G(m.astype(np.float32)/255,(0,0),.8);al*=1-G(cv2.bitwise_or(giu,dinh).astype(np.float32)/255,(0,0),1);
        sh=G(np.roll(np.roll(giu,9,0),4,1).astype(np.float32)/255,(0,0),7);p*=(1-.5*sh)[...,None];o=o*(1-al[...,None])+p*al[...,None]
    luu('ruong_'+k,cv2.resize(np.dstack([o,A]),None,fx=.72,fy=.72,interpolation=cv2.INTER_AREA)[:,:,:3],cv2.resize(A,None,fx=.72,fy=.72,interpolation=cv2.INTER_AREA))
def vai(k,seed=1,w=860,h=980):   # tấm vải thật: có nếp gấp, xổ chỉ ở mép
    r=np.random.default_rng(seed);y,x=np.mgrid[0:h,0:w].astype(np.float32);Z=np.zeros((h,w),np.float32)
    for _ in range(4):
        a=r.uniform(.9,2.0);c=r.uniform(.1,.9)*w;t=(x-c)*np.sin(a)+(y-h*r.uniform(.2,.8))*np.cos(a)+22*np.sin(y/170+r.uniform(0,6));s=r.uniform(16,52);Z+=r.uniform(.35,1)*s*.40*np.exp(-(t/s)**2)*(.35+.65*np.exp(-((y/h-r.uniform(0,1))/.5)**2))
    n=G(r.normal(0,1,(h,w)).astype(np.float32),(0,0),46);Z+=n/n.std()*7;gx=cv2.Sobel(Z,5,1,0,ksize=5)/128;gy=cv2.Sobel(Z,5,0,1,ksize=5)/128
    f=mat(k,w+120,h+120,128)*det(w+120,h+120,seed)[...,None];f=cv2.remap(f,x+60+gx*13,y+60+gy*13,cv2.INTER_LINEAR);l=1/np.sqrt(gx**2+gy**2+1);S=np.clip((-gx*-.55+-gy*-.6+.62)*l,0,2)/.62;ao=np.clip(1-(G(Z,(0,0),24)-Z)/60,.55,1.15);f=f*(np.clip(S,.35,1.5)**.9*ao)[...,None]
    m=np.zeros((h,w),np.uint8);p=[]
    for u in np.linspace(0,1,120): p.append((26+u*(w-52),30+7*np.sin(u*5)+r.normal(0,1.6)))
    for u in np.linspace(0,1,120): p.append((w-26+7*np.sin(u*6+1)+r.normal(0,1.6),30+u*(h-60)))
    for u in np.linspace(1,0,120): p.append((26+u*(w-52),h-30+8*np.sin(u*4+2)+r.normal(0,1.6)))
    for u in np.linspace(1,0,120): p.append((26+7*np.sin(u*5+3)+r.normal(0,1.6),30+u*(h-60)))
    cv2.fillPoly(m,[np.int32(p)],255,cv2.LINE_AA)
    for X,Y in p[::1]:
        if r.random()<.7: X=min(w-2,max(1,X));Y=min(h-2,max(1,Y));dx,dy=(r.normal(0,3),(1 if Y>h/2 else -1)*r.uniform(5,19)) if 40<X<w-40 else ((1 if X>w/2 else -1)*r.uniform(5,19),r.normal(0,3));cv2.line(m,(int(X),int(Y)),(int(X+dx),int(Y+dy)),255,1,cv2.LINE_AA)
    luu('vai_'+k,f,m)
for i,k in enumerate(['tron','soc','o','oten','hoa']): boc(k);vai(k,3+i)
vai('cham',9)
t=[cv2.imread(f'ra/{a}_{k}.png',-1) for a in('ruong','vai') for k in('tron','soc','o','oten','hoa')]+[cv2.imread('ra/vai_cham.png',-1)]
C=np.full((1000,2200,3),(70,90,140),np.float32)
for i,im in enumerate(t):
    s=min(430/im.shape[1],480/im.shape[0]);im=cv2.resize(im,None,fx=s,fy=s,interpolation=3).astype(np.float32);X=i%5*438+4;Y=i//5*330 if i<10 else 0
    if i==10: break
    a=im[:,:,3:]/255;C[Y:Y+im.shape[0],X:X+im.shape[1]]=C[Y:Y+im.shape[0],X:X+im.shape[1]]*(1-a)+im[:,:,:3]*a
cv2.imwrite('ra_xem.jpg',C)
