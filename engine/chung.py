"""Hàm dùng chung của bộ dựng (tách từ dung_a2.py): chạy lệnh, đo âm lượng, giờ phụ đề, khuôn .ass."""
import re,subprocess
from cau_hinh import FONTS,loc
FD=loc(FONTS)
def run(a):
    r=subprocess.run(a,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,encoding='utf8',errors='replace')
    if r.returncode: raise RuntimeError(' '.join(map(str,a))+'\n'+r.stderr[-3000:])
    return r.stderr
cl=lambda s:re.sub(r'[^\w\s]','',s).upper()
def ts(x): n=round(x*100);return f'{n//360000}:{n//6000%60:02}:{n//100%60:02}.{n%100:02}'
ASS='''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DT Phudu Bold,51,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,2.4,0,5,10,10,0,1
Style: CTA,DT Phudu Black,72,&H0000DFFF,&H0000DFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,3.2,0,5,10,10,0,1
Style: Hook,DT Phudu Black,98,&H0000DFFF,&H0000DFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,5,0,5,20,20,20,1
Style: Card,DT Phudu Bold,70,&H0000DFFF,&H0000DFFF,&H50000000,&H50000000,0,0,0,0,100,100,0,0,3,20,0,5,20,20,20,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
def lu(args,af='anull'):
    e=run(['ffmpeg','-hide_banner','-nostats',*args,'-af',af+',ebur128=peak=true','-f','null','-']);e=e[e.rindex('Summary'):]
    return float(re.search(r'I:\s+(-?[\d.]+)',e)[1]),float(re.search(r'Peak:\s+(-?[\d.]+)',e)[1])
