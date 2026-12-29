"""Mặc định và danh sách khóa cứng mà chủ kênh chốt 29/12. python -X utf8 tests/test_mac_dinh.py"""
import json,pathlib,re,sys
KIT=pathlib.Path(__file__).resolve().parent.parent;sys.path[:0]=[str(KIT),str(KIT/'engine')]
import phu_de as PDE
doc=lambda f:(KIT/f).read_text(encoding='utf8');T=[]
def dung(ten,ok): T.append(ok);print('[ĐẠT]' if ok else '[HỎNG]',ten)
C78={'co':.78,'dem':'8px 16px 10px'};js=doc('engine/cat-giay/canh.js');css=doc('engine/cat-giay/runtime.html')
dung('mặc định = ghi rõ 0,78 = chuẩn gd02',PDE.kieu({})==C78==PDE.kieu({'co_phu_de':.78})==PDE.kieu({'phu_de_kieu':C78}))
dung('đổi cỡ, đổi đệm, kiểu cũ',PDE.kieu({'co_phu_de':.8})['co']==.8 and PDE.kieu({'phu_de_kieu':{'dem':'9px'}})=={'co':.78,'dem':'9px'} and PDE.kieu({'phu_de_kieu':'cu'})=='cu')
dung('canh.js: 62 và 76 px nhân cỡ, mặc định như phu_de.py',"62*PDK+'px'" in js and "76*PDK+'px'" in js and "{co:.78,dem:'8px 16px 10px'" in js)
dung('hộp đậm 0,64, nét Bold','rgba(20,12,6,.64)' in css and 'font-family:PhuduPD;src:url("../fonts/DTPhudu-Bold.otf")' in css)
dung('cỡ chỉ nhân một lần: dung_ghep không co lớp phụ đề nữa','scale=trunc(iw*' not in doc('engine/dung_ghep.py') and doc('engine/dung_ghep.py').count("'phu_de_kieu':KIEU")==2 and "'phu_de_kieu':kieu(K)" in doc('engine/bang_canh.py'))
phr=json.loads(doc('templates/gd02-sample/plan/dung.json'))['phr'];n=len(' '.join(PDE.cum(phr)).split());b=[i*.24 for i in range(n)];Q=PDE.cues(phr,b,[x+.2 for x in b])
dung('mỗi lúc chỉ một dòng phụ đề',len(Q)>1 and all(x['b']<=y['a']+1e-6 for x,y in zip(Q,Q[1:])))
K=json.loads(doc('engine/kho_clip_vang.json'))
dung('đúng 4 clip lipsync',{c['id']:c['bo'] for c in K['clips']}=={'noi_thich-loai-da-nay':'A','noi_doan-duoc-khong':'A','noi_cung-binh-luan':'A','noi_gioi-thieu-19s':'C'})
import validate_plan as VP
dung('validator khóa đúng 4 tên file',{c['id']:c['file'] for c in K['clips']}==VP.BON_VIDEO)
dung('clip kb_C đều nằm trong loai_bo',{'kb_C0020','kb_C0030','kb_C0016','kb_C0050','kb_C0029','kb_C0048'}<=set(K['loai_bo']) and not K['chua_xep'])
dung('engine không in nguon, source',not re.search(r'\.nguon|#nguon|id="nguon"',doc('engine/cat-giay/canh.js')+doc('engine/cat-giay/runtime.html')) and 's.source' not in doc('engine/so-do-2d/runtime.html'))
dung('engine không tự in nhãn',not any(re.search(r'không phải mẫu|vong_duoi\s*\|\||[\'"`>]\s*(?:hình )?minh h(?:ọa|oạ)',doc(f'engine/{f}'),re.I) for f in('cat-giay/canh.js','cat-giay/hinh.js','cat-giay/vat-lieu.js','cat-giay/runtime.html','so-do-2d/runtime.html')))
print(f"{'PASS' if all(T) else 'FAIL'}: {sum(T)}/{len(T)}");sys.exit(0 if all(T) else 1)
