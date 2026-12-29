"""Bảng phân cảnh từ BẢN ĐÃ DỰNG (sau dung_ghep.py): chụp khung thật trong video, ghi giờ, lời, loại cảnh, tỉ lệ hình.
Chạy: python -X utf8 bang_canh_that.py <dự án> <video> <tên ảnh ra> "<tiêu đề>" ; đọc work/canh_that.json, plan/dung.json"""
import json,sys,subprocess,io,pathlib,textwrap
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));import cau_hinh as CH
P=pathlib.Path(sys.argv[1]).resolve();V=pathlib.Path(sys.argv[2]).resolve();O=pathlib.Path(sys.argv[3]).resolve();C=json.loads((P/'work/canh_that.json').read_text(encoding='utf8'));K=json.loads((P/'plan/dung.json').read_text(encoding='utf8'))
F=lambda s,b=False:ImageFont.truetype(CH.font_he(b,'segoeuib.ttf' if b else 'segoeui.ttf'),s)
TEN={'cat_giay':('CẮT GIẤY','#1f5c4a'),'nhan':('CHỊ NHẠN LIPSYNC','#a3262b'),'that':('B-ROLL XƯỞNG','#7a4a22'),'so_do':('SƠ ĐỒ 2D','#0d6b5a')};W,A,H,N=300,533,800,6
def cat(c):
    t=c['t0']+c['dai_that']*.8;b=subprocess.run(['ffmpeg','-v','error','-ss',f'{t:.2f}','-i',str(V),'-frames:v','1','-vf',f'scale={W}:{A}:flags=lanczos','-f','image2pipe','-c:v','mjpeg','-q:v','2','-'],capture_output=True).stdout;return Image.open(io.BytesIO(b))
with ThreadPoolExecutor(4) as e: I=list(e.map(cat,C))
T=sum(c['dai_that'] for c in C);R=-(-len(C)//N);im=Image.new('RGB',(N*(W+24)+24,210+R*H),'#f4efe6');d=ImageDraw.Draw(im);d.text((24,20),sys.argv[4],font=F(44,1),fill='#1c1a17')
x=24
for k in('cat_giay','so_do','that','nhan'):
    s=sum(c['dai_that'] for c in C if c['loai']==k)
    if not s: continue
    w=(im.width-48)*s/T;d.rectangle((x,96,x+w-4,140),fill=TEN[k][1]);d.text((x+12,104),f"{TEN[k][0]}  {s/T*100:.0f}%  ({s:.0f} giây)",font=F(22,1),fill='white');x+=w
d.text((24,152),f"Dài {T:.1f} giây, {len(C)} cảnh. Trầm nặng (sub-boom) ở: "+', '.join(f'"{q}"' for q in K.get('twist',[])),font=F(24),fill='#4b463f')
for i,(c,a) in enumerate(zip(C,I)):
    x=24+i%N*(W+24);y=200+i//N*H;im.paste(a,(x,y));ten,mau=TEN[c['loai']];d.rectangle((x,y+A,x+W,y+A+34),fill=mau);d.text((x+8,y+A+4),f"{i+1}. {ten}"+(' CHIA ĐÔI' if c.get('y0') is not None else ''),font=F(18 if c.get('y0') is None else 16,1),fill='white')
    d.text((x,y+A+40),f"{c['t0']:.1f} đến {c['t0']+c['dai_that']:.1f} giây",font=F(18,1),fill=mau);yy=y+A+64
    for l in textwrap.wrap('“'+c['loi']+'”',31)[:5]: d.text((x,yy),l,font=F(19,1),fill='#1c1a17');yy+=24
    for l in textwrap.wrap(c.get('ghi') or '',36)[:3]: d.text((x,yy+2),l,font=F(16),fill='#6b645a');yy+=20
im.save(O,quality=90);print(O.name,im.size,{k:round(sum(c['dai_that'] for c in C if c['loai']==k)/T*100) for k in TEN})
