# RokBot — tool tự động chơi Rise of Kingdoms (MuMu Player + ADB)

Bộ script Python nhỏ gọn, **chỉ điều khiển giả lập qua ADB** (không cần mở cửa sổ, không
chiếm chuột/bàn phím). Bot nhìn màn hình bằng template matching (OpenCV), nhận diện
"đang ở màn hình nào" rồi bấm nút tương ứng để tự chơi các vòng lặp trong game.

Đã được kiểm chứng trên chính giả lập của bạn:

| Thông số | Giá trị |
|---|---|
| Thiết bị | `emulator-5554` (MuMu Player, Android 15, API 35) |
| Game | `com.lilithgame.roc.gp` — Rise of Kingdoms, giao diện tiếng Việt |
| Độ phân giải ảnh chụp | 1280 × 720 (landscape) |
| Tốc độ chụp màn hình | ~0,35–0,5 s / ảnh |
| Tốc độ một lệnh chạm | ~50 ms |

---

## Bảng điều khiển và tác vụ bổ sung

Sau khi tạo mã tại máy tính, có thể quét QR bằng điện thoại rồi nhấn Kết nối. Không chia sẻ ảnh QR. Chọn thiết bị để xem 15 dòng gần nhất của tác vụ web. Chạy tác vụ mới sẽ thay nhật ký cũ. Khi thu hoạch định kỳ có thể chọn 10 phút, 1 giờ, 6 giờ hoặc 24 giờ và nghỉ 1, 3 hoặc 10 phút giữa các lượt.

- `python rokbot.py city harvest-wood` chỉ xem gỗ. Dùng `harvest-food` cho lương thực và `harvest-stone` cho đá. Thêm `--mode execute` để thu thật. Bot dừng nếu biểu tượng vẫn còn sau khi chạm. Biểu tượng biến mất chưa xác nhận số tài nguyên được cộng.
- `python rokbot.py campaign --battles 3` xem trạng thái. Thêm `--mode execute` để tự mở Báo Thù từ menu thành phố hoặc tiếp tục từ chiến dịch hay đội hình. Chọn 1, 3 hoặc 5 trận. Yêu cầu ảnh 1280×720. Dừng tại kết quả cuối, khi thua liên tiếp đến ngưỡng cấu hình (tối đa 3), sau 15 phút hoặc khi gặp trạng thái ngoài luồng. Dừng bot không hủy trận đã khởi động.

Mở http://127.0.0.1:8765 trên máy chạy MuMu và bấm **Tạo mã**. Trên điện thoại mở https://auto.hoantienmuasam.net và nhập 12 chữ số trong vòng 5 phút. Mỗi mã dùng một lần, tối đa 5 lần thử. Phiên tồn tại 12 giờ hoặc tới khi máy chủ khởi động lại. Chỉ ghép nối thiết bị tin cậy vì mỗi phiên có thể chạy tác vụ trên mọi giả lập được liệt kê. Chọn thiết bị để xem ảnh game cập nhật khoảng 2 giây một lần. Dùng **Dừng** trước khi đăng xuất nếu muốn kết thúc tác vụ. Thu hồi phiên trên máy tính không tự dừng bot.

Sau khi khởi động lại máy, mở PowerShell trong thư mục dự án và chạy `.\start_web.ps1`. Chỉ đưa cổng 8766 qua Cloudflare Tunnel. Cổng 8765 dành riêng cho máy chạy MuMu. Không chạy đồng thời tác vụ CLI hoặc `python dashboard.py` trên cùng máy ảo với tác vụ web.

- `python rokbot.py inspect` đọc bảng hiện tại và in đề xuất cho bản đồ, liên minh, bệnh viện, nhiệm vụ, rương, túi đồ, nghiên cứu và huấn luyện. Các đề xuất OCR chưa được xác minh trên từng tài khoản.
- `python rokbot.py city harvest` xem trước. Thêm `--mode execute` để thu tối đa 12 bong bóng lương thực, gỗ hoặc đá trong vùng nhìn thấy.
- `python rokbot.py work --seconds 86400 --interval 180 --mode execute` chỉ thu tài nguyên theo chu kỳ. Tạo file STOP để dừng. Nhãn Xây dựng là dấu hiệu tham khảo, chưa xác nhận số thợ rảnh.
- `python rokbot.py city build-mill --mode open` xem vị trí đặt Nhà máy gỗ. `python rokbot.py city hero --mode open` mở bảng EXP Tôn Tử. Để thực hiện, trở về thành phố trước rồi thay open bằng execute. Mỗi lượt có thể xây một nhà giá 100 lương thực hoặc dùng một sách 100 EXP tùy lệnh. Nếu nhận tap unverified, kiểm tra trong game trước khi chạy tiếp.

## Quản lý thành phố trên MuMu

Cài thư viện bằng `python -m pip install -r requirements.txt`. Mở thành phố tiếng Việt, để công trình trong vùng nhìn thấy. Đã thử ở 1280×720. Bot quy đổi ảnh 16:9 về kích thước này. Nếu đổi giao diện, kiến trúc hoặc mức zoom thì ảnh mẫu có thể không khớp. Giữ các ảnh PNG trong `shots` vì bot dùng chúng làm mẫu và dữ liệu kiểm thử.

```powershell
python rokbot.py city hall --mode open
python rokbot.py city mill --mode open
python rokbot.py city barracks --mode open
python rokbot.py city infantry --mode open
```

Chạy từng lệnh riêng. Đóng bảng trước khi chuyển công trình. Mặc định `preview` chỉ xem bước kế tiếp. Chế độ `open` mở bảng rồi dừng. Nếu thấy `ready`, kiểm tra chi phí và số quân trên màn hình. Chỉ khi muốn dùng tài nguyên, chạy lại cùng tác vụ với `--mode execute`. Ví dụ `python rokbot.py city infantry --mode execute` huấn luyện số quân đang chọn. Bot gửi tối đa một lần bấm nút thường rồi kết thúc. Kiểm tra kết quả trong game. OCR và nhận diện màu có thể sai. Tránh thao tác song song. Tạo file STOP để chặn bước kế tiếp.

### Tìm công trình cần nâng trước

Từ thành phố có Tòa thị chính trong tầm nhìn, chạy một trong hai lệnh sau.

```powershell
python rokbot.py city grow --mode open
python rokbot.py city grow-wall --mode open
```

`grow` ưu tiên Nhà máy gỗ. `grow-wall` ưu tiên Tường thành, sau đó theo yêu cầu Nhà Kết Giao nếu có. Khi chỉ còn một nhánh nhận diện được, cả hai lệnh đi theo nhánh đó. Bot ghép chữ dưới từng nút Đi với công trình tương ứng. Nếu không còn yêu cầu, đích có thể là chính Tòa thị chính.

Sau khi xem bảng, dùng đúng tên công trình đang mở với `--mode execute` nếu muốn tiêu tài nguyên. Ví dụ `python rokbot.py city social --mode execute` cho Nhà Kết Giao. Tên khác gồm `wall`, `mill`, `hall`. Với `wall` và `social`, cần chọn sẵn công trình hoặc mở bảng trước. Chạy trực tiếp `grow` hay `grow-wall` với `--mode execute` từ thành phố cho phép bot tự chọn đích và bấm tối đa một lần nâng cấp. Không chạy lại khi thấy `tap unverified` hoặc `confirmation pending` cho tới khi đã kiểm tra trong game. Bot không tự xác nhận hộp thoại và chưa theo dõi đến khi xây xong.

Nếu thấy `requirements`, kiểm tra điều kiện hiển thị trong game. Bot chưa tự xây công trình mới hay bổ sung tài nguyên. Các tác vụ `building`, `training`, `research` chỉ đề xuất theo chữ trên bảng đã mở, kể cả khi chọn execute. Nâng bậc quân và nghiên cứu mới thử bằng dữ liệu mô phỏng. Lệnh city chạy riêng với run và agent.

## 1. Tính năng

- **Tự đánh campaign (Con Đường Bảo Thủ)**: nhận thưởng → mở hộp thư AFK → bắt đầu
  trận → màn hình đội hình → bắt đầu đánh → màn hình thắng/thua → "TIẾP TỤC" /
  "TRANG CHÍNH" → quay lại vòng lặp.
- **Nhận thư (mail)**: mở menu → Thư → "Đọc và nhận tất" → bấm "XÁC NHẬN" cho từng
  hộp quà → đóng thư.
- **Tự xử lý popup**: quà AFK, "XÁC NHẬN" thưởng, thông báo, hồ sơ thống đốc, ưu đãi,
  hội thoại Cố Vấn, cảnh báo thoát nhiệm vụ, hộp thoại "Thoát trò chơi?" (luôn chọn
  **HỦY**), chế độ đặt công trình (bấm **X đỏ** để hủy).
- **Chống kẹt**: khi màn hình chưa khớp template (lúc đang đánh/animation) bot **chờ**
  chứ không bấm bừa; dừng bot nếu thua 3 trận liên tiếp để khỏi tiêu hao tài nguyên.
- **An toàn**: chỉ bấm vào nút tìm thấy bằng template (không bấm tọa độ mù), có
  `--dry-run` chỉ nhận diện không bấm, dừng bằng `Ctrl+C` hoặc tạo file `STOP`.
- **Ghi log** đầy đủ vào `logs/bot_YYYYMMDD-HHMMSS.log`, ảnh debug khi gặp màn hình lạ.

## 2. Cấu trúc thư mục

```
rok_tool/
├─ rokbot.py                # CLI chính: status / shot / run / analyze
├─ roklib/
│   ├─ adb.py               # gọi adb: screenshot, tap, swipe, keyevent
│   ├─ vision.py            # template matching (OpenCV) + annotate
│   ├─ screen.py            # phân loại màn hình -> state (victory, formation, ...)
│   └─ bot.py               # state machine + vòng lặp chạy bot
├─ templates/*.png          # 47 ảnh mẫu cắt từ chính giao diện game này
├─ shots/                   # ảnh chụp tham chiếu (để rebuild template) + ảnh debug
├─ tools/
│   ├─ build_templates.py   # dựng lại toàn bộ template từ ảnh trong shots/
│   └─ crop_template.py     # cắt nhanh 1 vùng ảnh thành template mới
├─ tests/test_bot.py        # 13 test offline (không cần giả lập)
├─ config.json              # serial, thời gian chờ, cooldown...
├─ requirements.txt
└─ chay_bot.bat             # bấm đúp để chạy bot trên Windows
```

## 3. Cách dùng nhanh

Yêu cầu: Python 3.10+ với `opencv-python`, `numpy`, `pillow` (máy bạn đã cài sẵn).
Chạy trong thư mục `rok_tool`:

```powershell
# Xem bot đang "nhìn" thấy gì (state + điểm template + ảnh chú thích)
python rokbot.py status

# Lưu ảnh màn hình hiện tại
python rokbot.py shot

# Chạy thử KHÔNG bấm gì cả (chỉ nhận diện)
python rokbot.py run --seconds 60 --dry-run

# Chạy thật, tối đa 10 phút / 400 bước
python rokbot.py run --seconds 600

# Dừng: tạo file STOP trong thư mục này, hoặc Ctrl+C
New-Item STOP -ItemType File
Remove-Item STOP

# Chọn thiết bị khác
python rokbot.py --serial emulator-5554 status
# hoặc đặt trong config.json -> "serial"
```

Kết thúc một lượt chạy, bot in bảng tóm tắt các hành động đã làm:

```
Tom tat hanh dong:
   popup_close            x2
   campaign_claim         x1
   afk_claim              x1
   campaign_start         x1
   formation_start        x1
   victory_continue       x1
```

`adb.exe` được tự tìm theo thứ tự: biến môi trường `ROK_ADB` → `adb` trên PATH →
adb của MuMu → Google Platform-Tools cài bằng WinGet (máy bạn: đường dẫn WinGet đã
được dùng thành công). Nếu chưa có thiết bị `emulator-5554`, bot thử
`adb connect 127.0.0.1:16384` (cổng ADB của MuMu).

## 4. Các màn hình được nhận diện

| state | Dấu hiệu template | Hành động |
|---|---|---|
| `victory` | banner "CHIẾN THẮNG" | bấm `TIẾP TỤC` |
| `defeat` | banner "THẤT BẠI" | bấm `TRANG CHÍNH`; thua 3 trận liên tiếp thì dừng |
| `formation` | nút `TRIỂN KHAI NHANH` | bấm `BẮT ĐẦU` (kể cả khi nút bị mờ) |
| `campaign` | tiêu đề "CON ĐƯỜNG BẢO THỦ" | bấm `NHẬN` nếu có, sau đó `BẮT ĐẦU` |
| `afk_reward` | "PHẦN THƯỞNG AFK" | bấm `NHẬN` |
| `advisor` | nhãn "Cố Vấn" | bấm mũi tên tiếp theo |
| `mail` | nút "Đọc và nhận tất" | bấm nhận tất cả |
| `popup_confirm` | nút `XÁC NHẬN` xanh | bấm xác nhận |
| `warning` | "CẢNH BÁO" (xác nhận thoát nhiệm vụ) | bấm `CÓ` |
| `exit_confirm` | "Thoát trò chơi?" | bấm `HỦY` (không bao giờ thoát game) |
| `offer` | "Thưởng Nạp Lần Đầu" | bấm X (hoặc Back) để đóng |
| `notice` | "BẢNG THÔNG BÁO" | bấm X |
| `profile` | "HỒ SƠ THỐNG ĐỐC" | bấm X |
| `placement` | nút X đỏ của chế độ đặt công trình | bấm X để hủy |
| `city` | nút búa xây dựng (góc dưới-trái) | bấm nút menu tròn |
| `city_menu` | nút "Bảo Thủ" trong thanh menu | bấm `Thư` → vào mail (có cooldown 90 s) |
| `popup` | nút X trên header sáng | bấm X |
| `unknown` | (không khớp gì) | chờ, không bấm gì |

Bảng đầy đủ nằm trong `roklib/screen.py` (`STATE_CHECKS`, `BUTTON_CHECKS`) và
`roklib/bot.py` (`Bot.step`).

## 5. Cấu hình (`config.json`)

```json
{
  "serial": "emulator-5554",
  "connect_addr": "127.0.0.1:16384",
  "package": "com.lilithgame.roc.gp",
  "threshold": 0.85,
  "poll_seconds": 0.9,
  "unknown_patience_seconds": 60.0,
  "run_seconds": 900,
  "max_steps": 400,
  "mail_cooldown_seconds": 90,
  "max_consecutive_defeats": 3
}
```

- `unknown_patience_seconds`: thời gian chờ trước khi ghi log nhắc khi màn hình chưa
  nhận diện được (đặt 60 s vì một trận đánh có thể kéo dài ~1 phút).
- `mail_cooldown_seconds`: sau khi đóng thư, không mở lại mail ngay trong khoảng này.
- `max_consecutive_defeats`: dừng bot khi thua liên tiếp chừng đó trận.

## 6. Cập nhật / thêm template

Game cập nhật giao diện, đổi ngôn ngữ hoặc đổi độ phân giải thì cần làm mới template.

```powershell
# Cắt một vùng ảnh bất kỳ thành template mới
python tools/crop_template.py shots/s20_city_now.png menu_thu 1082 634 1174 712
# -> templates/menu_thu.png ; sau đó thêm vào roklib/screen.py hoặc bot.py
# -> hoặc thêm vào CROPS trong tools/build_templates.py để tái tạo được từ đầu.
```

- Ảnh mẫu cắt từ ảnh chụp 1280×720 của chính máy này trong `shots/`.
- `python tools/build_templates.py` dựng lại toàn bộ `templates/` + ảnh contact sheet
  `shots/_template_sheet.png` để xem nhanh tất cả mẫu.
- `python rokbot.py analyze shots/<file>.png` để xem điểm của mọi template trên một ảnh.

## 7. Kiểm thử

```powershell
python -m unittest discover -s tests -v
```

13 test offline: phân loại đúng 20 ảnh màn hình mẫu, kiểm tra đủ file template, mô
phỏng flow thắng/đội hình/campaign/mail/cảnh báo/thoát game, dry-run không bấm,
file STOP dừng bot, thua 3 trận liên tiếp thì dừng, cooldown mail, không bấm BACK
bừa khi màn hình đang là cảnh đánh nhau.

## 8. Những gì đã chạy thật trên giả lập (log 01:09–01:11)

```
state=victory     -> tap TIẾP TỤC
state=formation   -> tap BẮT ĐẦU
state=unknown     -> chờ ~60 s (đang đánh nhau, không bấm gì)
state=defeat      -> tap TRANG CHÍNH
state=campaign    -> tap NHẬN
state=afk_reward  -> tap NHẬN
state=campaign    -> tap BẮT ĐẦU
state=formation   -> tap BẮT ĐẦU
```

## 9. Hạn chế / lưu ý

- **Báo lỗi trực tiếp cho trợ lý (không còn Codex):** khi AUTO gặp lỗi, bot ghi một thư mục vào
  `%LOCALAPPDATA%\RokBot\inbox\<thời gian>-<máy>-<id>` gồm `report.json` (máy, lý do, thời điểm,
  revision), `screen.png` (ảnh chẩn đoán, đã che dải chat) và `state.txt` (`moi` → `dang_xem` →
  `da_sua`). Web hiển thị các lỗi gần nhất trong mục **Hộp thư lỗi · báo trực tiếp cho trợ lý**
  (đọc qua `/api/status`, ảnh qua `/api/error_image`, đánh dấu đã xử lý qua `POST /api/errors`).
  Không có tiến trình con hay phiên Codex nào được tạo; bot vẫn tiếp tục công việc khác sau khi ghi
  lỗi. Trợ lý đọc hộp thư khi có lượt làm việc, chưa tự đánh thức trợ lý ngoài lượt.
- **Nút nâng cấp theo chủ đề sự kiện:** nút mũi tên nâng Tòa thị chính có thể đổi sang màu vàng
  ("Thời kỳ đồ sắt"). Bot nhận diện thêm mẫu vàng (`shots/theme_upgrade_arrow.png`) bên cạnh mũi
  tên xanh chuẩn, và tự mở lại thanh menu thành phố nếu nó bị thu gọn khi đang chọn công trình
  (có giới hạn số lần thử để không lặp vô hạn).
- **Hồi phục bảng tài năng:** nếu AUTO gặp bảng tài năng hoặc hộp thoại xác nhận kế hoạch dở dang,
  bot bấm HỦY (không bấm XÁC NHẬN/DÙNG) rồi đóng bảng để tiếp tục việc khác; không còn dừng AUTO
  chờ kiểm tra thủ công.
- Tool là automation theo ảnh mẫu cho giao diện tiếng Việt 1280×720 này; game đổi
  giao diện thì phải chỉnh template như mục 6.
- Bot chưa tự nâng cấp tướng / mua trang bị để thắng màn khó; giai đoạn 13 hiện tại
  đội hình của bạn thua lặp lại nên bot sẽ tự dừng sau 3 trận thua liên tiếp.
- Không tự bấm các bong bóng tài nguyên trong thành (đã thử: chúng mở luồng đặt
  công trình / nâng cấp, dễ tiêu tốn tài nguyên nên tool chủ động bỏ qua).
- Dùng tool tự động có thể vi phạm điều khoản của game và có rủi ro bị khóa tài
  khoản; bạn tự cân nhắc trước khi chạy thời gian dài.

## Dữ liệu cần có khi cài trên máy khác

Bản mã nguồn này dùng ảnh mẫu trong thư mục `shots/` ở cùng cấp với `rokbot.py`. Chép thư mục đó từ máy đang chạy RokBot trước khi bật AUTO hoặc chạy các kiểm thử nhận diện ảnh. Ảnh toàn màn hình có thể chứa nội dung trò chuyện và thông tin tài khoản nên được giữ riêng trên máy gốc.

Cấu hình đường hầm, dữ liệu đăng nhập, nhật ký và ảnh chẩn đoán cũng được giữ riêng. Kiểm tra lại serial và tên gói Android trong `config.json` trước khi chạy trên máy khác.
