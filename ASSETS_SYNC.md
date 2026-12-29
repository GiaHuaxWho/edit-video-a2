# Chép media sang máy mới

Repo chỉ có code. Hình, tiếng nằm ngoài repo, gồm **đúng 5 thư mục**. Giữ nguyên đường dẫn bên trong như bảng dưới thì các file `plan/*.json` chạy được ngay, không phải sửa.

| # | Thư mục (tính từ `assets_root`) | Có gì | Dung lượng |
|---|---|---|---|
| 1 | `_engine/assets/` | chỉ `bgm/` (nhạc nền) và `sfx/` (tiếng động, kèm `mixkit/_catalog.json`) | 100 MB |
| 2 | `_shared/motion-templates/cat-giay/tu-lieu/` | ảnh tư liệu, vật cắt nền cho cắt giấy | 42 MB |
| 3 | `source-goc/drive-nhan-lipsync/` | đúng 4 video lipsync trong `chuan-duy-nhat/`, 2 ảnh bìa trong `pose/` | khoảng 55 MB |
| 4 | `source-goc/kho-broll-cat-san/` | B-roll xưởng đã cắt sẵn (bỏ các thư mục sao lưu tên bắt đầu bằng `_`) | 1,8 GB |
| 5 | `source-goc/hang-ton/<mã>/` | clip túi thật, **chỉ chép mã đang làm** | TX033: 2,9 GB |

Bốn mục đầu khoảng **2,4 GB**; thêm riêng mã TX033 (bài mẫu gd02) thì khoảng **5,4 GB**. Cả kho hàng tồn là 44 GB, không cần chép hết. Số đo ngày 29/12/2026.

## Lệnh chép

Chạy trong PowerShell trên máy cũ. Sửa hai dòng đầu: `$tu` là kho gốc, `$den` là ổ cứng rời hoặc ổ mạng. Lệnh chỉ chép thêm, không xóa gì ở hai bên; đứt giữa chừng thì chạy lại.

```powershell
$tu  = 'D:\Work\Gemini\video-edit'
$den = 'E:\pn-media'
$ma  = @('TX033')            # các mã túi cần làm

# 1. nhạc và tiếng động
robocopy "$tu\_engine\assets\bgm" "$den\_engine\assets\bgm" /E /MT:8 /R:2 /W:2 /NFL /NDL
robocopy "$tu\_engine\assets\sfx" "$den\_engine\assets\sfx" /E /MT:8 /R:2 /W:2 /NFL /NDL
# 2. ảnh tư liệu
robocopy "$tu\_shared\motion-templates\cat-giay\tu-lieu" "$den\_shared\motion-templates\cat-giay\tu-lieu" /E /R:2 /W:2 /NFL /NDL
# 3. 4 video lipsync và 2 ảnh bìa
robocopy "$tu\source-goc\drive-nhan-lipsync\chuan-duy-nhat" "$den\source-goc\drive-nhan-lipsync\chuan-duy-nhat" *.mp4 /R:2 /W:2
robocopy "$tu\kenh-nhan\_tools_a3\pose" "$den\source-goc\drive-nhan-lipsync\pose" m1.jpg m2.jpg /R:2 /W:2
# 4. B-roll xưởng
robocopy "$tu\source-goc\kho-broll-cat-san" "$den\source-goc\kho-broll-cat-san" /E /XD "_*" /MT:8 /R:2 /W:2 /NFL /NDL
# 5. túi thật theo mã
foreach ($m in $ma) { robocopy "$tu\source-goc\hang-ton\$m" "$den\source-goc\hang-ton\$m" /E /MT:8 /R:2 /W:2 /NFL /NDL }
```

Robocopy trả mã 0 đến 7 là ổn, từ 8 trở lên là có file lỗi.

## Trên máy mới

1. Cắm ổ, chép cả thư mục `pn-media` vào máy (nên để ổ SSD).
2. Trong `kit.config.json` đặt `"assets_root": "D:/pn-media"`. Các khóa đường dẫn khác để trống.
3. Chạy `.venv\Scripts\python -X utf8 setup_check.py`, năm dòng `Media` phải `PASS`.

Để thư mục nào ở chỗ khác thì khai riêng: `audio_root` (mục 1), `tu_lieu` (2), `lipsync_bank` (3), `broll_root` (4), `product_root` (5).

## Lưu ý

- Mục 3 chỉ có 4 video: `Anh chị có đoán được.mp4`, `c Nhan noi.mp4`, `Cùng bình luận chia sẻ với bạn nhé.mp4`, `Nhạn rất thích loại da này vì.mp4`. Bản gốc ở Drive, thư mục `(link xin chủ kênh)`. Không chép clip nào khác để lipsync.
- Clip trong mục 3 là hình người thật của kênh. Chỉ chép giữa các máy của nhà, không đưa lên chỗ công khai.
- Ảnh tư liệu có giấy phép riêng từng tấm, xem [NGUON_ANH.md](engine/cat-giay/tu-lieu/NGUON_ANH.md). Ảnh CC BY và CC BY-SA phải ghi tên tác giả và giấy phép trong `script/ghi_cong_anh.txt` để dán vào mô tả lúc đăng.
- Bài mẫu `nm13` có mấy cảnh lấy từ kho khác ngoài 5 thư mục này. Dùng nó làm khuôn viết JSON, thay `src` bằng clip của mình.
