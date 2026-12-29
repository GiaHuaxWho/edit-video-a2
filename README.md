# PN Motion

Bộ dựng video dọc 1080×1920 cho kênh Nhạn Nhạn: cắt giấy 4 tầng, sơ đồ 2D, chị Nhạn nhép miệng (HeyGen), B-roll xưởng, phụ đề tạp chí, nhạc và tiếng động. Một AI làm một mình được, hoặc một AI điều phối cùng Muse qua SSH.

Kho này **công khai**. Không commit media, `.env`, `kit.config.json`, khóa API, link Drive nội bộ hay thông tin cá nhân. Quét lại lịch sử commit trước mỗi lần đẩy.

## Cài trên máy mới

Cần sẵn: Windows, Python 3.10+, Node 20+, Git, FFmpeg trong PATH, Chrome, MCP HeyGen đã đăng nhập trong AI. Card NVIDIA giúp nén nhanh hơn; không có thì bộ dựng tự dùng `libx264`.

```powershell
git clone https://github.com/GiaHuaxWho/pn-motion.git
cd pn-motion
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
npm install
copy kit.config.example.json kit.config.json
```

Tiếp theo:

1. Chép media theo [ASSETS_SYNC.md](ASSETS_SYNC.md) (khoảng 2 GB, chưa tính clip túi từng mã).
2. Mở `kit.config.json`, sửa `assets_root`. Đường dẫn viết bằng dấu `/`.
3. Kiểm máy:

```powershell
.venv\Scripts\python -X utf8 setup_check.py
```

Hết `FAIL` là làm được. `WARN` là phần tùy chọn. Cài phần mềm mất vài phút; chép media lâu hay mau tùy ổ cứng.

## Làm một tập

Chép `templates/gd02-sample/` thành thư mục dự án mới, thay lời và JSON, rồi chạy lần lượt:

```powershell
.venv\Scripts\python -X utf8 run_episode.py <thư_mục_dự_án> --step <bước>
```

| Bước | Làm gì | Ra file | Dừng để |
|---|---|---|---|
| `validate` | kiểm JSON, lời, file, luật lipsync; soát lời `gate2` nếu có | báo lỗi kèm số dòng | sửa hết `FAIL` |
| `preview-board` | chụp từng cảnh | `script/bang_phan_canh.jpg` | **chủ kênh duyệt lời và bảng** |
| `voice --da-duyet` | thu giọng, căn từng chữ | `voice/voice.mp3`, `work/align/words.json` | nghe lại tên riêng |
| `lip-prep` | cắt tối đa 3 cặp hình, tiếng; in tham số HeyGen | `work/lip/v_L*.mp4`, `a_L*.wav` | AI gửi HeyGen qua MCP, tải về `work/lip/L_L*.mp4` |
| `lip-check` | dải miệng 8 fps, độ dài, lệch màu | `work/lip/L*_mieng_8fps.jpg` | AI mở ảnh soi miệng |
| `render` | dựng bản xem trước, soát máy `vqc` nếu có | `work/xem_truoc.mp4` | **chủ kênh duyệt video** |
| `final --da-duyet` | xuất bản chính và ảnh bìa | `final_*.mp4`, `thumbnail_*.png` | xong tập |

- `--da-duyet` chỉ thêm khi chủ kênh đã gật thật. AI không tự duyệt thay.
- `voice --chi-can-nhip`: giữ nguyên giọng, chỉ căn lại chữ.
- Mỗi bước tự ghi vào `STATE_SAN_XUAT.md`. Làm từng tập một, xong `FINAL_DUYET` mới mở tập sau.
- Bộ này không đăng bài và không gửi tin nhắn cho ai.

## Hai cách vận hành

```text
SOLO (một Claude, AGY hoặc Codex)
  AI: lời + JSON → validate → preview-board ─► CHỦ KÊNH DUYỆT
  AI: voice → lip-prep → HeyGen MCP → lip-check → tự soi miệng
  AI: render → tự soi khung hình ─► CHỦ KÊNH DUYỆT → final

ORCHESTRATOR + MUSE (SSH)
  Orchestrator: viết và duyệt lời, giữ cổng dừng, gọi HeyGen MCP, chấm khớp miệng
        │ giao việc qua SSH            ▲ trả ảnh, bảng lỗi
        ▼                              │
  Muse: điền JSON theo templates/gd02-sample, chạy run_episode.py trên máy có GPU,
        sửa tới khi validate hết FAIL
```

Hướng dẫn đầy đủ cho AI: [skills/pn-vip-producer/SKILL.md](skills/pn-vip-producer/SKILL.md). Quy trình 7 cổng: [templates/SOP_SAN_XUAT_VIP.md](templates/SOP_SAN_XUAT_VIP.md).

## Giới hạn cần biết

- **Thu giọng:** lệnh gọi GenSuite hiện nằm trong P&N Hub, **không kèm trong repo**. Máy có Hub thì khai `voice_cmd`, `voice_cwd`, `voice_id`. Máy không có Hub thì để `voice_cmd` là `[]`, thu giọng ở máy khác, đặt file vào `voice/voice.mp3` của dự án rồi chạy tiếp bước `voice`.
- **`vqc` và `gate2`** cũng là công cụ ngoài repo. Để trống thì các bước đó được bỏ qua, người làm phải tự soát kỹ hơn.
- **Lần đầu căn chữ** sẽ tải model Whisper `small` nên cần mạng và chờ lâu hơn.
- **HeyGen** tốn credit mỗi lần gọi, kể cả lần hỏng.
- Chỉ 4 video chị Nhạn được dùng để lipsync (`engine/kho_clip_vang.json`), và không trộn Bộ A với Bộ C trong một tập.

## Trong repo có gì

| Đường dẫn | Vai trò |
|---|---|
| `setup_check.py` | kiểm máy |
| `validate_plan.py` | chặn lỗi JSON trước khi dựng |
| `run_episode.py` | chạy từng bước, ghi sổ trạng thái |
| `engine/` | bộ dựng: `cat-giay`, `so-do-2d`, ghép hình, tiếng, phụ đề |
| `templates/` | bài mẫu `gd02`, `nm13`, quy trình, mẫu sổ trạng thái |
| `skills/pn-vip-producer/` | skill cho AI |

Font DT Phudu đi kèm theo giấy phép SIL OFL 1.1 (`engine/fonts/OFL.txt`).
