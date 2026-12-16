# Gõ Giọng Nói TBTV

Giữ một phím, nói tiếng Việt, thả ra: chữ được dán vào ô đang gõ (Zalo, ghi chú, Excel, phần mềm bán hàng…).

## Tải về

| Máy của anh chị | Bấm để tải |
|---|---|
| Windows 10, 11 (64-bit) | [GoGiongNoi-Windows-Setup.exe](https://github.com/TayBac-TV/go-giong-noi/releases/latest/download/GoGiongNoi-Windows-Setup.exe) |
| Mac chip M1, M2, M3… (macOS 14 trở lên) | [GoGiongNoi-Mac-AppleSilicon.dmg](https://github.com/TayBac-TV/go-giong-noi/releases/latest/download/GoGiongNoi-Mac-AppleSilicon.dmg) |
| Mac chip Intel (macOS 14 trở lên) | [GoGiongNoi-Mac-Intel.dmg](https://github.com/TayBac-TV/go-giong-noi/releases/latest/download/GoGiongNoi-Mac-Intel.dmg) |

Không biết Mac chip gì: bấm hình quả táo góc trên bên trái → **Giới thiệu về máy Mac này**, xem dòng **Chip** (Apple M…) hay **Bộ xử lý** (Intel).

## Cài trên Windows
1. Mở file `.exe` vừa tải.
2. Nếu hiện bảng xanh "Windows đã bảo vệ PC của bạn": bấm **Thông tin thêm (More info)** → **Vẫn chạy (Run anyway)** (do phần mềm nội bộ chưa mua chứng thư ký số).
3. Bấm **Next** → **Install** → **Finish**. Phần mềm tự mở.

## Cài trên Mac
1. Mở file `.dmg`, kéo **GoGiongNoi** vào thư mục **Applications**.
2. Mở GoGiongNoi. Máy báo không xác minh được thì bấm **Xong**, vào **Cài đặt hệ thống → Quyền riêng tư & Bảo mật**, kéo xuống bấm **Vẫn mở**.
3. Cũng trong **Quyền riêng tư & Bảo mật**, bật cho GoGiongNoi 3 quyền: **Micrô**, **Trợ năng**, **Giám sát đầu vào**.
4. Thoát hẳn rồi mở lại phần mềm.

## Cách dùng
1. Đợi cửa sổ báo **Sẵn sàng**.
2. Bấm chuột vào ô muốn gõ chữ.
3. **Giữ Ctrl phải** (Mac: **Option phải**), nói, rồi **thả ra**. Chữ hiện sau khoảng 1 giây.
4. Đóng cửa sổ chỉ là thu nhỏ; muốn tắt bấm **Thoát hẳn**.

**Đọc lại trước khi gửi cho khách.** Máy hay nghe nhầm tên riêng, tên sản phẩm và số tiền. Từ nào nhầm mãi thì bấm **Sửa từ hay nhầm** và thêm một dòng `nghe nhầm => viết đúng`.

## Giọng nói được xử lý ở đâu
**Ngay trên máy của anh chị.** Phần mềm không gửi âm thanh hay chữ lên mạng, không lưu file ghi âm, nhật ký không chứa nội dung đã nói. Câu chữ đã nhận được lưu trong file lịch sử trên chính máy đó; bấm **Xem lịch sử** để mở, muốn xoá thì xoá các dòng rồi lưu lại. Rút mạng vẫn dùng được. (Chữ sau khi dán vào Zalo, email… thì đi theo ứng dụng đó.)

Chỉ dùng để đọc ghi chú và tin nhắn của chính mình. Phần mềm không ghi âm cuộc gọi.

---
Bộ nhận dạng: [viet-asr](https://huggingface.co/coflar-ai/viet-asr) (giấy phép Apache-2.0), chạy bằng [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) (Apache-2.0).
