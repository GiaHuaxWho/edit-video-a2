# Mẫu vàng gd02 (cắt giấy 4 tầng, bản VIP)

Chép từ bản 3 đã được chủ kênh duyệt ngày 29/12/2026: 64,9 giây, 28 cảnh, cắt giấy 47%, B-roll 32%, lipsync 22%.

## Vì sao đạt
- Lipsync chỉ 3 đoạn liền mạch, cùng Bộ A, khung thoáng 0,78 đến 0,92, tốc độ nguồn gần 1.
- Nhiều cảnh ngắn dùng chung một đoạn lipsync: cảnh 21, 22 cùng `L2`; cảnh 27, 28 cùng `L3`.
- Vật vào đúng lúc đọc chữ nhờ mốc `@chữ`. Hai cảnh liền nhau không trùng bố cục giấy.
- Ba cú `twist`: "Vậy mà", "Năm 2015,", "Làm nghề da,".

## Dùng cho bài mới
1. Chép `plan/` và `script/` sang thư mục dự án mới.
2. **Thay hết:** `ten`, `job_id`, `claims`, mọi `loi`, `ghi`, `spec`, `lop`, `src`; trong `dung.json`: `slug`, `phr`, `cta`, `twist`, `thumb`, `meta`, `bgm`; trong `lip.json`: `clip`, `t`, `khung`.
3. **Giữ nguyên:** `prefix` (nếu cùng kênh), `phu_de: "tap_chi"`, `vip: true`, `bgm_lu`, `dem: 0.15`.
4. Chạy `validate` tới khi hết `[FAIL]`.

`nhac_thu` là danh sách nhạc nghe thử, bỏ được. Mẫu có 3 `[WARN]` ở cảnh 22: hai nhãn đặt hai bên vai, đã xem bằng mắt là không che miệng.
