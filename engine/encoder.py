"""Chọn bộ nén video dùng chung: h264_nvenc nếu máy chạy được THẬT, không thì libx264 -crf 20.
Thử bằng cách nén vài khung đen, vì ffmpeg có thể có tên encoder mà máy không có GPU hay driver.
kit.config.json: "encoder":{"che_do":"auto|nvenc|x264","crf":20,"preset":"medium","nvenc_them":[]}. Xem nhanh: python encoder.py"""
import subprocess,functools,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from cau_hinh import CFG
E=CFG.get('encoder') or {};E={'che_do':E} if isinstance(E,str) else E
@functools.lru_cache
def co_nvenc():
    if E.get('che_do')=='x264': return False
    try:
        if 'h264_nvenc' not in subprocess.run(['ffmpeg','-hide_banner','-encoders'],capture_output=True,text=True,timeout=20).stdout: return False
        return subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=black:s=1080x1920:r=30','-frames:v','2','-c:v','h264_nvenc','-pix_fmt','yuv420p','-f','null','-'],capture_output=True,timeout=30).returncode==0
    except (OSError,subprocess.TimeoutExpired): return False
def auto_encoder(viec='xuat',qp=15,mbps=2.2):
    """viec: 'xuat' (bản final), 'xem' (bản xem trước, nhẹ), 'trung_gian' (cảnh lẻ còn nén lại lần nữa). Trả về cờ ffmpeg đứng ngay trước tên file ra."""
    if E.get('che_do')=='nvenc' and not co_nvenc(): raise RuntimeError('kit.config.json ép nvenc nhưng máy không chạy được h264_nvenc; đổi encoder.che_do thành "auto"')
    if co_nvenc():
        if viec=='trung_gian': return ['-c:v','h264_nvenc','-preset','p5','-rc','constqp','-qp',str(qp),'-pix_fmt','yuv420p']
        muc=['-multipass','fullres','-b:v',f'{mbps}M','-maxrate','7M','-bufsize','12M'] if viec=='xem' else ['-cq','25','-b:v','0','-maxrate','9M','-bufsize','18M']
        return ['-c:v','h264_nvenc','-preset','p7','-tune','hq','-rc','vbr',*muc,'-spatial-aq','1','-temporal-aq','1','-rc-lookahead','32','-bf','3','-profile:v','high','-pix_fmt','yuv420p',*E.get('nvenc_them',[])]
    crf=int(E.get('crf',20));pre=E.get('preset','medium')
    if viec=='trung_gian': return ['-c:v','libx264','-preset','fast','-crf',str(min(qp,crf)),'-pix_fmt','yuv420p']   # còn nén lại, giữ nét hơn bản cuối
    return ['-c:v','libx264','-preset',pre,'-crf',str(crf),'-pix_fmt','yuv420p','-profile:v','high']
if __name__=='__main__': print('h264_nvenc' if co_nvenc() else 'libx264',' '.join(auto_encoder()))
