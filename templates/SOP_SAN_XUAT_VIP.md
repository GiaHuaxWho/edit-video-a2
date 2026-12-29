# Quy Trình Sản Xuất VIP: 7 Cổng, Từng Tập Một

- Chỉ mở tập tiếp theo khi tập hiện tại đã `FINAL_DUYET` trong `STATE_SAN_XUAT.md`.
- Xong hoặc kẹt ở cổng nào cũng ghi vào `STATE_SAN_XUAT.md`.
- Lệnh chạy từ gốc repo. `<dự án>` là thư mục của tập, vd `du-an/gd04-goyard`.
- Hai cổng phải **dừng chờ chủ kênh gật**: lời và bảng phân cảnh (trước khi thu giọng), video xem trước (trước khi xuất final).

## Cổng 0: Chọn tập, kiểm số liệu
- Lấy đúng 1 tập đang tới lượt.
- Lập `script/so_lieu_nguon.md`, tách 3 tầng: **có hồ sơ, bản án, bảo tàng** · **phía hãng kể** · **giả thuyết, ý kiến nghề da**. Không suy diễn.
- Không dùng ảnh, logo có bản quyền của hãng.

## Cổng 1: Kịch bản, bảng phân cảnh
- 55 đến 65 giây, khoảng 220 đến 260 chữ. Bắt buộc có:
  1. Cú lật ngay câu mở, gọi tên thương hiệu hoặc nghịch lý trong 4 giây đầu.
  2. Đúng 3 mốc `twist`.
  3. Góc nhìn thợ da của chị Nhạn ở nửa sau.
  4. Câu hỏi mở và câu nối `Tập sau: ...`.
- Lời ghi ở `script/loi_thoai_nhap.txt`. Điền `plan/` theo khuôn `templates/gd02-sample/`.
- Chấm lời đạt từ 8,0 trở lên, rồi chạy:

```
python -X utf8 run_episode.py <dự án> --step validate
python -X utf8 run_episode.py <dự án> --step preview-board
```

- **DỪNG.** Gửi chủ kênh lời thoại và `script/bang_phan_canh.jpg`.

## Cổng 2: Giọng đọc
```
python -X utf8 run_episode.py <dự án> --step voice --da-duyet
```
- `--da-duyet` chỉ thêm khi chủ kênh đã gật lời thoại.
- Nghe hết bài: tên riêng nước ngoài đọc đúng; có khoảng lặng 0,25 đến 0,35 giây trước 3 mốc `twist`.
- Giọng đã chốt thì khóa `voice/voice.mp3` và `work/align/words.json`. Không đổi tốc độ sau khi đã làm lipsync.

## Cổng 3: Lipsync (luật cứng)
1. **Tối đa 3 đoạn liền mạch `L1`, `L2`, `L3`, mỗi đoạn 3,0 đến 8,0 giây.** Không băm vụn.
   - Nhịp 1, mở bài: 3 đến 5,5 giây.
   - Nhịp 2, đúc kết nghề da: 4,5 đến 6,5 giây. Cần xen B-roll thì đè hình lên, vẫn cùng một đoạn.
   - Nhịp 3, kết bài và `Tập sau:`: 5,5 đến 8 giây, khung chia đôi.
2. **Chỉ dùng clip đã duyệt, một bộ trang phục cho cả bài.** Danh sách: `engine/kho_clip_vang.json`.
   - Bộ A (ưu tiên): `noi_thich-loai-da-nay`, `noi_doan-duoc-khong`, `noi_cung-binh-luan`.
   - Bộ B: `kb_C0020`, `kb_C0030`, `kb_C0016`, `kb_C0050`, `kb_C0029`.
   - Đã loại, không dùng lại: `noi_gioi-thieu-19s`, `kb_C0024_5`, `kb_C0024_6`, `kb_C0024_17`, `kb_C0024_18`, `kb_C0024_19`, `kb_C0045`, `kb_C0022`, `kb_C0021`, `kb_C0055`, `kb_C0056`, `kb_C0015`.
   - `kb_C0048` chưa xếp bộ, tạm không dùng.
3. Khung lấy 0,75 đến 0,95 chiều cao. Nhỏ hơn là dí sát mặt, lộ micro. Làm mờ kệ trên cùng bằng `che`.
4. Tốc độ nguồn `cham` từ 0,92 trở lên, tốt nhất là 1. Clip phải đang nói liền mạch suốt đoạn.
5. Tiếng 48 kHz mono, đệm 0,15 giây hai đầu; hình dài hơn tiếng 0,5 giây. Lệnh tự làm phần này:

```
python -X utf8 run_episode.py <dự án> --step lip-prep
```

6. Gửi HeyGen MCP theo bảng lệnh vừa in. Lưu kết quả về `work/lip/L_L1.mp4`, `L_L2.mp4`, `L_L3.mp4`, rồi:

```
python -X utf8 run_episode.py <dự án> --step lip-check
```

7. Mở từng ảnh `work/lip/L*_mieng_8fps.jpg` và nghe từng clip. Miệng trễ, sớm, đứng yên hoặc méo thì làm lại đoạn đó. Không ghép tạm.

## Cổng 4: Dựng hình
```
python -X utf8 run_episode.py <dự án> --step render
```
- Đích tỉ lệ hình: khoảng 40% cắt giấy, 30% B-roll, 30% lipsync. Không quá 4 cảnh cắt giấy liên tiếp.
- Nhạc trầm có cao trào, 3 cú trầm nặng ở 3 mốc `twist`, tiếng giấy, mộc, búa vừa tai.

## Cổng 5: Chủ kênh duyệt xem trước
- Xem và nghe hết `work/xem_truoc.mp4`. Máy kiểm `vqc` phải PASS.
- **DỪNG.** Gửi chủ kênh: video xem trước, bảng phân cảnh, 3 clip lipsync đã dùng.

## Cổng 6: Xuất final
```
python -X utf8 run_episode.py <dự án> --step final --da-duyet
```
- `--da-duyet` chỉ thêm khi chủ kênh đã gật video xem trước.
- Có `final_*.mp4`, `thumbnail_*.png`, trạng thái `FINAL_DUYET`. Mở ảnh bìa xem lại.
- **Không gửi Telegram, không đăng** khi chưa có lệnh riêng của chủ kênh.
