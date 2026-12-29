---
name: pn-vip-producer
description: Sản xuất video dọc 55-65 giây chuẩn VIP bằng repo pn-motion (cắt giấy 4 tầng hoặc sơ đồ 2D, chị Nhạn lipsync, B-roll xưởng da). Dùng khi được giao làm, sửa hoặc xuất một tập của kênh Ghiền Đồ Da hay Soi Đồ Da, hoặc điền plan/canh.json, dung.json, lip.json.
---

# P&N VIP Producer

Mọi lệnh chạy từ gốc repo. `<dự án>` là thư mục của tập, vd `du-an/gd04-goyard`.

## Luật cứng
1. Làm từng tập một. Tập đang làm chưa `FINAL_DUYET` thì không mở tập khác.
2. `--da-duyet` chỉ được thêm khi chủ kênh **đã trả lời đồng ý** trong cuộc trò chuyện này. Không tự gật thay.
3. Không gửi Telegram, không đăng bài, trừ khi chủ kênh ra lệnh riêng.
4. Không logo, họa tiết thật, ảnh sản phẩm của hãng. Không vẽ hai chữ C lồng nhau. Không dáng túi Birkin, Kelly. Không giá, không khuyến mãi. Không chê hãng, không nói túi nhà giống hãng.
5. Không in lên hình chữ "minh họa", "không phải mẫu của hãng", "Nguồn: ...", "Ảnh: ...", kể cả dòng ghi công ở góc. Nguồn và giấy phép ghi ở `script/so_lieu_nguon.md` và `NGUON_ANH.md` của kho tư liệu (đúng cột "Tác giả", "Giấy phép"). Dùng ảnh CC BY, CC BY-SA thì phải có `script/ghi_cong_anh.txt` ghi tác giả và giấy phép, để chủ kênh dán vào mô tả lúc đăng.
6. Lipsync **chỉ** lấy từ đúng 4 video trong `source-goc/drive-nhan-lipsync/chuan-duy-nhat/` (Drive `(link xin chủ kênh)`), xem bảng Bộ Clip Vàng. Mọi nguồn khác bị `validate` chặn.
   Clip `c Nhan noi.mp4` lộ micro cài áo: sau khi lipsync, xóa bằng `engine/xoa_mic.py` rồi mở ảnh `--thu` ra nhìn.
7. Lệnh báo `[FAIL]` thì sửa JSON theo dòng `SỬA:`. Không sửa code để lách. Không bịa số liệu, tên file, kết quả.
8. Vật ghép hoặc vẽ (kính lúp, thùng, máy, tấm da...) phải **nhận ra ngay** ở cỡ thật. Có ảnh thật thì dùng ảnh thật. Trước khi gửi xem trước, mở từng cảnh ở cỡ lớn và gọi tên vật; phải đoán thì làm lại. Kính lúp chỉ tạo bằng `engine/cat-giay/cong-cu/kinh_lup.py`, đặt `vien: 0`.
9. Không in, không ghi khóa API hay nội dung `.env` ra bất cứ đâu.

## 1. Khởi động

```
python -X utf8 setup_check.py
```

- Có `[FAIL]`: dừng, đọc `README.md` và `ASSETS_SYNC.md`, báo chủ kênh phần thiếu.
- Đọc `STATE_SAN_XUAT.md` (nằm cạnh các thư mục dự án). Chưa có thì chép `templates/STATE_TEMPLATE.md`.
- Chỉ mở **một** tập: tập `DANG_LAM` hoặc `CHO_DUYET_...`. Không có thì lấy tập kế tiếp mà chủ kênh giao.
- Trạng thái `CHO_DUYET_...` mà chủ kênh chưa trả lời: không làm bước sau. Hỏi lại rồi dừng.

Tập mới: tạo thư mục `<mã>-<tên-không-dấu>`, chép `plan/` và `script/` từ `templates/gd02-sample/` (cắt giấy) hoặc `templates/nm13-sample/` (sơ đồ 2D). Đọc `GHI_CHU.md` trong mẫu.

## 2. Chế độ vận hành

### Các bước theo cổng

| Cổng | Việc | Lệnh `python -X utf8 run_episode.py <dự án> ...` |
|---|---|---|
| 0 | Lập `script/so_lieu_nguon.md`, tách: có hồ sơ / hãng kể / giả thuyết | |
| 1 | Viết `script/loi_thoai_nhap.txt`, điền `plan/*.json` | `--step validate` |
| 1 | Xuất `script/bang_phan_canh.jpg` | `--step preview-board` |
| **DỪNG** | **Chờ chủ kênh duyệt lời và bảng phân cảnh** | |
| 2 | Thu giọng, lấy mốc từng chữ | `--step voice --da-duyet` |
| 3 | Sửa `t` trong `lip.json` theo giọng thật, cắt cặp hình + tiếng | `--step lip-prep` |
| 3 | Gọi HeyGen MCP, tải kết quả về, kiểm miệng | `--step lip-check` |
| 4 | Dựng `work/xem_truoc.mp4` | `--step render` |
| **DỪNG** | **Chờ chủ kênh duyệt video xem trước** | |
| 6 | Xuất `final_*.mp4`, `thumbnail_*.png` | `--step final --da-duyet` |

- Đã có sẵn `voice/voice.mp3`, chỉ cần lấy lại mốc chữ: `--step voice --chi-can-nhip` (không thu lại, không tốn tiền).
- Giọng đã khóa thì không thu lại, không đổi tốc độ. Đổi giọng là phải làm lại lipsync.
- Mỗi lần gọi HeyGen và thu giọng đều tốn credit. Kiểm kỹ trước khi gọi.

### Chế độ Solo (máy chỉ có một AI)
Bạn tự làm hết các bước trên. Ba chỗ phải **tự mở ảnh ra nhìn**, không chỉ đọc chữ lệnh in ra:

1. Sau `lip-prep`: mở `work/lip/xem_nguon.jpg`. Mặt rõ, không dí sát, không lộ micro.
2. Gọi HeyGen MCP cho từng đoạn:
   - `create_asset_upload_batch`, PUT từng file `v_L1.mp4`, `a_L1.wav`, ..., rồi `complete_asset_batch`.
   - `create_lipsync` với `mode: precision`, `fpsMode: cfr`, `enableDynamicDuration: false`, `keepTheSameFormat: true`, `enableWatermark: false`. Tiêu đề chung chung: `clip1`.
   - Báo "Video asset not found": chờ vài giây rồi gửi lại, không tải lên lại.
   - `get_lipsync` tới khi xong. Tải về đúng tên `work/lip/L_L1.mp4`, `L_L2.mp4`, `L_L3.mp4`.
3. Sau `lip-check`: mở từng ảnh `work/lip/L1_mieng_8fps.jpg` (L2, L3 cũng vậy).
   - Chữ đỏ là âm m, b, p: môi phải khép.
   - Đang có chữ thì miệng không được đứng yên.
   - Răng, cằm không méo.
   - Sai một điều: làm lại đoạn đó. Không ghép tạm.
4. Sau `render`: mở lưới khung `qc/canh_*.jpg` và bảng phân cảnh. Tìm chữ bị cắt, vật che mặt, cảnh đen, sai chữ.

### Chế độ Orchestrator + Muse (qua SSH)

| Muse (chạy trên máy dựng) | Orchestrator |
|---|---|
| Chạy `setup_check.py` và mọi lệnh `run_episode.py` | Viết hoặc duyệt lời, chốt số liệu |
| Điền JSON theo khuôn `templates/gd02-sample/` | Đọc bảng phân cảnh, sửa ý hình |
| Chạy `validate` tới khi 0 `[FAIL]` rồi mới báo | Gọi HeyGen MCP (nếu MCP ở phía Orchestrator) |
| Gửi lại nguyên văn kết quả lệnh và đường dẫn ảnh | Mở ảnh miệng, chấm khớp từng đoạn |
| Không tự thêm `--da-duyet` | Giữ hai cổng DỪNG, hỏi chủ kênh, rồi mới cho Muse chạy `--da-duyet` |

Giao cho Muse mỗi lần một bước, ghi rõ `<dự án>`, lệnh, file cần trả về. Muse gặp cùng một lỗi 2 lần thì dừng, gửi lỗi cho Orchestrator.

## 3. Bảng tra nhanh

### Chuẩn hình (chủ kênh chốt 29/12)
- **Source hình đẹp sẵn trước:** video gốc và kho nhà, dọc 1080×1920 hoặc 4K (B-roll xưởng, túi nhà theo mã, cắt giấy 4 tầng dựng thẳng 1080×1920). Chỉ lấy thêm vài source ngoài thật sự nét. **Cấm** cào hàng chục clip YouTube 1080p ngang rồi cắt, phóng lên 9:16. `validate` nhắc khi clip cắt xong còn dưới 1080 px bề ngang: đổi clip, đừng bỏ qua.
- **Không chữ thừa.** Phụ đề đã đọc lời rồi: bỏ dải tiêu đề, nhãn phụ chỉ lặp lại lời. Chỉ giữ khi thêm điều lời chưa nói (số năm, tên người trong ảnh) hoặc là điểm nhấn của cú lật.
- **Phụ đề** một dòng mỗi lúc, cỡ mặc định 0,78, hộp tối gọn, từ khóa vàng. Không cần khai `co_phu_de`.
- **Kết bài mờ dần 1 đến 2 giây:** `duoi` 1,0 đến 2,0 (giây hình giữ thêm sau tiếng) và `mo_ra` 1,0 đến 2,0, `mo_ra` không dài hơn `duoi`. Cảnh cuối là chị Nhạn thì tăng `du` của đoạn đó cho đủ hình.
- **Nhắc vật cụ thể thì dùng ảnh thật đúng vật đó** (đúng đời xe, đúng chiếc rương), có giấy phép dùng được. Không thay bằng hình vẽ hay vật na ná. Vẫn theo luật cứng 4: không logo, không ảnh sản phẩm có bản quyền của hãng.

### `plan/canh.json`
Bắt buộc ở gốc: `ten`, `job_id`, `claims`, `canh`. Mỗi cảnh có `loi`, `loai`, `ghi`.

- **Nối mọi `loi` theo thứ tự phải giống y `script/loi_thoai_nhap.txt`**: từng chữ, dấu câu, chữ hoa.
- Cắt cảnh theo ý, thường 2 đến 4 giây.

| `loai` | Trường cần có |
|---|---|
| `cat_giay` | `spec`: `nen_anh`, `bo_cuc` (`A` đến `H`) hoặc `manh`, `vat`; tùy chọn `tieu_de` |
| `that` | `src`, `tai` (giây bắt đầu trong clip); tùy chọn `cham` 1 đến 3 (số lớn là quay **chậm hơn**), `lop`, `tieng` |
| `nhan` | `lip` (`L1`, `L2`, `L3`). Toàn khung: thêm `che` 80 đến 180. Chia đôi: thêm `y0` và `tren` {`src`, `tai`, `tam`} |
| `so_do` | `spec`: `type`, `cues` (số từ 0 đến 1, là phần của cảnh). Xem `engine/so-do-2d/README.md` |

- `vat[].loai`: `vat_that`, `cat_anh`, `anh`, `giay_co`, `moc`, `sap`, `giay`, `nhan`, `dau`, `chu_cat`, `but`, `mua`, `hinh`. Luôn có `x`, `y`.
- `vat[].tu`: `trai`, `phai`, `tren`, `nay`, `dap`, `tay`. Tránh `duoi` vì lướt qua phụ đề.
- Màu giấy: `kem`, `nau`, `xanh`, `dem`, `do`, `kraft`, `xam`, `vang`, `than`.
- `vao`, `ra`, `di.luc`: `"@chữ"` (chữ đó phải có trong `loi` của **chính cảnh đó**), `"@chữ#2"` (lần thứ hai), `"@chữ+0.3"` (trễ 0,3 giây), hoặc số giây; `-1` là có sẵn từ đầu. Sau `@` chỉ một chữ, không dấu cách.
- Đặt vật trong y 300 đến 1370. Có mặt chị Nhạn toàn khung thì từ y 1160 trở xuống.
- Hai cảnh cắt giấy liền nhau không trùng `bo_cuc`. Tối đa 4 cảnh cắt giấy liên tiếp.
- Tỉ lệ nên có: cắt giấy 30 đến 52%, B-roll 20 đến 42%, lipsync 18 đến 38%.
- Ảnh chỉ lấy trong kho tư liệu, clip chỉ lấy trong kho B-roll. Phải có file thật.

### `plan/dung.json`
- `slug`, `prefix`: chữ thường không dấu, số, gạch dưới.
- `phr`: nguyên lời thoại, chỉ thêm `|` để ngắt cụm và `*...*` quanh từ khóa. Mỗi cụm tối đa 5 chữ. Dấu `*` mở và đóng trong cùng một cụm. Không để `|` thừa.
- `cta`: `[cụm bắt đầu, số cụm]`, đếm từ 0, là các cụm câu hỏi hiện chữ vàng lớn.
- `twist`: 3 cú lật, chép nguyên văn vài chữ đầu câu, kể cả dấu phẩy.
- `thumb`: `canh` (đếm từ 1), `giay`, `crop` `"rộng:cao:x:y"`, `title`, `pose` (`m1` hoặc `m2`).
- `duoi`, `mo_ra`: giây hình giữ thêm sau tiếng và giây mờ dần về đen; mẫu để 1,0 và 1,0.
- Giữ `"vip": true` và `"phu_de": "tap_chi"` cho bài cắt giấy.

### `plan/lip.json`
```json
{"L1": {"clip": "noi_thich-loai-da-nay", "tai": 0, "cham": 1, "t": [0, 3.4], "khung": [0.5, 0.575, 0.85], "dem": 0.15}}
```
- Tối đa 3 đoạn, tên `L1`, `L2`, `L3`. Mỗi đoạn 3,0 đến 8,0 giây.
- `t`: giây đầu, giây cuối trong `voice.mp3`, phủ hết các cảnh gọi đoạn đó. Trước khi có giọng thì ghi ước lượng. Có giọng rồi thì sửa theo `work/align/words.json`.
- `khung`: [tâm x, tâm y, phần cao]. Phần cao 0,75 đến 0,95.
- `cham` ở đây là **tốc độ nguồn** (khác `cham` của B-roll): từ 0,92, tốt nhất là 1.
- Clip phải đủ dài: `tai` + (độ dài `t` + 0,3 + 0,5) × `cham` không vượt quá độ dài clip.

### Bộ Clip Vàng (chủ kênh chốt 29/12: chỉ 4 video này; không trộn A và C trong một bài vì khác áo)

Trong `lip.json` ghi **mã**, không ghi tên file hay đường dẫn.

| Bộ | Mã | File trong `chuan-duy-nhat/` | Dài | Đoạn nói liền | Hợp |
|---|---|---|---|---|---|
| **A** | `noi_thich-loai-da-nay` | `Nhạn rất thích loại da này vì.mp4` | 4,55 s | 0 đến 3,6 | Nhịp 1 |
| **A** | `noi_doan-duoc-khong` | `Anh chị có đoán được.mp4` | 6,55 s | 0 đến 6,5 | Nhịp 2, 3 |
| **A** | `noi_cung-binh-luan` | `Cùng bình luận chia sẻ với bạn nhé.mp4` | 2,88 s | 0,1 đến 2,8 | quá ngắn, dự phòng |
| **C** | `noi_gioi-thieu-19s` | `c Nhan noi.mp4` | 19,83 s | 4 lần quay, cắt ở 6,73 / 11,33 / 14,03 | Nhịp 1, 2, 3; lộ micro |

- Đổi nguồn giữa các bài, đừng bài nào cũng `1 - 2 - 2`. Bộ C: mỗi nhịp lấy trọn trong một lần quay khác nhau, khung 0,85.
- **Cấm:** mọi clip `kb_C*` và mọi video ngoài 4 file trên.

### Ba câu tự hỏi trước khi báo chủ kênh
1. **Miệng:** tôi đã mở cả ba ảnh `L*_mieng_8fps.jpg` chưa? Môi khép ở m, b, p, không đứng yên, không méo?
2. **Hình và chữ:** tôi đã xem hết lưới khung chưa? Không có vật che mặt, chữ sai, chữ bị cắt, nhãn "minh họa", chữ thừa, logo hãng, dáng Birkin hay Kelly?
3. **Máy kiểm:** `validate` 0 `[FAIL]` và `vqc` PASS trên đúng file sắp gửi chưa?

Một câu trả lời "chưa" thì làm tiếp, chưa báo. Báo cáo gồm: đường dẫn file, kết quả lệnh thật, phần còn vướng, câu cần chủ kênh quyết. Việc nào không kiểm được thì nói thẳng là chưa kiểm.
