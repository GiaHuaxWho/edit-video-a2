"""Kính lúp soi vật thật: lồng ảnh phóng to vào mặt kính. python kinh_lup.py <ra.png> <ảnh nguồn> <x> <y> <bán kính lấy, px> [nền #rrggbb]"""
import cv2,numpy as np,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]));from cau_hinh import TU_LIEU as TL
def lam(ra,src,cx,cy,r0,nen='#e9dcc0'):
    k=cv2.resize(cv2.imread(str(TL/'kinh_lup.png'),-1).astype(np.float32),None,fx=1.5,fy=1.5,interpolation=cv2.INTER_CUBIC);H,W=k.shape[:2];mx,my,rr=298.,283.,271.
    im=cv2.imread(str(TL/src),-1).astype(np.float32)
    if im.shape[2]==4: a=im[:,:,3:]/255;im=im[:,:,:3]*a+np.float32([int(nen[i:i+2],16) for i in(5,3,1)])*(1-a)
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32);d=np.hypot(xx-mx,yy-my)/rr;f=1-.14*np.clip(d,0,1)**3;u=cv2.remap(im,cx+(xx-mx)/rr*r0*f,cy+(yy-my)/rr*r0*f,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE);u=cv2.addWeighted(u,1.45,cv2.GaussianBlur(u,(0,0),2.2),-.45,0)
    g=np.clip(1-np.hypot((xx-mx)/rr+.42,(yy-my)/rr+.45)/.5,0,1)**1.5*60;u=u*(1-.28*np.clip(d,0,1)[...,None]**4)+g[...,None];al=np.clip((1-d)*rr/1.5,0,1)[...,None];ka=np.clip(k[:,:,3:]/255,0,1);rim=np.clip((d-.955)/.02,0,1)[...,None];top=ka*np.where(d[...,None]<1.02,rim,1);o=u*al*(1-top)+k[:,:,:3]*top;A=al+top*(1-al)
    cv2.imwrite(str(TL/ra),np.dstack([np.clip(o/np.maximum(A,1e-3),0,255),np.clip(A,0,1)*255]).astype(np.uint8))
if __name__=='__main__': a=sys.argv;lam(a[1],a[2],float(a[3]),float(a[4]),float(a[5]),*(a[6:7]))
