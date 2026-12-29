# Mẫu nm13 (sơ đồ 2D)

Mẫu cho bài giải thích bằng hình vẽ: 17 cảnh, sơ đồ 56%, B-roll 44%. Lời và sơ đồ là bản 3. **Bài này chưa có giọng, chưa dựng video**, nên không có `dung.json` và `lip.json`.

Kiểm mẫu từ gốc repo:

```
python -X utf8 validate_plan.py templates/nm13-sample --giai-doan bang
```

- Cảnh sơ đồ: `"loai": "so_do"`, nội dung trong `spec`. Mốc trong `cues` ghi theo phần của cảnh, từ 0 đến 1, không phải giây. Các kiểu hình và trường: `engine/so-do-2d/README.md`.
- `nghi`: số giây nghỉ thêm khi ước thời lượng. Khoảng nghỉ thật nằm trong giọng đọc.
- `plan/so_do.json` do lệnh `preview-board` sinh ra, không sửa tay.
- Vài clip nằm ngoài 5 thư mục đồng bộ: `kenh-nhan/_assets/chi-nhan-lipsync/...` , `source-goc/source-ngoai-theo-mau-da/...` và `../vpc-crawl-footage/...` (tính từ `assets_root`). Máy mới không có thì `validate` báo `[FAIL]` luật 4: thay bằng clip trong kho B-roll. Hai clip `vpc-crawl-footage` chỉ là hình tạm, chờ xưởng quay thật.
