"""Đọc kit.config.json một chỗ cho cả bộ. Mọi đường dẫn ngoài repo đi qua đây, không viết cứng trong code.
Tìm file cấu hình: biến môi trường PN_MOTION_CONFIG, rồi <repo>/kit.config.json, rồi kit.config.example.json."""
import json,os,pathlib,sys
KIT=pathlib.Path(__file__).resolve().parent.parent;ENGINE=KIT/'engine';FONTS=ENGINE/'fonts'
def _env():   # nạp .env đơn giản, không đè biến đã có, không bao giờ in giá trị
    f=KIT/'.env'
    if f.exists():
        for l in f.read_text(encoding='utf8').splitlines():
            l=l.strip()
            if l and not l.startswith('#') and '=' in l: k,v=l.split('=',1);os.environ.setdefault(k.strip(),v.strip().strip('"\''))
_env()
FILE=next((p for p in (pathlib.Path(os.environ['PN_MOTION_CONFIG']) if os.environ.get('PN_MOTION_CONFIG') else None,KIT/'kit.config.json',KIT/'kit.config.example.json') if p and p.exists()),None)
try: CFG=json.loads(FILE.read_text(encoding='utf-8-sig')) if FILE else {}
except json.JSONDecodeError as e: sys.exit(f'[FAIL] {FILE} sai JSON ở dòng {e.lineno}, cột {e.colno}: {e.msg}. Đường dẫn Windows viết bằng dấu / hoặc \\\\.')
def _p(k,mac_dinh):
    v=CFG.get(k) or '';p=pathlib.Path(v) if v else pathlib.Path(mac_dinh);return p if p.is_absolute() else KIT/p
ASSETS=_p('assets_root','media')
TU_LIEU=_p('tu_lieu',ASSETS/'_shared/motion-templates/cat-giay/tu-lieu')
AM_THANH=_p('audio_root',ASSETS/'_engine/assets');BGM=AM_THANH/'bgm';SFX=AM_THANH/'sfx/mixkit'
LIP=_p('lipsync_bank',ASSETS/'source-goc/drive-nhan-lipsync')
BROLL=_p('broll_root',ASSETS/'source-goc/kho-broll-cat-san')
HANG=_p('product_root',ASSETS/'source-goc/hang-ton')
POSE=next((p for p in (_p('pose_dir',LIP/'pose'),LIP/'pose',ASSETS/'kenh-nhan/_tools_a3/pose') if p.is_dir()),LIP/'pose')
# đường dẫn viết trong plan/*.json giữ nguyên kiểu 'source-goc/...'; máy nào để kho chỗ khác thì đổi trong config, không sửa plan
_DOI=(('source-goc/kho-broll-cat-san/',BROLL),('source-goc/drive-nhan-lipsync/',LIP),('source-goc/hang-ton/',HANG),('_shared/motion-templates/cat-giay/tu-lieu/',TU_LIEU))
def duong(src):
    s=str(src).replace('\\','/');p=pathlib.Path(s)
    if p.is_absolute(): return p
    for d,g in _DOI:
        if s.startswith(d): return g/s[len(d):]
    return ASSETS/s
def loc(p): return str(p).replace('\\','/').replace(':','\\:')   # đường dẫn nằm trong bộ lọc ffmpeg
def font_he(dam=False,ten=None):   # font chữ nhỏ cho bảng phân cảnh; máy không có thì dùng font kèm repo
    W=pathlib.Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
    for n in ([ten] if ten else [])+(['arialbd.ttf','segoeuib.ttf'] if dam else ['arial.ttf','segoeui.ttf']):
        if (W/n).exists(): return str(W/n)
    return str(FONTS/('DTPhudu-Bold.otf' if dam else 'DTPhudu-Medium.otf'))
if CFG.get('ffmpeg_dir'): os.environ['PATH']=str(_p('ffmpeg_dir',''))+os.pathsep+os.environ.get('PATH','')
os.environ['PN_MOTION_CONFIG']=str(FILE) if FILE else ''   # tiến trình con (node, python) dùng đúng file này
