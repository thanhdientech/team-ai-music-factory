# QUY CHẾ & HƯỚNG DẪN LÀM NHẠC SUNO PREMIER **0 LƯỢT TẢI** (BẢO VỆ QUOTA NHÓM + ĐỦ 5 LỚP BẢN QUYỀN)

> **Dành cho toàn bộ các Team Kênh YouTube / Facebook dùng chung tài khoản Suno Premier**  
> *Áp dụng chính thức từ `02/12/2026` — Phiên bản `v1.2.1` (Zero-Download-Quota Mode)*

---

## 1. QUY TẮC VÀNG VỀ HẠN MỨC TẢI TRÊN TÀI KHOẢN SUNO PREMIER

1. **Hạn mức của gói Premier:**
   - **Credit tạo bài hát:** `10,000 credit / tháng` *(tạo nghe thử rất dư dả — mỗi lượt tạo 2 bài chỉ tốn 10 credit)*.
   - **Lượt tải chính thức trực tiếp trên Suno (Download WAV/MP3):** Chỉ có **`60 lượt / tháng` cho toàn bộ nhóm** → trung bình tối đa **`7–8 lượt / người / tháng`**.
   - **Lịch reset hạn mức:** Tự động reset lại đủ **`60/60` lượt vào `02:15` sáng ngày 29 hàng tháng** *(giờ Việt Nam, không cộng dồn sang tháng sau)*.
2. **NGHIÊM CẤM:**
   - **Không bấm nút Download trực tiếp trên Suno tràn lan** cho bài nghe thử, nhạc nền BGM nháp, video Facebook/TikTok, hoặc bài chưa chốt cuối cùng (tránh làm hết lượt tải của team/kênh khác).
   - **Mọi kịch bản tự động (`suno_vocal_batch.py`) bắt buộc bật mặc định chế độ `--metadata-only` (`zero_quota_mode: true`)** để tốn **`0/60` lượt tải** khi tạo nhạc!

---

## 2. TẢI NGOÀI QUA `usesuno.com` CÓ MẤT BẢN QUYỀN THƯƠNG MẠI KHÔNG?

**KHÔNG MẤT QUYỀN THƯƠNG MẠI — vì:**
- Quyền sở hữu thương mại của Suno (`ownership_reason = "subscribed"`) được máy chủ Suno **cấp ngay tại thời điểm bài hát được tạo trên gói trả phí**, **KHÔNG phụ thuộc** vào việc bạn có bấm nút Download trên Suno hay không.
- Tài khoản Suno Premier vẫn do team mình giữ email chính chủ + lưu trọn hóa đơn/biên lai thanh toán gói năm.
- Việc lấy **JSON sở hữu từ API Suno (`raw_clip_metadata.json`)**, **dữ liệu thanh toán (`raw_billing_snapshot.json`)** và **Aligned Lyrics khớp từng mili-giây (`aligned_lyrics.json`)** đều là thao tác **chỉ đọc (Read-Only) — tốn đúng `0` lượt tải**!
- Do đó, khi tải file âm thanh MP3 qua `https://usesuno.com/vi/tools/downloader/` và chạy lệnh gắn mã băm `SHA-256`, **team vẫn có đủ trọn bộ 5 lớp hồ sơ pháp lý** để lưu trữ & kháng cáo Content ID khi cần.

---

## 3. BẢNG PHÂN LOẠI NHANH CHO CÁC TEAM KÊNH

| Mục đích sử dụng bài hát | Cách tải bắt buộc | Số lượt Suno tiêu thụ | Lưu 5 lớp bản quyền? |
| :--- | :--- | :---: | :---: |
| **Nhạc nền BGM, nghe thử, demo, MV tặng, video Facebook/TikTok/Reels, kênh giai đoạn đầu** | Dán link `https://suno.com/song/<id>` vào **`https://usesuno.com/vi/tools/downloader/`** tải MP3 | **`0 / 60` lượt** | ✅ Có (vẫn lưu đủ JSON `subscribed` + Aligned Lyrics + `SHA-256` + Lời gốc) |
| **Bài hát chủ lực cần chất lượng WAV phòng thu không nén để đăng YouTube bật kiếm tiền / phân phối Spotify** | Chỉ tải trực tiếp trên Suno **sau khi đã nghe chọn kỹ bản hay nhất** và báo/giữ trong định mức nhóm | **`1 / 60` lượt** *(tối đa 7–8 lượt/người/tháng)* | ✅ Đầy đủ 100% (WAV gốc 1411 kbps) |

---

## 4. QUY TRÌNH 4 BƯỚC CHUẨN CHO MỌI TEAM KÊNH (TỐN `0/60` LƯỢT TẢI)

### Bước 1 — Cách ly Workspace & Đặt tên bài đúng chuẩn
- Mỗi kênh YouTube/Facebook bắt buộc tạo **1 Workspace riêng mang tên kênh** (`https://suno.com/create?wid=<workspace_id>`), tuyệt đối không tạo lẫn vào Workspace của kênh khác.
- Đặt tên bài theo chuẩn: `<TenKenh>_<Tap>_V<So>_<TenBai>` (ví dụ: `AnMusic_Ep03_V01_MuaChieuPhoNho`).

### Bước 2 — Tạo nhạc & Tự lưu Hồ sơ Bản quyền API (`0` lượt tải)
- Trong `config.json`, đặt `"zero_quota_mode": true` hoặc chạy lệnh với cờ `--metadata-only`:
  ```powershell
  python scripts/suno_vocal_batch.py --config config.json --songs songs.json --metadata-only
  ```
- Script sẽ tự động:
  1. Gõ lời tiếng Việt gốc vào Suno v6, kiểm tra `make_instrumental == False` và xác minh `ownership_reason == "subscribed"`.
  2. **KHÔNG bấm Unlock/Download của Suno (`0` lượt tải bị trừ)**.
  3. Tự lưu `raw_clip_metadata.json`, `raw_billing_snapshot.json`, `aligned_lyrics.json` (khớp từng mili-giây), `HUMAN_LYRICS_ORIGINAL.txt` và `CONTENT_ID_DISPUTE_READY_EN.txt`.
  4. Xuất sẵn file **`LINK_TAI_NHAC_0_QUOTA.txt`** chứa toàn bộ link bài hát đã chọn.

### Bước 3 — Tải file âm thanh ngoài (`0` lượt tải nhóm — Đã kiểm chứng thực tế!)

#### Cách 0 ⭐ (Dễ nhất cho cả team 7–8 người — Chrome Extension 1-Click Tải Nhạc + Khung Pháp Lý 5 Lớp `v1.4.0`, KHÔNG cần cài Python!)
Cả team chỉ cần cài **Chrome Extension `Suno 0-Quota Downloader (Team 17 v1.4.0)`** (tại `extensions/suno-zero-quota-downloader/` hoặc file ZIP ``extensions/suno-zero-quota-downloader/` (trong repo này)`):
1. Giải nén file `.zip` ra 1 thư mục cố định → mở `chrome://extensions/` → bật **Developer mode** → bấm **Load unpacked** chọn thư mục vừa giải nén *(nếu đã cài bản cũ chỉ cần bấm nút **Reload ↻**)*.
2. Đăng nhập sẵn tài khoản **Suno Pro/Premier** trên Chrome đó để Extension kéo được JSON chính chủ qua Suno Read-Only API (`0/60` lượt tải).
3. Mở Popup Extension → bấm **Quét tab Suno** (tự lấy link trên trang `suno.com` đang mở) hoặc **Nạp `.txt`** (`LINK_TAI_NHAC_0_QUOTA.txt`) / dán danh sách link → giữ tích **`☑ Tải kèm Khung Pháp Lý 5 Lớp (0 lượt Suno)`** (tùy chọn mở mục *Điền sẵn Chủ Kênh / Số Hóa Đơn Suno*) → bấm **`Tải Nhạc + Pháp Lý`** *(hoặc bấm nút **`Pháp lý`** nếu chỉ muốn xuất riêng bộ hồ sơ pháp lý cho bài đã tải sẵn)*.
4. Extension tự chạy ngầm toàn bộ các bước (kể cả tự tick hộp thoại lần đầu `Before You Download` → `Continue download`), tự xóa hậu tố `" - usesuno.com"` và xuất gọn vào `Downloads\Suno_0_Quota\`:
   - File âm thanh sạch (`WAV 48kHz` / `Original .m4a` / `MP3`).
   - Thư mục **`legal_evidence/<TenBai>_<songId>/`** gồm đủ **6 file pháp lý**: `01_raw_clip_metadata.json` (`ownership_reason = "subscribed"`), `02_raw_billing_snapshot.json` (`Premier Plan`, `is_active = true`), `03_aligned_lyrics.json` (nếu bài có lời), `04_HUMAN_LYRICS_ORIGINAL.txt`, `05_LEGAL_SUMMARY_PROOF.json` và `06_CONTENT_ID_DISPUTE_READY_EN.txt` (thư kháng cáo YouTube Content ID điền sẵn).
   - Nếu gặp CAPTCHA sẽ tự bật tab đó lên & tạm dừng để người dùng tự tick xác minh rồi bấm **Tiếp tục**.

#### Cách 1 (Tự động 1 lệnh CLI bằng Tool Team 17 `usesuno_auto_downloader.py` — cho máy render AI)
Tool tự mở **tab nền riêng** qua Omni-Browser Controller v3.0 (`--agent usesuno_dl_bot`, không đè tab đang dùng), tự dán link vào `https://usesuno.com/tools/downloader/`, bấm `Download options → Audio → chọn định dạng`, tự chuyển file vào `audio/`, chạy `ffprobe` + tính `SHA-256`, và hỗ trợ thêm cờ **`--with-legal`** (tải cả nhạc + 6 file pháp lý) hoặc **`--legal-only`** (chỉ kéo bộ pháp lý 5 lớp, `0/60` lượt Suno):

```powershell

# 1. Tải 1 bài lẻ WAV Lossless 48kHz + TỰ KÉO KÈM Khung Pháp Lý 5 Lớp (0/60 lượt Suno)
python scripts/usesuno_auto_downloader.py --profile "my_suno" --url "https://suno.com/song/<song_id>" --format wav --with-legal --out-dir "<ThuMucTap>\audio"

# 2. Chỉ kéo riêng Khung Pháp Lý 5 Lớp cho bài đã tải sẵn (0/60 lượt Suno)
python scripts/usesuno_auto_downloader.py --profile "my_suno" --url "https://suno.com/song/<song_id>" --legal-only --out-dir "<ThuMucTap>\audio"

# 3. Tải hàng loạt toàn bộ danh sách từ file LINK_TAI_NHAC_0_QUOTA.txt + Pháp Lý 5 Lớp + manifest SHA-256
python scripts/usesuno_auto_downloader.py --profile "my_suno" --links-file "<ThuMucTap>\LINK_TAI_NHAC_0_QUOTA.txt" --format original --with-legal --out-dir "<ThuMucTap>\audio" --manifest-out "<ThuMucTap>\audio\usesuno_manifest.json"
```
- **Chọn định dạng (`--format`):**
  - `wav` (`48 kHz / 1536 kbps`, ~35 MB/bài): tốt nhất cho dựng MV nhạc AI chất lượng phòng thu.
  - `original` (`.m4a` Opus `48 kHz`, ~3 MB/bài): nhanh & nhẹ nhất, giữ nguyên luồng gốc cho BGM YouTube/Reels.
  - `mp3`: tương thích mọi thiết bị, nhúng sẵn tiêu đề/lời/ảnh bìa.
- *(Lưu ý an toàn: nếu `usesuno.com` hiện CAPTCHA xác minh người thật, tool sẽ dừng sạch với trạng thái `blocked_captcha` để người dùng xác minh tay — không bao giờ tự vượt CAPTCHA).*

#### Chi tiết 7 bước bấm chuột & Selector chuẩn trên `usesuno.com/tools/downloader/` (cho AI Agent & người vận hành)
Khi AI Agent điều khiển trình duyệt qua **Omni-Browser Controller v3.0** (`http://127.0.0.1:8766`, profile `"my_suno"` / `"67"`) hoặc người dùng thao tác thủ công, phải thực hiện **đúng thứ tự 7 bước** sau (đã kiểm chứng thực tế `Exit code 0`):

| Bước | Hành động trên giao diện | Lệnh / Selector chuẩn (Omni-Browser v3.0) | Lưu ý chống bấm nhầm |
| :---: | :--- | :--- | :--- |
| **1** | **Mở tab nền riêng & vào trang tải** | `POST /session/acquire` (`profile="my_suno"`, `agent_id="usesuno_dl_bot"`, `mode="silent"`, `url="https://usesuno.com/tools/downloader/"`) → `navigate` (`active=False`) | Mở tab nền độc lập, **không đè tab người dùng** đang làm việc; dùng `_NO_PROXY_OPENER` (`ProxyHandler({})`) tránh lỗi `HTTP 400` khi Windows bật proxy. |
| **2** | **Dán link bài hát vào ô nhập** | `action="type"`, `selector="textarea"`, `value="https://suno.com/song/<uuid>"`, `clear=True` | Ô nhập link là thẻ **`textarea`** duy nhất (KHÔNG phải `<input>`). **Cấm dùng `eval`** vì Chrome MV3 CSP chặn `'unsafe-eval'`. |
| **3** | **Bấm nút lấy tùy chọn tải** | `action="click"`, `text="Download options"` | Sau khi bấm, nút chuyển sang `Loading…` khoảng `2–5 giây` để đọc metadata bài hát từ Suno. |
| **4** | **Chờ hiện khối nút `Audio` (và quét CAPTCHA)** | Gọi lặp `action="read_dom"` mỗi `1.5s` (tối đa `20s`) chờ trong `buttons` xuất hiện nút chứa cả `"audio"` + `"choose format"`. | Nếu thấy `verify you are human` / `captcha` / `turnstile` → **DỪNG NGAY (`blocked_captcha`)** để người dùng tự xác minh tay (tuyệt đối không vượt CAPTCHA). |
| **5** | **Bấm mở hộp thoại chọn định dạng** | `action="click"`, `text="CHOOSE FORMAT"` *(dự phòng: `text="Audio"`)* | Mở popup **`Choose an audio format`** gồm 3 lựa chọn: WAV, MP3 và Original. |
| **6** | **Bấm ĐÚNG dòng định dạng cần tải** | - **WAV (`48kHz / 1536kbps`):** `action="click"`, `text="Uncompressed for editing"`<br>- **MP3 (nhúng metadata/ảnh/lời):** `action="click"`, `text="Most compatible"`<br>- **Original (`.m4a` Opus `48kHz`, ~3 MB):** `action="click"`, `text="Original audio"` | **⛔ BẪY BẤM NHẦM CẦN TRÁNH:** Tuyệt đối **KHÔNG** click theo chữ `"MP3"` vì nút **WAV** có câu mô tả *"Faster than MP3"* → sẽ bấm nhầm sang WAV! Bắt buộc khớp đúng 3 cụm chữ mô tả duy nhất ở cột trái. |
| **6b** | **Xác nhận hộp thoại lần đầu (máy/profile mới)** | Nếu sau khi bấm định dạng xuất hiện popup **`Before You Download`** → tick checkbox **`Skip this notice next time`** rồi bấm **`Continue download`**. | Chỉ hiện **1 lần duy nhất** trên trình duyệt mới chưa từng tải qua `usesuno.com`. Cả Extension lẫn `usesuno_auto_downloader.py` đều tự xử lý bước này. |
| **7** | **Chờ tải xong, kiểm định & nhả khóa** | Theo dõi `~/Downloads` bỏ qua `.crdownload`/`.tmp`/`.part` → đợi dung lượng ổn định `0.8s` → bỏ hậu tố `" - usesuno.com"` chuyển sang `--out-dir` → chạy `ffprobe` + tính `SHA-256` → **`finally:`** gọi `POST /session/release` (`close_tab=True`, `detach=True`). | Luôn gọi `release` để đóng tab tạm & gỡ thanh `Chrome Debugger` (tránh lỗi tràn RAM `Aw, Snap! Out of Memory`). |

#### Cách 2 (Thủ công dự phòng qua `usesuno.com/tools/batch/` khi tải nhanh 20 bài 1 lần)
1. Mở file `LINK_TAI_NHAC_0_QUOTA.txt` và copy **toàn bộ danh sách link** `https://suno.com/song/<id>` (tối đa **20 link/lần**).
2. Mở trên Chrome (bật thêm **uBlock Origin Lite** để sạch quảng cáo):
   - **Tải hàng loạt 1 file `.ZIP`:** **https://usesuno.com/tools/batch/** → dán toàn bộ link (mỗi link 1 dòng) → chọn **Format: `Original`** *(xuất `.m4a` Opus 48kHz sạch gốc, còn nguyên thẻ `comment: made with suno; created=...; id=...`, nhẹ ~3 MB/bài)* hoặc **`WAV`** (`48kHz`) → chọn **Save As: `ZIP`** → bấm **`Download X as ZIP`**.
   - **Tải lẻ từng bài:** **https://usesuno.com/vi/tools/downloader/**.
   - *(Lưu ý thực tế: `usesuno.com` có thể hiện CAPTCHA xác minh người thật và yêu cầu **giữ tab mở sáng màn hình** trong lúc tạo ZIP — không khóa màn hình giữa chừng).*
3. Giải nén các file `.m4a` / `.wav` / `.mp3` vào thư mục `audio/` của tập video (hoặc để thẳng file `.zip` trong `Downloads` cho script giải nén tự động).

### Bước 3B — Mô hình Chạy Đêm 2 Ca (Không cần thức dậy giữa đêm!)
- **Ca đêm (AI tự chạy 100% lúc anh/team đi ngủ):** Sáng tác lời gốc → chạy `suno_vocal_batch.py --metadata-only` tạo 5–20 bài + lưu JSON `subscribed` + kéo Aligned Lyrics + vẽ đủ tranh bối cảnh & Thumbnail → xuất sẵn `LINK_TAI_NHAC_0_QUOTA.txt`.
- **Sáng dậy (chỉ mất đúng 20 giây bấm 1 nút!):** Dán danh sách link vào `https://usesuno.com/tools/batch/` bấm `Download as ZIP` → chạy Bước 4 bên dưới để AI tự gắn `SHA-256`, render toàn bộ video 1080p & QA.
- **Nếu muốn chạy đêm tự động 100% không cần bấm 20 giây buổi sáng:** Tách 1 gói **Suno Pro cá nhân riêng** để dùng đường tải WAV chính thức của Suno.
- **⛔ CẢNH BÁO CẤM DÙNG REPO BULK CŨ TRÊN ACC CHUNG:** Không chạy các script GitHub đời cũ (`SunoSync`, `suno_bulk_downloader`) trên tài khoản nhóm vì Suno v6 đã khóa `cdn1.suno.ai` (`HTTP 403`) và lệnh bulk `/convert_wav/` có nguy cơ đốt sạch `60/60` lượt tải của cả nhóm!

### Bước 4 — Gắn file audio, khóa `SHA-256` & Render Video 1080p bình thường
- Chạy 1 lệnh duy nhất để script tự nhận file MP3 trong `audio/`, đo `ffprobe`, tính mã băm `SHA-256`, cập nhật thư kháng cáo và hoàn thiện `tracks_manifest.json`:
  ```powershell
  python scripts/suno_vocal_batch.py --config config.json --songs songs.json --attach-external-audio
  ```
- Sau đó chạy dựng video & kiểm toán QA như bình thường:
  ```powershell
  python scripts/render_music_video.py --config config.json --mode segmented
  python scripts/qa_verify_release.py --config config.json
  ```

---

## 5. CHECKLIST 5 ĐIỂM BẮT BUỘC TRƯỚC KHI ĐĂNG (MỌI TEAM KÊNH)

- [ ] Đã kiểm tra không trừ oan lượt tải chính thức trên Suno (`Lượt tải còn lại` giữ an toàn cho cả nhóm).
- [ ] Đã lưu đủ thư mục `suno_copyright_evidence/<song_id>/` gồm: `raw_clip_metadata.json` (`ownership_reason = "subscribed"`), `raw_billing_snapshot.json`, `audio_sha256_ffprobe.json`, `HUMAN_LYRICS_ORIGINAL.txt` và `CONTENT_ID_DISPUTE_READY_EN.txt`.
- [ ] Đã điền thật hồ sơ dấu ấn con người `HUMAN_CREATIVE_PROOF.md` (`python scripts/init_human_proof.py --config config.json`).
- [ ] Khi upload YouTube Studio: **BẮT BUỘC tích `Nội dung đã thay đổi hoặc tổng hợp (AI) = Có`**.
- [ ] Nếu phân phối lên Spotify / Apple Music / TikTok qua RouteNote / DistroKid: **TUYỆT ĐỐI BỎ TÍCH `YouTube Content ID`** (tránh tự đánh gậy bản quyền chính kênh YouTube của team mình).
