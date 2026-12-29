"""Phụ đề tạp chí: đọc cụm chữ có đánh dấu *từ khóa* và mốc từng chữ (words_timed.json / work/align/words.json).
cụm: 'Họa tiết này|sinh ra để|*chống hàng nhái.*' ; từ khóa bật nền vàng kim đúng lúc đọc tới. Trả về [{a,b,v,tu:[{c,t,n}]}], giây toàn bài."""
import re,json,pathlib
CO=.78;DEM='8px 16px 10px'   # chuẩn 29/12: chữ 48,4 px, câu hỏi 59,3 px (cỡ gốc 62 và 76); DEM là px thật trên hình, không nhân với CO
def kieu(K):   # "phu_de_kieu" gửi cho canh.js. dung.json ghi gọn "co_phu_de": 0.8, hoặc "phu_de_kieu": {"co":..,"dem":..}; "cu" là kiểu to trước 29/12
    k=K.get('phu_de_kieu')
    if k=='cu' and 'co_phu_de' not in K: return k
    return {'co':CO,'dem':DEM,**(k if isinstance(k,dict) else {}),**({'co':K['co_phu_de']} if 'co_phu_de' in K else {})}
def doc_words(p):   # nhận cả [{word,start,end}] lẫn {"words":[{text|word,start,end}]}
    j=json.loads(pathlib.Path(p).read_text(encoding='utf8'));j=j if isinstance(j,list) else j.get('words') or j['items'];return [{'word':x.get('word') or x.get('text'),'start':float(x['start']),'end':float(x['end'])} for x in j]
sach=lambda s:s.replace('*','')
hien=lambda w:re.sub(r'[^\w\s%/\-]','',w).upper()
def cum(phr): return [p.strip() for p in phr.replace('\n','').split('|') if p.strip()]
def cues(phr,bat,ket,cat=(),cta=(0,0)):
    """bat[i], ket[i]: giây chữ thứ i cất lên / dứt; cat: các điểm cắt cảnh để phụ đề không vắt cảnh."""
    L=[];i=0;P=cum(phr)
    for k,p in enumerate(P):
        tu=[];n=0
        for w in p.split():
            mo=w.startswith('*');dong=w.rstrip('.,?!:;').endswith('*') or w.endswith('*');n=1 if mo else n;c=hien(sach(w));q=cta[0]<=k<cta[0]+cta[1] and sach(w).endswith('?');tu.append({'c':c+('?' if q else ''),'t':round(max(0,bat[i]-.03),3),'n':n});i+=1
            if dong: n=0
        L.append({'a':max(0,bat[i-len(tu)]-.04) if k else 0,'b':ket[i-1],'v':int(cta[0]<=k<cta[0]+cta[1]),'tu':tu})
    for q in L:
        for u in cat:
            if q['a']-.02<u<q['a']+.15: q['a']=u
    for k,q in enumerate(L):
        nx=L[k+1]['a'] if k+1<len(L) else ket[-1]+.4;q['b']=nx if nx-q['b']<.5 else q['b']+.15
        for u in cat:
            if abs(q['b']-u)<.15: q['b']=u
            elif q['a']<u-.12 and u<q['b']-.12: print('CHỮ VẮT CẢNH',round(u,2),' '.join(w['c'] for w in q['tu']))
        q['a']=round(q['a'],3);q['b']=round(q['b'],3)
    return L
def theo_canh(L,t0,dai):   # đổi sang giây tính từ đầu cảnh
    return [{**q,'a':round(q['a']-t0,3),'b':round(q['b']-t0,3),'tu':[{**w,'t':round(w['t']-t0,3)} for w in q['tu']]} for q in L if q['a']<t0+dai-.05 and q['b']>t0+.05]
