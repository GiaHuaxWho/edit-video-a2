"""Bảng phân cảnh cho Hứa duyệt TRƯỚC khi có giọng đọc.
Đọc <dự án>/plan/canh.json, tính thời lượng ước theo số tiếng, chụp từng cảnh (so_do, cat_giay, that), xuất:
  script/bang_phan_canh.jpg, script/script_v1.json, plan/so_do.json, plan/cat_giay.json, plan/anh/cNN.jpg
Chạy: python -X utf8 bang_canh.py <thư mục dự án>   (cần Pillow, Node; đường dẫn lấy từ kit.config.json)
"""
import json,sys,re,subprocess,io,pathlib,shutil
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));import cau_hinh as CH;from nhip import neo,deu
from phu_de import cues,theo_canh,kieu
from PIL import Image,ImageDraw,ImageFont
H=pathlib.Path(__file__).resolve().parent;P=pathlib.Path(sys.argv[1]).resolve()
D=json.loads((P/'plan/canh.json').read_text(encoding='utf-8-sig'));C=D['canh'];TD=D.get('toc_do',4.17)
loi=' '.join((P/'script/loi_thoai_nhap.txt').read_text(encoding='utf8').split());assert ' '.join(c['loi'] for c in C)==loi,'Lời trong canh.json lệch loi_thoai_nhap.txt'
from bang_canh_uoc import tieng
t=0
for i,c in enumerate(C):
    c['id']=i+1;c['bat_dau']=round(t,2);c['dai']=round(tieng(c['loi'])/TD+c.get('nghi',0),2);t+=c['dai'];c['ket_thuc']=round(t,2)
K=json.loads((P/'plan/dung.json').read_text(encoding='utf-8-sig')) if (P/'plan/dung.json').exists() else {}
PD=None
if K.get('phu_de')=='tap_chi':  # chưa có giọng: rải chữ đều theo nhịp ước
    b=[c['bat_dau']+x for c in C for _,x in deu(c['loi'],c['dai'])];PD=cues(K['phr'],b,b[1:]+[t],[c['bat_dau'] for c in C[1:]],K.get('cta',(0,0)))
R=P/'plan/anh';R.mkdir(parents=True,exist_ok=True);NODE=['node']
def so_do():
    S=[c for c in C if c['loai']=='so_do']
    if not S: return
    for c in S:  # mốc trong cues ghi theo phần của cảnh (0 đến 1) để đổi nhịp theo giọng thật là chạy lại được
        s=c['spec'];k=c['dai'];f=lambda v:round(v*k,3) if isinstance(v,(int,float)) else [f(x) for x in v];c['_s']={**s,'duration':k,'cues':{a:f(b) for a,b in s['cues'].items()}}
    f=P/'plan/so_do.json';f.write_text(json.dumps({'accent':D.get('accent','#e8b84a'),'scenes':[c['_s'] for c in S]},ensure_ascii=False,indent=1),encoding='utf8')
    subprocess.run([*NODE,str(H/'chup.mjs'),str(f),str(R/'_sd')],check=True)
    for i,c in enumerate(S): shutil.move(R/'_sd'/f'c{i+1:02}.jpg',R/f"c{c['id']:02}.jpg")
def cat_giay():
    S=[c for c in C if c['loai']=='cat_giay']
    if not S: return
    f=P/'plan/cat_giay.json';f.write_text(json.dumps({'phu_de_kieu':kieu(K),'canh':[{'dai':c['dai'],**neo(c['spec'],deu(c['loi'],c['dai'])),**({'phu_de':theo_canh(PD,c['bat_dau'],c['dai'])} if PD else {})} for c in S]},ensure_ascii=False,indent=1),encoding='utf8')
    subprocess.run([*NODE,str(H/'cat-giay/render.mjs'),str(f),'--giua','--ra',str(R/'_cg')],check=True)
    for i,c in enumerate(S): shutil.move(R/f'_cg_c{i+1:02}.jpg',R/f"c{c['id']:02}.jpg")
def that(c):
    s=CH.duong(c['src']);assert s.exists(),s
    vf=(c['loc']+',' if c.get('loc') else '')+'scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920'
    subprocess.run(['ffmpeg','-nostdin','-y','-v','error','-ss',str(c['tai']+c['dai']/2),'-i',str(s),'-frames:v','1','-vf',vf,'-q:v','3',str(R/f"c{c['id']:02}.jpg")],check=True)
LIP=json.loads((P/'plan/lip.json').read_text(encoding='utf-8-sig')) if (P/'plan/lip.json').exists() else {}
def khung(f,giay,vf): return Image.open(io.BytesIO(subprocess.run(['ffmpeg','-nostdin','-v','error',*([] if f.suffix.lower() in('.jpg','.png') else ['-ss',f'{giay:.2f}']),'-i',str(f),'-frames:v','1','-vf',vf,'-f','image2pipe','-c:v','mjpeg','-q:v','2','-'],check=True,capture_output=True).stdout)).convert('RGB')
def nhan(c):   # chưa có lipsync: lấy khung giữa của clip vàng, đúng khung cắt trong lip.json
    import lip_prep;q=LIP.get(c['lip']) or {'clip':'noi_thich-loai-da-nay','tai':0,'khung':[.5,.575,.85]};k=lip_prep.KHO[q['clip']];x,y,h=q['khung']
    im=khung(lip_prep.tim_clip(q['clip']),q['tai']+min(1.5,k['noi_lien'][1]/2),(k['xoay']+',' if k['xoay'] else '')+f"scale=1080:1920,crop={round(1080*h/2)*2}:{round(1920*h/2)*2}:min(max(0\\,{x}*iw-ow/2)\\,iw-ow):min(max(0\\,{y}*ih-oh/2)\\,ih-oh),scale=1080:1920:flags=lanczos")
    if c.get('y0') is not None:
        t=c['tren'];o=Image.new('RGB',(1080,1920));y0=min(c['y0'],700);o.paste(im.crop((0,y0,1080,y0+1220)),(0,700));o.paste(khung(CH.duong(t['src']),t.get('tai',0)+c['dai']/2,'scale=1080:720:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:720'),(0,0));im=o
    im.save(R/f"c{c['id']:02}.jpg",quality=92)
def lop():   # lớp giấy dán lên cảnh quay thật
    S=[c for c in C if c.get('lop')]
    if not S: return
    f=P/'plan/lop.json';f.write_text(json.dumps({'lop':True,'canh':[{'dai':c['dai'],**neo(c['lop'],deu(c['loi'],c['dai']))} for c in S]},ensure_ascii=False,indent=1),encoding='utf8')
    subprocess.run([*NODE,str(H/'cat-giay/render.mjs'),str(f),'--giua','--ra',str(R/'_lop')],check=True)
with ThreadPoolExecutor(4) as e:
    J=[e.submit(so_do),e.submit(cat_giay),e.submit(lop)]+[e.submit(that if c['loai']=='that' else nhan,c) for c in C if c['loai'] in('that','nhan')];[j.result() for j in J]
for i,c in enumerate([c for c in C if c.get('lop')]):
    g=R/f"c{c['id']:02}.jpg";l=R/f'_lop_c{i+1:02}.png';a=Image.open(g).convert('RGBA');a.alpha_composite(Image.open(l).convert('RGBA'));a.convert('RGB').save(g,quality=92);l.unlink()
shutil.rmtree(R/'_sd',ignore_errors=True)
PH=str(CH.FONTS/'DTPhudu-Bold.otf');FT=lambda n,b=0:ImageFont.truetype(CH.font_he(b),n)
w,h,cap,cols=300,533,178,6;rows=-(-len(C)//cols);M=14;im=Image.new('RGB',(cols*(w+M)+M,rows*(h+cap+M)+M+74),'white');dr=ImageDraw.Draw(im)
def viet(d,x,y,s,f,mau,rong):
    a=''
    for u in s.split():
        if a and d.textlength(a+' '+u,font=f)>rong: d.text((x,y),a,font=f,fill=mau);y+=f.size+4;a=u
        else: a=(a+' '+u).strip()
    d.text((x,y),a,font=f,fill=mau);return y+f.size+6
def phu_de(g,c):  # phụ đề thử: cụm từ cuối của cảnh, trắng, không hộp; câu hỏi cuối bài màu vàng
    d=ImageDraw.Draw(g);f=ImageFont.truetype(PH,51);cum=c.get('phu_de') or ' '.join(c['loi'].split()[-5:]);d.multiline_text((540,1500),cum,font=f,fill='#ffd23c' if c.get('vang') else 'white',anchor='mm',align='center',stroke_width=3,stroke_fill='#1a1410')
dr.text((M,18),f"{D['ten']}   |   ước {t:.0f} giây, {len(loi.split())} chữ, {len(C)} cảnh   |   thời lượng thật tính lại theo giọng đọc",font=FT(26,1),fill='black')
TEN={'so_do':'SƠ ĐỒ 2D','cat_giay':'CẮT GIẤY','that':'CẢNH THẬT','nhan':'CHỊ NHẠN'};MAU={'so_do':'#0d6b5a','cat_giay':'#9a5a1c','that':'#444','nhan':'#a3262b'}
for i,c in enumerate(C):
    g=Image.open(R/f"c{c['id']:02}.jpg").convert('RGB');(PD and c['loai']=='cat_giay') or phu_de(g,c);x=M+i%cols*(w+M);y=74+i//cols*(h+cap+M);im.paste(g.resize((w,h),Image.LANCZOS),(x,y))
    dr.text((x,y+h+5),f"{c['id']}. {c['bat_dau']:.1f}s ({c['dai']:.1f}s)  {TEN[c['loai']]}",font=FT(16,1),fill=MAU[c['loai']]);yy=viet(dr,x,y+h+27,c['loi'],FT(17,1),'black',w);viet(dr,x,yy,c.get('ghi',''),FT(15),'#555',w)
im.save(P/'script/bang_phan_canh.jpg',quality=88)
S1=dict(job_id=D['job_id'],version='v1',status='cho_hua_duyet_chu_va_bang_canh',words=len(loi.split()),duration_uoc=round(t,1),voiceover=loi,scenes=[{'id':c['id'],'start':c['bat_dau'],'end':c['ket_thuc'],'voiceover':c['loi'],'kind':c['loai'],'source':c.get('src') or f"plan/{c['loai']}.json",**({'at':c['tai']} if 'tai' in c else {}),'note':c['ghi']} for c in C],claims=D.get('claims',[]),sources='research/research.md; script/so_lieu_nguon.md')
(P/'script/script_v1.json').write_text(json.dumps(S1,ensure_ascii=False,indent=1),encoding='utf8');print(P.name,len(C),'cảnh',round(t,1),'giây; dài nhất',max(c['dai'] for c in C))
