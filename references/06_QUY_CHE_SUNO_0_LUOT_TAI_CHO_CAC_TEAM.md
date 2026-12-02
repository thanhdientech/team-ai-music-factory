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

### Bước 3 — Tải file MP3 ngoài (`0` lượt tải nhóm)
1. Mở file `LINK_TAI_NHAC_0_QUOTA.txt` (hoặc copy link `https://suno.com/song/<id>` của bản anh em nghe ưng nhất).
2. Dán link vào: **https://usesuno.com/vi/tools/downloader/** để tải file `.mp3` về máy.
3. Chép các file `.mp3` vào thư mục `audio/` của tập video và đặt tên khớp theo danh sách trong `LINK_TAI_NHAC_0_QUOTA.txt` (ví dụ: `AnMusic_Ep03_V01_MuaChieuPhoNho.mp3` — hoặc đặt tiền tố `01_...mp3`, `02_...mp3`).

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
