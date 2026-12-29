# Sơ đồ 2D sạch

Chạy từ thư mục này. Cần Node.js, Chrome, FFmpeg và `npm install` ở gốc repo; font DT Phudu có sẵn trong `engine/fonts/`. `<so_do.json>` là `plan/so_do.json` của dự án, vd `../../templates/nm13-sample/plan/so_do.json`.

```powershell
node render.mjs <so_do.json>
node render.mjs <so_do.json> --still 1.8,7.6,15.9
```

- Lệnh đầu xuất `<so_do>.mp4` câm, 1080×1920, 30 fps, H.264 yuv420p. Ưu tiên NVENC, dự phòng libx264. Ảnh `<so_do>_check.jpg` lấy từ MP4, mỗi hàng một cảnh ở 25%, 50% và khung cuối.
- `--still` chỉ xuất ảnh kiểm ở kích thước gốc, tối đa 3 cột, theo thứ tự các mốc giây tính từ đầu video. Lệnh này ghi đè ảnh `_check.jpg`. Chạy lại lệnh đầu để khôi phục lưới mặc định.
- Viền xanh là vùng an toàn x 80–940, y 250–1380. Dải đỏ y 1420–1580 dành cho phụ đề. MP4 không có các dấu kiểm này.

## Đổi nội dung

Đặt `accent` dạng `#RRGGBB` cho cả bài hoặc từng cảnh. Các cảnh trong `scenes` nối tiếp nhau theo `duration` (giây). `seek(t)` dựng hình theo thời gian tuyệt đối, không chạy đồng hồ.

Trong mỗi cảnh, `cues` dùng giây **tính từ đầu cảnh**. Mỗi cặp `[bắt đầu, kết thúc]` là khoảng chuyển động hoặc hiện dần. Riêng `count` liệt kê giây bắt đầu của từng số. Dùng `\n` để chủ động xuống dòng trên thẻ hoặc nhãn dài.

| `type` | Chữ trong JSON | Các mốc trong `cues` |
|---|---|---|
| `quiz` | `labels` gồm 2 tên, `tag`, `question`, `count` gồm các số dạng chuỗi | `bags` vẽ túi, `question`, `tags`, `labels`, `count` |
| `xe-lop` | `top`, `bottom` | `slab` hiện da, `cut` chạy đường cắt, `split` tách, `top` và `bottom` hiện nhãn |
| `so-mat-cat` | `labels` trái và phải, `film` | `sections`, `labels`, `measure` đo, `film` chỉ màng, `bend` gập, `crack` nứt, `peel` bong |
| `nguong` | `mark`, `below`, `above` | `zoom`, `ruler` thước, `mark` vạch, `below`, `grow` tăng lớp phủ, `above` |
| `ba-viec` | `items` gồm 3 dòng, `question` trong bóng thoại | `rows` gồm 3 cặp thời gian cho từng dòng và hình |
| `rung-vun` | `label` | `bag`, `label`, `peel` hiện vết bong, `fall` vụn rơi |

- `quiz` thêm được `edges` (chữ dưới hai ô phóng to mép cắt, kèm mốc `edges`) và `answer` 0 hoặc 1 với `answer_text` (kèm mốc `answer`). Có `answer` thì bỏ `count`.
- `ba-viec` nhận 1 đến 3 cặp trong `rows`, để hiện từng dòng một qua nhiều cảnh.
- Nền kẻ ô trôi chậm và máy đẩy đều để không cảnh nào bị vqc báo đứng hình. Đừng tắt.

Hình vẽ không theo tỉ lệ đo thực; không in chữ "minh họa" hay nguồn lên hình (`source` cũ chỉ để lưu), ghi trong `script/so_lieu_nguon.md`. Khi thay chữ hoặc đổi nhịp, xem lại ảnh kiểm trước khi ghép phụ đề.
