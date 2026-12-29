"""Ước số tiếng đọc của một câu, dùng chung cho bảng phân cảnh và bản dựng."""
import re
def tieng(s):  # số đọc thành nhiều tiếng: 1888 ~ 5, 0,15 ~ 5
    return sum(5 if re.fullmatch(r'\d+,\d+',w) else {1:1,2:2,3:4,4:5}[len(w)] if w.isdigit() else 1 for w in (x.strip('.,?!:;') for x in s.split()) if w)
def uoc(c,td): return tieng(c['loi'])/td+c.get('nghi',0)
