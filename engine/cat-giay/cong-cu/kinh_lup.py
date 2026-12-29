"""Kính lúp soi vật thật: lồng ảnh phóng to vào mặt kính. python kinh_lup.py <ra.png> <ảnh nguồn> <x> <y> <bán kính lấy, px> [nền #rrggbb]"""
import cv2,numpy as np,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]));from cau_hinh import TU_LIEU as TL
# Tâm và bán kính MẶT KÍNH đo trên chính kinh_lup.png (573x536). Đổi ảnh kính thì phải đo lại, lệch là đĩa ảnh che mất vành đồng.
MX,MY,RR,TO=154.5,156.5,141.,1.5
def lam(ra,src,cx,cy,r0,nen='#e9dcc0',sang=1.0):
    k=cv2.resize(cv2.imread(str(TL/'kinh_lup.png'),-1).astype(np.float32),None,fx=TO,fy=TO,interpolation=cv2.INTER_CUBIC);H,W=k.shape[:2];mx,my,rr=MX*TO,MY*TO,RR*TO
    im=cv2.imread(str(TL/src),-1).astype(np.float32)
    if im.shape[2]==4: a=im[:,:,3:]/255;im=im[:,:,:3]*a+np.float32([int(nen[i:i+2],16) for i in(5,3,1)])*(1-a)
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32);X,Y=(xx-mx)/rr,(yy-my)/rr;d=np.hypot(X,Y);f=1-.13*np.clip(d,0,1)**3
    u=cv2.remap(im,cx+X*r0*f,cy+Y*r0*f,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE);u=cv2.addWeighted(u,1.45,cv2.GaussianBlur(u,(0,0),2.2),-.45,0)*sang
    # bóng vành đổ vào trong kính + mép kính tối dần: mắt đọc ra mặt kính cong, tách khỏi nền
    u*=(1-.62*np.clip((d-.80)/.2,0,1)**2-.22*np.clip((np.hypot(X-.05,Y-.07)-.0)/1.,0,1)**6*(X+Y<0))[...,None]
    # vệt phản sáng cong ở góc trên trái, vệt nhỏ ở góc dưới phải
    t=np.degrees(np.arctan2(Y,X));cung=lambda r,w,g,n:np.exp(-((d-r)/w)**2)*np.exp(-(((t-g+180)%360-180)/n)**4)
    g=np.clip(.80*cung(.80,.045,-135,34)+.42*cung(.84,.03,42,20)+.20*np.clip(1-np.hypot(X+.34,Y+.40)/.55,0,1)**1.3,0,.9)[...,None];g=cv2.GaussianBlur(g,(0,0),1.6)[...,None];u=u*(1-g)+255*g
    # vành + cổ + cán lấy nguyên từ ảnh gốc; phần kính trong mờ (alpha ~71) bỏ đi
    al=np.clip((1.035-d)*rr/1.5,0,1)[...,None];ka=k[:,:,3:]/255
    trong=np.clip((d-.955)/.025,0,1)[...,None];top=np.where(d[...,None]<1.05,np.clip((ka-.33)/.5,0,1)*trong,np.clip(ka,0,1))
    o=u*al*(1-top)+k[:,:,:3]*top;A=al+top*(1-al)
    cv2.imwrite(str(TL/ra),np.dstack([np.clip(o/np.maximum(A,1e-3),0,255),np.clip(A,0,1)*255]).astype(np.uint8))
if __name__=='__main__': a=sys.argv;lam(a[1],a[2],float(a[3]),float(a[4]),float(a[5]),*(a[6:7]))
