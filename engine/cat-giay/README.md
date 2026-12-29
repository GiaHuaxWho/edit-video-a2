# Cắt giấy tạp chí 4 tầng (paper cutout)

Dùng cho chuỗi thương hiệu kênh Ghiền Đồ Da. Mỗi cảnh có 4 tầng, mỗi tầng trôi một tốc độ:

| Tầng | Là gì | Khai trong cảnh |
|---|---|---|
| 0 | Ảnh tư liệu nâu ấm kín màn 1080x1920, hạt phim, tối bốn góc, phóng chậm 1,00 đến 1,06 | `nen_anh` |
| 1 | 2 đến 4 mảnh giấy xé lệch góc, chồng lớp, bóng hai tầng | `bo_cuc` hoặc `manh` |
| 2 | Vật thật cắt viền trắng, ảnh cũ, giấy tờ cổ, mộc, sáp | `vat` |
| 3 | Dải tiêu đề giấy xé ở y 192, phụ đề bật vàng từ khóa ở y 1502 | `tieu_de`, `phu_de` |

Chạy từ thư mục này:

```
node render.mjs <spec.json>                 # MP4 câm 1080x1920, 30 fps, khoảng 2,1 Mbps
node render.mjs <spec.json> --still 1,2.5   # ảnh ở mốc giây
node render.mjs <spec.json> --giua          # mỗi cảnh một ảnh lúc mọi vật đã vào
node render.mjs pd.json --lop-phu-de           # chỉ lớp phụ đề, MOV trong suốt 1080x170, ghép ở y=1420
```

Thêm `--ra <thư mục/tên>` đổi nơi xuất, `--luong 3` đổi số luồng, `--mbps 2.6` đổi độ nặng, `--cq 17` cho bản trung gian đem dựng tiếp.
`<spec.json>` là `plan/cat_giay.json` (do `bang_canh.py` ghi) hoặc `plan/cat_giay_that.json` (do `dung_ghep.py` ghi) của dự án. Ảnh tư liệu lấy từ `tu_lieu` trong `kit.config.json`. Có GPU NVIDIA thì nén bằng NVENC, không thì libx264.

## Một cảnh

```json
{"dai":4.2,"tieu_de":"Hồ sơ Mỹ 1924","nen_anh":{"src":"van_phong_sang_che.jpg","src2":"pho_taitbout.jpg"},
 "bo_cuc":"E","vat":[{"loai":"vat_that","src":"tui_co.png","x":800,"y":1130,"w":420,"vao":1.2,"tu":"tay"}]}
```

- `nen_anh`: `src` (nửa trên), `src2` (nửa dưới, có mép xé; bỏ trống thì một ảnh kín màn), `cat`/`cat2` [x, y, rộng, cao] theo phần của ảnh, `tam`/`tam2` tâm cắt, `sang`, `lat` (lật gương), `den` (mức phóng, mặc định 1.06), `troi`. Phần nhìn thấy nhiều nhất là y 0 đến 330 và 1420 đến 1920, nên chọn khung cắt có người hoặc nhà ở đó.
- `bo_cuc`: A đến H (bảng `BO_CUC` trong `canh.js`), đổi màu bằng `mau:["kem","xanh",...]`. Tự đặt bằng `manh:[{mau,x,y,w,h,goc,van}]`; `van`: `ke` (giấy kẻ), `bao` (giấy báo). Màu: kem, nau, xanh, dem, do, kraft, xam, vang, than.
- Hai cảnh liền nhau đừng dùng cùng một bố cục.
- `tieu_de` (`tieu_de_mau:"do"` cho dải đỏ; chỉ dùng khi thêm điều lời đọc chưa nói, không thì bỏ), `day` (mức máy đẩy), `seed`.

| `loai` trong `vat` | Tham số riêng |
|---|---|
| `vat_that` | PNG đã tách nền, `w`, `vien` (viền trắng), `mau_goc` (giữ màu, bỏ thì ra nâu cũ), `tone` |
| `anh` | ảnh có khung, `w`, `h`, `cat`, `bau_duc`, `mau_goc` |
| `giay_co` | tờ giấy cổ: `co_quan`, `tieu_de`, `so`, `dong` [[mục, nội dung]], `w` |
| `moc` | mộc mực tròn: `chu`, `vong_tren`, `vong_duoi`, `r`, `muc` |
| `sap` | sáp niêm phong có khối: `chu`, `r` |
| `giay` | mảnh giấy xé; thêm `src` thì thành ảnh xé hoặc miếng da |
| `nhan`, `dau`, `chu_cat` | `chu`, `co`, `mau` |
| `but` | `kieu`: cheo, gach, khoanh, mui_ten; `w`, `h` |
| `mua` | mưa rơi, `w`, `h` |
| `hinh` | hình vẽ cũ trong `hinh.js`; chỉ dùng khi không có vật thật |

Vật nào cũng có `x`, `y` (tâm), `goc`, `vao` (giây từ đầu cảnh, -1 là có sẵn), `tu`, `nhanh`, `ra`, `di` {luc, trong, x, y, goc}, `sau` (độ gần, 1 là gần nhất).
`tu`: trai, phai, tren, nay, dap, và `tay` (bàn tay đỏ đặt vật xuống rồi rút ra; chỉnh chỗ cầm bằng `tay_x`, `tay_y`). Mọi vật đi vào theo lò xo và thở nhẹ liên tục.

## Phụ đề

`../phu_de.py` ghép cụm chữ với mốc từng chữ (`words_timed.json` hoặc `work/align/words.json`). Trong `plan/dung.json` đặt `"phu_de":"tap_chi"` và đánh dấu từ khóa trong `phr` bằng dấu sao: `sinh ra để|*chống hàng nhái.*`. Mỗi câu 2 đến 3 cụm vàng. Cụm nằm trong `cta` hiện chữ vàng cỡ lớn. Mỗi lúc chỉ một dòng, mặc định chữ 48,4 px, câu hỏi vàng 59,3 px (`co` 0,78), đệm hộp 8 16 10 px. Đổi riêng từng bài trong `plan/dung.json`: `"co_phu_de": 0.8`, hoặc `"phu_de_kieu": {"co":0.8,"dem":"8px 16px 10px"}`, hoặc `"cu"` để về kiểu to trước 29/12.

## Luật dùng

- Không vẽ logo, họa tiết thật hay sản phẩm của hãng. Không đặt hai chữ C lồng nhau.
- Ảnh mới: ghi vào `tu-lieu/NGUON_ANH.md`. Ảnh CC BY và CC BY-SA phải ghi tác giả và giấy phép trong `script/ghi_cong_anh.txt` để dán vào mô tả khi đăng, kể cả khi chỉ làm nền.
- Không in chữ "minh họa", "không phải mẫu của hãng", nguồn ảnh hay ghi công lên hình (trường `nguon` cũ trong plan chỉ để lưu); vật nào là hình vẽ, AI tạo thì ghi trong `script/so_lieu_nguon.md`.
- Giấy tờ dựng lại chỉ ghi số liệu có trong hồ sơ. Đồ do AI tạo không gọi là ảnh tư liệu.
- Vùng đặt vật: y 300 đến 1370. Phụ đề y 1452 đến 1552.

Bảng phân cảnh cho Hứa duyệt: `python -X utf8 ../bang_canh.py <thư mục dự án>` đọc `plan/canh.json`, tự ước thời lượng, chụp từng cảnh.

## Khi đã có giọng

`python -X utf8 ../dung_ghep.py <thư mục dự án>` dựng cả video, cần `plan/dung.json`; mẫu ở `templates/gd02-sample`. Bình thường gọi qua `run_episode.py` ở gốc repo, không gọi thẳng.

- `--nhac`: chỉ trộn các bản nhạc thử. `--spec`: chỉ ghi `plan/cat_giay_that.json`. `--xem`: xuất `work/xem_truoc.mp4`, không đè bản final.
- Chỉ sửa hình của bài đã duyệt tiếng: `"am_giu": "work/ban_cu/<bản cũ>.mp4"` trong `plan/dung.json` chép nguyên luồng tiếng, không trộn lại.
- Trong `plan/canh.json`, `vao`, `ra`, `di.luc` ghi `'@chữ'` là vật vào đúng lúc đọc chữ đó, `'@chữ#2+0.3'` là lần thứ hai, trễ 0,3 giây.
- Vật vào từ `duoi` sẽ lướt qua vùng phụ đề: dùng `trai`, `phai`, `tren`.
- Chữ Y của DT Phudu nhìn giống V nên template mượn chữ Y của Segoe UI Black.

## Bản VIP: xen chị Nhạn nhép miệng và B-roll

Bật bằng `"vip": true` trong `plan/dung.json`; mẫu: `templates/gd02-sample/plan/`.

- Cảnh chị Nhạn: `{"loai":"nhan","lip":"L1","che":130,"z":[1,1.05]}`. Chia đôi: thêm `"y0"` (dòng bắt đầu lấy của clip) và `"tren":{"src","tai","tam"}` (video hoặc ảnh). `che` là dòng y mà phía trên bị làm mờ tối.
- `"lop":{"tieu_de","vat","manh"}`: dán giấy, dấu, nhãn lên cảnh quay thật. Đừng đặt vật cao hơn y 1160 khi có mặt chị Nhạn, để hở miệng và cằm.
- `"tieng":[[id,giây,dB]]` tiếng búa, khóa ở cảnh xưởng; `"cham":1.6` quay chậm; `twist` là mấy chữ đầu của câu lật (sub-boom và nhạc dâng); `dang`, `lang` là số dB nhạc dâng và lắng.
- Nhép miệng: `plan/lip.json`, rồi `../lip_prep.py cat <dự án>`, tải lên HeyGen (precision, cfr), lưu về `work/lip/L_<tên>.mp4`. Chưa có file này thì bản dựng dùng clip gốc và báo ra màn hình.
- Clip nguồn phải đang nói LIỀN MẠCH suốt đoạn. Chỗ nào chị ngừng nói thì HeyGen trả miệng gần như đứng yên. Đo độ động miệng trước khi tải lên.
- Bảng phân cảnh từ bản đã dựng: `../bang_canh_that.py <dự án> <video> <ảnh ra> "<tiêu đề>"` (Python có PIL).
