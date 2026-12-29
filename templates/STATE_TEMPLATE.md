# Sổ Trạng Thái Sản Xuất (STATE_SAN_XUAT)

> **Quy tắc:** làm cuốn chiếu từng tập một. Chỉ mở tập mới khi tập đang làm đã `FINAL_DUYET`.
> - **Quy trình:** `templates/SOP_SAN_XUAT_VIP.md`
> - **Cập nhật lần cuối:** 

## Bảng Trạng Thái

| Thứ tự | Mã bài | Chủ đề | Trạng thái | Cổng hiện tại | Phần ĐÃ CHỐT (Khóa) | Phần CÒN VƯỚNG / Việc tiếp theo |
|---|---|---|---|---|---|---|

## Ý Nghĩa Trạng Thái

- `DANG_LAM`: đang làm, chưa tới cổng dừng.
- `CHO_DUYET_LOI_VA_BANG`: đã có lời và bảng phân cảnh, chờ chủ kênh gật mới thu giọng.
- `CHO_DUYET_XEM_TRUOC`: đã có video xem trước, chờ chủ kênh gật mới xuất final.
- `FINAL_DUYET`: đã xuất final và ảnh bìa. Không có nghĩa là đã đăng.
- `TAM_DUNG`: chủ kênh bảo dừng.
- `KHOA_CHO`: chưa tới lượt.

## Nhật Ký Thay Đổi (State Log)
