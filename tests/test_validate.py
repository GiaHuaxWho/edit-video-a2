"""Thử phá validate_plan.py: mỗi ca làm sai đúng một chỗ trên bản chép của một dự án tốt, rồi đòi đúng [FAIL].
python -X utf8 tests/test_validate.py [thư mục dự án nền] [--in "tên ca"]   (mặc định templates/gd02-sample; --in: in nguyên văn kết quả một ca)"""
import sys,json,shutil,tempfile,pathlib,copy,time
from concurrent.futures import ThreadPoolExecutor
KIT=pathlib.Path(__file__).resolve().parent.parent;sys.path[:0]=[str(KIT),str(KIT/'engine')]
import validate_plan as VP,lip_prep  # noqa: nạp trước lip_prep để các luồng không nạp cùng lúc
a=sys.argv[1:];IN=a[a.index('--in')+1] if '--in' in a else None
if IN: i=a.index('--in');a=a[:i]+a[i+2:]
NEN=pathlib.Path(a[0] if a else KIT/'templates/gd02-sample').resolve();TAM=pathlib.Path(tempfile.mkdtemp(prefix='pnval_'))
LOI=next(f for f in('voice/loi_thoai_chot.txt','script/loi_thoai_nhap.txt') if (NEN/f).exists());WJ='work/align/words.json';CO_GIONG=(NEN/WJ).exists()
def chep(ten):
    P=TAM/ten;[(P/d).mkdir(parents=True) for d in('plan','script','voice','work/align')]
    for f in[*(NEN/'plan').glob('*.json'),*(NEN/'script').glob('*.txt'),*(NEN/'voice').glob('*.txt'),NEN/WJ]:
        if f.exists(): shutil.copy2(f,P/f.relative_to(NEN))
    return P
class Bo:   # J.canh, J.dung, J.lip sửa thẳng; tho[file]=chuỗi ghi nguyên
    def __init__(s,P): s.P=P;s.canh,s.dung,s.lip=[json.loads((P/f'plan/{k}.json').read_text(encoding='utf8')) for k in('canh','dung','lip')];s.C=s.canh['canh'];s.tho={};s.dung.pop('am_giu',None)   # nền tạm không chép video của bản cũ
    def loai(s,l,**k): return next(c for c in s.C if c['loai']==l and all(x in c for x in k.get('co',())))
    def vat(s,f=lambda v:True): return next(v for c in s.C if c['loai']=='cat_giay' for v in c['spec']['vat'] if f(v))
    def ghi(s):
        for k in('canh','dung','lip'): (s.P/f'plan/{k}.json').write_text(json.dumps(getattr(s,k),ensure_ascii=False,indent=1),encoding='utf8')
        for f,t in s.tho.items(): (s.P/f).parent.mkdir(parents=True,exist_ok=True);(s.P/f).write_text(t,encoding='utf8')
CA=[]
def ca(ten,luat,chu,muc='FAIL',can_giong=False): return lambda f:CA.append((ten,luat,chu,muc,can_giong,f))
def dat(o,**k): o.update(k)
# luật 1
@ca('JSON hỏng dấu phẩy',1,'JSON hỏng')
def _(b): t=json.dumps(b.canh,ensure_ascii=False,indent=1);b.tho['plan/canh.json']=t.replace('",\n','"\n',1)
@ca('loại cảnh lạ',1,'loai "broll" không có')
def _(b): b.loai('that')['loai']='broll'
@ca('thiếu tai',1,'thiếu "tai"')
def _(b): del b.loai('that')['tai']
ca('thiếu claims',1,'"claims"')(lambda b:b.canh.pop('claims'))
ca('vật thiếu x',1,'thiếu x hoặc y')(lambda b:b.vat().pop('x'))
ca('vật loại lạ',1,'vat.loai "sticker"')(lambda b:dat(b.vat(),loai='sticker'))
ca('hướng vào lạ',1,'tu "left"')(lambda b:dat(b.vat(),tu='left'))
ca('bố cục lạ',1,'bo_cuc "Z"')(lambda b:dat(b.loai('cat_giay')['spec'],bo_cuc='Z'))
ca('thiếu slug',1,'thiếu "slug"')(lambda b:b.dung.pop('slug'))
ca('slug có dấu',1,'"slug" chỉ gồm')(lambda b:dat(b.dung,slug='họa tiết'))
ca('thumb.canh vượt',1,'thumb.canh = 99')(lambda b:dat(b.dung['thumb'],canh=99))
ca('thumb.crop rộng quá',1,'thumb.crop')(lambda b:dat(b.dung['thumb'],crop='2000:893:0:0'))
ca('thiếu dung.json',1,'chưa có file')(lambda b:setattr(b,'xoa','plan/dung.json'))
@ca('chia đôi thiếu tren',1,'thiếu "tren"')
def _(b): c=b.loai('nhan');c['y0']=300;c.pop('tren',None)
@ca('số dài hơn 4 chữ số',1,'dài hơn 4 chữ số')
def _(b): c=b.C[2];w=c['loi'].split();w[0]='12000';c['loi']=' '.join(w)
@ca('so_do thiếu mốc',1,'cues.split')
def _(b): dat(b.loai('that'),loai='so_do',spec={'type':'xe-lop','top':'A','bottom':'B','cues':{'slab':[0,.1],'cut':[.1,.2],'top':[.4,.5],'bottom':[.5,.6]}})
@ca('so_do mốc tính bằng giây',1,'cues.cut')
def _(b): dat(b.loai('that'),loai='so_do',spec={'type':'xe-lop','top':'A','bottom':'B','cues':{'slab':[0,.1],'cut':[1,2.5],'split':[.3,.4],'top':[.4,.5],'bottom':[.5,.6]}})
@ca('so_do thiếu chữ',1,'thiếu chữ "bottom"')
def _(b): dat(b.loai('that'),loai='so_do',spec={'type':'xe-lop','top':'A','cues':{'slab':[0,.1],'cut':[.1,.2],'split':[.3,.4],'top':[.4,.5],'bottom':[.5,.6]}})
# luật 2
@ca('sai số từ',2,'lời lệch')
def _(b): b.C[4]['loi']+=' nha'
@ca('sai một chữ',2,'lời lệch')
def _(b): w=b.C[5]['loi'].split();w[1]='xyz';b.C[5]['loi']=' '.join(w)
@ca('sai chữ hoa',2,'lời lệch')
def _(b): b.C[1]['loi']=b.C[1]['loi'].capitalize()+'' if b.C[1]['loi'][0].islower() else b.C[1]['loi'].lower()
ca('mất một cảnh',2,'lời lệch')(lambda b:b.C.pop(7))
ca('bản đọc khác số chữ',2,'bản chữ để đọc')(lambda b:b.tho.update({'voice/loi_doc_gensuite.txt':'Lu i Vuýt tông'}))
ca('words.json thiếu chữ',2,'mốc từng chữ có 3 chữ')(lambda b:b.tho.update({WJ:json.dumps([{'word':'a','start':i,'end':i+.5} for i in range(3)]),'voice/loi_thoai_chot.txt':' '.join(c['loi'] for c in b.C)}))
# luật 3
co_moc=lambda v:isinstance(v.get('vao'),str)
ca('@chữ không có',3,'không có chữ "khủnglong"')(lambda b:dat(b.vat(co_moc),vao='@khủnglong'))
@ca('@chữ#5',3,'không có lần thứ 5')
def _(b): v=b.vat(co_moc);v['vao']=v['vao'].split('#')[0].split('+')[0]+'#5'
ca('@hai chữ',3,'không có chữ')(lambda b:dat(b.vat(co_moc),vao='@chống hàng'))
ca('mốc thiếu @',3,'sai cách viết')(lambda b:dat(b.vat(co_moc),vao='chống'))
ca('di.luc sai',3,'di.luc')(lambda b:dat(b.vat(),di={'luc':'@khủnglong','x':10,'y':0}))
ca('ra sai',3,', ra:')(lambda b:dat(b.vat(),ra='@khủnglong'))
# luật 4
ca('ảnh tu-lieu không có',4,'tu-lieu/khong_co.png')(lambda b:dat(b.vat(lambda v:v.get('src')),src='khong_co.png'))
ca('nền không có',4,'tu-lieu/khong_co.jpg')(lambda b:dat(b.loai('cat_giay')['spec']['nen_anh'],src='khong_co.jpg'))
ca('b-roll không có',4,'không có file')(lambda b:dat(b.loai('that'),src='source-goc/kho-broll-cat-san/khong_co.mp4'))
ca('b-roll quá ngắn',4,'cảnh cần tới giây',muc='FAIL' if CO_GIONG else 'WARN')(lambda b:dat(b.loai('that'),tai=500))
ca('nhạc không có',4,'không có nhạc')(lambda b:dat(b.dung,bgm='khong/co.mp3'))
ca('ảnh bìa không có',4,'ảnh bìa')(lambda b:dat(b.dung['thumb'],pose='m99'))
ca('tiếng động không có',4,'không có tiếng động')(lambda b:dat(b.loai('that'),tieng=[[999999,.2,-19]]))
# luật 5
ca('4 đoạn lipsync',5,'có 4 đoạn')(lambda b:b.lip.update(L4=copy.deepcopy(b.lip['L1'])))
ca('đoạn 2 giây',5,'L1 dài 2.00s')(lambda b:dat(b.lip['L1'],t=[0,2]))
ca('đoạn 9 giây',5,'L2 dài 9.00s')(lambda b:dat(b.lip['L2'],t=[b.lip['L2']['t'][0],b.lip['L2']['t'][0]+9]))
ca('cham 0,9',5,'tốc độ nguồn 0.9 ')(lambda b:dat(b.lip['L1'],cham=.9))
ca('khung 0,6',5,'khung lấy 0.6')(lambda b:b.lip['L1']['khung'].__setitem__(2,.6))
ca('khung 1,0',5,'khung lấy 1.0')(lambda b:b.lip['L1']['khung'].__setitem__(2,1.0))
ca('trộn Bộ A + C',5,'TRỘN HAI BỘ')(lambda b:(dat(b.lip['L1'],clip='noi_gioi-thieu-19s',tai=0),dat(b.lip['L2'],clip='noi_doan-duoc-khong',tai=0)))
ca('clip Bộ B cũ',5,'đã bị chủ kênh LOẠI')(lambda b:dat(b.lip['L1'],clip='kb_C0030',tai=1.1))
for i,(x,m) in enumerate({'source-goc/drive-nhan-lipsync/_cu/kb_C0020.MP4':'LOẠI','D:\\\\kho\\\\kb_C0016.MP4':'LOẠI','kb_C0050.MP4':'LOẠI','D:/kho/2-31.mov':'phải ghi mã','2-29.mov':'phải ghi mã','2-34':'chưa được duyệt'}.items()): ca(f'clip ngoài 4 video {i+1}: {x}',5,m)(lambda b,x=x:dat(b.lip['L1'],clip=x))
ca('lén thêm đường dẫn cạnh clip',5,'trỏ tới file')(lambda b:dat(b.lip['L1'],file='D:/kho/kb_C0020.MP4'))
ca('clip kb_C không có trong danh sách',5,'đã bị chủ kênh LOẠI')(lambda b:dat(b.lip['L1'],clip='kb_C0099'))
ca('clip bị loại',5,'đã bị chủ kênh LOẠI')(lambda b:dat(b.lip['L1'],clip='kb_C0056'))
ca('clip lạ',5,'chưa được duyệt')(lambda b:dat(b.lip['L1'],clip='clip_moi'))
ca('clip nguồn ngắn',5,'đoạn này cần tới giây')(lambda b:dat(b.lip['L1'],clip='noi_thich-loai-da-nay',tai=3))
ca('cảnh gọi đoạn không có',5,'lip.json không có')(lambda b:dat(b.loai('nhan'),lip='L9'))
ca('t không phủ cảnh',5,'chỉ phủ',can_giong=True)(lambda b:dat(b.lip['L2'],t=[x+2 for x in b.lip['L2']['t']]))
ca('t trễ 0,3 giây',5,'chỉ phủ',can_giong=True)(lambda b:dat(b.lip['L2'],t=[b.lip['L2']['t'][0]+.4,b.lip['L2']['t'][1]]))
# luật 6
@ca('5 cảnh cắt giấy liên tiếp',6,'cảnh cắt giấy liên tiếp')
def _(b):
    m=b.loai('cat_giay')
    for i in range(1,6): b.C[i]={'loi':b.C[i]['loi'],'loai':'cat_giay','ghi':'x','spec':{k:v for k,v in m['spec'].items() if k!='vat'}}
@ca('tỉ lệ lệch',6,'ngoài khoảng an toàn')
def _(b):
    m=b.loai('that')
    for i,c in enumerate(b.C):
        if c['loai']=='cat_giay': b.C[i]={'loi':c['loi'],'loai':'that','ghi':'x','src':m['src'],'tai':0}
# luật 7
ca('twist sai dấu phẩy',7,'không có nguyên văn')(lambda b:b.dung['twist'].__setitem__(1,b.dung['twist'][1].rstrip(',') +';'))
ca('twist bịa',7,'không có nguyên văn')(lambda b:b.dung['twist'].__setitem__(0,'Khủng long bay'))
ca('thiếu twist',7,'cần "twist"')(lambda b:b.dung.pop('twist'))
ca('phr thiếu chữ',7,'Lệch từ chữ thứ')(lambda b:dat(b.dung,phr=b.dung['phr'].split('|',1)[1]))
ca('phr lẻ dấu *',7,'lẻ dấu *')(lambda b:dat(b.dung,phr=b.dung['phr'].replace('*','',1)))
ca('phr cụm rỗng',7,'cụm rỗng')(lambda b:dat(b.dung,phr=b.dung['phr']+'|'))
@ca('phr cụm 6 chữ',7,'có 6 chữ')
def _(b):
    p=b.dung['phr'].replace('*','').replace('\n','').split('|');w=' '.join(p).split();b.dung['phr']='|'.join(['*'+' '.join(w[:6])+'*']+[' '.join(w[i:i+4]) for i in range(6,len(w),4)]);b.dung['cta']=[0,0]
ca('cta vượt',7,'"cta" = [900, 6]')(lambda b:dat(b.dung,cta=[900,6]))
# luật 8
def cc(b,file=None,**k):   # một cảnh dùng ảnh nền CC BY, ghi công kiểu này hoặc kiểu kia
    b.loai('cat_giay')['spec'].update(nen_anh={'src':'toa_eu.jpg'},**k);b.tho['script/ghi_cong_anh.txt']=file or ''
moc_=lambda b,x:b.loai('cat_giay')['spec']['vat'].append({'loai':'moc','chu':'2015','vong_tren':'Tòa','vong_duoi':x,'x':500,'y':900})
ca('nhãn không phải mẫu của hãng',8,'nhãn không được in')(lambda b:dat(b.loai('cat_giay')['spec'],tieu_de='KHÔNG PHẢI MẪU CỦA HÃNG'))
ca('nhãn minh họa trên mộc',8,'"Minh họa"')(lambda b:moc_(b,'Minh họa'))
ca('nhãn minh hoạ kiểu bỏ dấu cũ',8,'nhãn không được in')(lambda b:dat(b.loai('cat_giay')['spec'],tieu_de='Hình minh hoạ'))
ca('dòng ảnh tự in bằng nhãn',8,'nhãn không được in')(lambda b:b.loai('cat_giay')['spec']['vat'].append({'loai':'nhan','chu':'Ảnh: Cédric Puisney, CC BY 2.0','x':300,'y':1300}))
ca('nguon cũ chỉ nhắc',8,'không in lên hình nữa',muc='WARN')(lambda b:dat(b.loai('cat_giay')['spec'],nguon='Nguồn hãng. Hình minh họa'))
ca('nguon cũ không FAIL',8,'',muc='SACH')(lambda b:dat(b.loai('cat_giay')['spec'],nguon='Nguồn hãng. Hình minh họa'))
ca('CC BY thiếu file ghi công',8,'chưa ghi công tác giả Cédric Puisney')(lambda b:cc(b))
ca('CC BY ghi trong nguon không tính',8,'chưa ghi công')(lambda b:cc(b,nguon='Ảnh: Cédric Puisney, CC BY 2.0'))
ca('CC BY thiếu giấy phép',8,'chưa ghi công')(lambda b:cc(b,'Ảnh: Cédric Puisney'))
ca('CC BY ghi trong file mô tả',8,'chưa ghi công tác giả Cédric Puisney',muc='SACH')(lambda b:cc(b,'Ảnh tòa án: Cédric Puisney (CC BY 2.0)'))
# nguồn hình
ca('cắt nhỏ hơn 1080',4,'chỉ còn 600 px',muc='WARN')(lambda b:dat(b.loai('that'),crop='600:1067:0:0'))
# đuôi hình, cỡ phụ đề
ca('duoi là chuỗi',1,'"duoi" phải là số')(lambda b:dat(b.dung,duoi='1'))
ca('co_phu_de quá lớn',1,'"co_phu_de" = 3')(lambda b:dat(b.dung,co_phu_de=3))
ca('quên mờ dần cuối bài',7,'chưa mờ dần',muc='WARN')(lambda b:b.dung.pop('mo_ra',None))
ca('mo_ra dài hơn duoi',7,'mờ cả lúc',muc='WARN')(lambda b:dat(b.dung,duoi=1,mo_ra=2))
ca('am_giu không có file',4,'"am_giu"')(lambda b:dat(b.dung,am_giu='work/khong_co.mp4'))
ca('phu_de_kieu sai',1,'"phu_de_kieu" sai khuôn')(lambda b:dat(b.dung,phu_de_kieu={'co':'0,8'}))
ca('duoi dài hơn hình lipsync',5,'cảnh cuối còn hình',can_giong=True)(lambda b:dat(b.dung,duoi=3.5))
# kiểu dữ liệu bậy của model yếu
ca('canh là chuỗi',1,'"canh" phải là danh sách')(lambda b:dat(b.canh,canh='cảnh 1, cảnh 2'))
ca('canh.json là mảng',1,'phải là một object')(lambda b:b.tho.update({'plan/canh.json':'[1,2]'}))
ca('cảnh là chuỗi',1,'thiếu "loi"')(lambda b:b.C.__setitem__(3,'cảnh ba'))
ca('loai là danh sách',1,'không có')(lambda b:dat(b.C[2],loai=['that']))
ca('spec là chuỗi',1,'"spec" phải là')(lambda b:dat(b.loai('cat_giay'),spec='bố cục A'))
ca('vat là chuỗi',1,'"vat" phải là danh sách')(lambda b:dat(b.loai('cat_giay')['spec'],vat='rương'))
ca('vat chứa chuỗi',1,'có mục không phải object')(lambda b:b.loai('cat_giay')['spec']['vat'].append('ruong.png'))
ca('vật có loai là số',1,'vat.loai')(lambda b:dat(b.vat(),loai=5))
ca('src là số',1,'"src" phải là')(lambda b:dat(b.loai('that'),src=12))
ca('nen_anh là chuỗi',1,'"nen_anh" phải là')(lambda b:dat(b.loai('cat_giay')['spec'],nen_anh='pho.jpg'))
ca('di là chuỗi',1,'"di" phải là')(lambda b:dat(b.vat(),di='sang phải'))
ca('vao là danh sách',3,'sai cách viết')(lambda b:dat(b.vat(),vao=[1,2]))
ca('tai là chuỗi',1,'thiếu "tai"')(lambda b:dat(b.loai('that'),tai='0'))
ca('tieng sai khuôn',1,'tieng phải là')(lambda b:dat(b.loai('that'),tieng=[830,.2,-19]))
ca('z là chuỗi',1,'"z" sai')(lambda b:dat(b.loai('nhan'),z='1.05'))
ca('t là chuỗi',1,'"t" phải là')(lambda b:dat(b.lip['L1'],t='0-3.4'))
ca('khung là chuỗi',1,'"khung" phải là')(lambda b:dat(b.lip['L1'],khung='rộng'))
ca('dem là chuỗi',1,'"dem"')(lambda b:dat(b.lip['L1'],dem='0.15'))
ca('đoạn lip là chuỗi',1,'phải là object')(lambda b:b.lip.update(L1='noi_thich-loai-da-nay'))
ca('lip.json là mảng',1,'phải là một object')(lambda b:b.tho.update({'plan/lip.json':'[{"clip":"x"}]'}))
ca('phr là số',1,'thiếu "phr"')(lambda b:dat(b.dung,phr=5))
ca('twist là chuỗi',7,'cần "twist"')(lambda b:dat(b.dung,twist='Vậy mà'))
ca('thumb là chuỗi',1,'"thumb" thiếu')(lambda b:dat(b.dung,thumb='cảnh 2'))
ca('thumb.crop là số',1,'thumb.crop')(lambda b:dat(b.dung['thumb'],crop=1080))
ca('cta là chuỗi',7,'"cta"')(lambda b:dat(b.dung,cta='65,6'))
ca('bgm_ss là chuỗi',1,'"bgm_ss" phải là số')(lambda b:dat(b.dung,bgm_ss='23'))
ca('toc_do là chuỗi',1,'"toc_do"')(lambda b:dat(b.canh,toc_do='nhanh'))
ca('words.json hỏng',2,'mốc từng chữ hỏng')(lambda b:b.tho.update({WJ:'[{"word":','voice/loi_thoai_chot.txt':' '.join(c['loi'] for c in b.C)}))
ca('words.json gói trong object',2,'mốc từng chữ hỏng')(lambda b:b.tho.update({WJ:'{"words":[]}','voice/loi_thoai_chot.txt':' '.join(c['loi'] for c in b.C)}))
# không được FAIL
def lanh(b): pass
def chay(x):
    i,(ten,luat,chu,muc,gi,f)=x
    if gi and not CO_GIONG: return ten,None,'bỏ qua: nền chưa có giọng'
    P=chep(f'c{i:03}')
    try:
        b=Bo(P);f(b);b.ghi()
        if getattr(b,'xoa',None): (P/b.xoa).unlink()
    except Exception as e: return ten,False,f'ca thử hỏng: {type(e).__name__} {e}'
    try: k=VP.Kiem(P);k.chay();L=k.L
    except Exception as e: return ten,False,f'VĂNG {type(e).__name__}: {e}'
    F=[q for q in L if q['muc']=='FAIL'];v=[q for q in F if 'dữ liệu sai kiểu khiến' in q['loi']]
    if ten=='nền': return ten,not F,'; '.join(q['loi'] for q in F)[:300]
    if IN==ten: print(f'--- {ten}');VP.kiem(P)
    if v: return ten,False,'rơi vào lưới đỡ cuối: '+v[0]['loi']
    if muc=='SACH': t=[q['loi'] for q in F if chu in q['loi']];return ten,not t,'; '.join(t)[:300]
    t=[q for q in L if q['muc']==muc and q['luat']==luat and chu in q['loi']]
    return ten,bool(t),'' if t else f'chờ luật {luat} "{chu}", nhận: '+' | '.join(f"{q['luat']} {q['loi'][:90]}" for q in F[:4])
if __name__=='__main__':
    t0=time.time();X=[('nền',0,'','FAIL',False,lanh)]+[c for c in CA if not IN or c[0]==IN]
    try:
        with ThreadPoolExecutor(6) as e: R=list(e.map(chay,enumerate(X)))
    finally: shutil.rmtree(TAM,ignore_errors=True)
    for ten,ok,m in R:
        if ok is not True: print('[BỎ QUA]' if ok is None else '[HỎNG]',ten,'|',m)
    h=sum(ok is False for _,ok,_ in R);print(f"{'FAIL' if h else 'PASS'}: nền {NEN.name}, {sum(ok is True for _,ok,_ in R)}/{len(R)} ca đạt, {h} hỏng, {sum(ok is None for _,ok,_ in R)} bỏ qua, {time.time()-t0:.0f} giây");sys.exit(1 if h else 0)
