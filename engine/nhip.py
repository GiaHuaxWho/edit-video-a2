"""Neo mốc motion vào chữ trong lời. Trong canh.json, vao / ra / di.luc có thể là:
  số      giây tính từ đầu cảnh theo nhịp ước; khi có giọng thật thì co giãn theo thời lượng thật
  '@chữ'  đúng lúc đọc chữ đó; '@chữ#2' lần thứ hai; '@chữ+0.3' lệch thêm giây
Số âm giữ nguyên (vật có sẵn từ đầu)."""
import re,copy
chuan=lambda s:re.sub(r'[^\w]','',s).lower()
def moc(v,tu,ti):   # tu: [(chữ, giây từ đầu cảnh)]
    if not isinstance(v,str): return v if v is None or v<0 else round(v*ti,3)
    m=re.fullmatch(r'@([^#+\-]+)(?:#(\d+))?([+\-][\d.]+)?',v);assert m,v
    k=[t for w,t in tu if chuan(w)==chuan(m[1])];n=int(m[2] or 1);assert len(k)>=n,f'không thấy {v} trong {[w for w,_ in tu]}'
    return round(max(0,k[n-1]+float(m[3] or 0)-.06),3)
def neo(spec,tu,ti=1.0):
    s=copy.deepcopy(spec)
    for x in s.get('vat',[]):
        for k in('vao','ra'):
            if k in x: x[k]=moc(x[k],tu,ti)
        if 'di' in x: x['di']['luc']=moc(x['di'].get('luc',0),tu,ti)
    return s
def deu(loi,dai):   # chưa có giọng: rải đều chữ
    w=loi.split();return [(a,i*dai/len(w)) for i,a in enumerate(w)]
