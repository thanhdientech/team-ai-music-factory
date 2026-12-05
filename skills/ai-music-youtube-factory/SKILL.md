---
name: ai-music-youtube-factory
description: "Xây kênh nhạc AI Suno Pro/Premier: tự động tạo nhạc WAV, đồng bộ lời, edit video 1080p GPU, pháp lý 5 lớp & Team 4 Subagents."
group: "Sản Xuất Nhạc & Video AI"
---

# Nhà Máy Kênh Nhạc AI YouTube & Facebook (`ai-music-youtube-factory`)

<!-- JAVIS_TRIGGER_ARCHIVE_START -->
## Khi nào dùng (Triggers & Ngữ cảnh kích hoạt đầy đủ)

> Dùng kỹ năng này khi người dùng muốn xây dựng kênh nhạc AI kiếm tiền trên YouTube, Facebook, TikTok, Spotify bằng tài khoản Suno Pro/Premier chính chủ: sáng tác lời bài hát tiếng Việt, tự động điều khiển trình duyệt Chrome tạo nhạc trên Suno v6, tải WAV gốc kèm Aligned Lyrics đồng bộ từng mili-giây, đóng gói 5 lớp chứng cứ bản quyền pháp lý, dựng video Playlist/Single Full HD 1080p bằng FFmpeg GPU (hạt bụi nắng chống ảnh tĩnh, sóng nhạc FFT thật, thẻ Tracklist, phụ đề ASS), tạo Thumbnail chuẩn CTR, hoặc triển khai Team Antigravity 4 Subagents khép kín.
> TRIGGERS: "làm kênh nhạc AI", "lam kenh nhac ai", "nhạc suno", "nhac suno", "tạo nhạc suno tự động", "edit video nhạc", "video playlist 5 bài", "pháp lý nhạc suno", "kháng cáo content id suno", "team nhạc ai antigravity", "ai music youtube factory", "suno premier copyright".
<!-- JAVIS_TRIGGER_ARCHIVE_END -->

## 1. Bảng Điều Phối Tài Liệu & Công Cụ Trong Gói

| Hạng mục | Đường dẫn tương đối | Chức năng cốt lõi |
| :--- | :--- | :--- |
| **Quy trình sản xuất A–Z** | `../../references/01_QUY_TRINH_SAN_XUAT_NHAC_AI_A_Z.md` | 5 giai đoạn từ nghiên cứu ngách, viết lời, Suno v6, edit 1080p đến phát hành đa nền tảng |
| **Cẩm nang Pháp lý Suno 5 Lớp** | `../../references/02_PHAP_LY_BAN_QUYEN_SUNO_5_LOP.md` | ToS Suno thương mại, 5 lớp bằng chứng bản quyền, chống tự đánh Content ID, kịch bản kháng cáo YPP |
| **Hướng dẫn tạo Team Subagent** | `../../references/03_HUONG_DAN_TAO_TEAM_ANTIGRAVITY_SUBAGENT.md` | Cách cài đặt, cấu hình và điều phối 4 Subagents độc lập trên Antigravity |
| **Chống Bịa Đặt & iFixAi Audit** | `../../references/04_CHONG_BIA_DAT_VA_IFIXAI_AUDIT.md` | 5 Chốt Chặn chống ảo giác + Kiểm toán độc lập 5 trụ cột iFixAi (Apache 2.0) |
| **Bẻ Chất Giọng v1.2 & Edit Zero-OOM** | `../../references/05_KY_THUAT_BE_GIONG_VA_EDIT_ZERO_OOM.md` | Công thức Mẫu A (Nữ trầm khàn), Mẫu B (Cổ Phong), Mẫu C (Song ca Nam–Nữ), 5 bối cảnh & render `<200MB RAM` |
| **Quy Chế Tải 0-Quota (`MasterAudio` + Dự Phòng)** | `../../references/06_QUY_CHE_SUNO_0_LUOT_TAI_CHO_CAC_TEAM.md` | Chế độ `--metadata-only` + tải WAV/MP3 qua nguồn ngoài (`0/60` lượt Suno) + `--attach-external-audio` khóa SHA-256; lỗi ngoài → Flow Music (BGM) hoặc hỏi người dùng (nhạc có lời) |
| **Tool Điều Khiển Suno v6** | `../../scripts/suno_vocal_batch.py` | Tự tạo Workspace, nhập lời Lexical editor, tải WAV gốc, kéo Aligned Lyrics & lưu 5 lớp bản quyền |
| **Tool CLI Tải Nhạc 0-Quota v2.1** | `../../scripts/suno_zero_quota_downloader.py` | Tự động tải WAV 24-bit/M4A/MP3 320 qua `masteraudio.pro` + dự phòng `sunodownload.io` → `suno-down.com` (Omni-Browser v3.0, gom `01_Nhac_Audio/` + `02_Ho_So_Phap_Ly/` + `00_MUC_LUC_BAI_HAT.html`, `0/60` lượt Suno) |
| **Chrome Extension Tải 0-Quota v2.1 (1-Click)** | `../../extensions/suno-zero-quota-downloader/` | Tiện ích Chrome MV3 (`v2.1.0`): tải WAV 24-bit/M4A/MP3 320 qua `masteraudio.pro` + tự dự phòng nguồn ngoài, gom 2 ngăn `01_Nhac_Audio/` & `02_Ho_So_Phap_Ly/` khớp tên 1-1 (`<TenBai>_<id8>`), kéo Pháp Lý 5 Lớp (`0/60` lượt) & **DỪNG không tự tải trực tiếp Suno** |
| **Tool Edit Video 1080p GPU** | `../../scripts/render_music_video.py` | Ghép nhạc `-14 LUFS`, hạt bụi nắng `colorkey`, sóng nhạc FFT, Tracklist, phụ đề ASS & encode GPU/CPU |
| **Tool Tạo Thumbnail** | `../../scripts/build_thumbnail.py` | Xuất ảnh bìa YouTube `1280×720` độ tương phản cao, 0 đè nhân vật |
| **Tool Hồ Sơ Con Người** | `../../scripts/init_human_proof.py` | Tạo khung `HUMAN_CREATIVE_PROOF.md` lưu dấu ấn sáng tạo & kiểm duyệt thật của chủ kênh |
| **Tool Kiểm Toán iFixAi QA** | `../../scripts/qa_verify_release.py` | Chạy `ffprobe`, `volumedetect`, trích 5 frame PNG, check 5 lớp bản quyền & tự chấm Scorecard iFixAi A–F |
| **Cầu Trình Duyệt Chrome** | `../../tools/browser-bridge/` | Chrome Extension + Local WebSocket/HTTP Bridge (`:8765/:8766`) điều khiển Suno trực tiếp |

---

## 2. Quy Trình Thực Thi Chuẩn 5 Bước (Dây Chuyền Khép Kín)

1. **Bước 1 — Khởi tạo cấu hình kênh & danh sách bài hát:**
   - Sao chép `templates/config.example.json` thành `config.json` và `templates/songs.example.json` thành `songs.json`.
   - Khóa ngoại hình nhân vật Host (`UID01`) và sáng tác lời bài hát gốc (con người biên tập để có quyền tác giả phần lời).
2. **Bước 2 — Kết nối Chrome Extension & chạy Suno Pro/Premier tự động:**
   - Cài unpacked extension tại `tools/browser-bridge/extension/` vào profile Chrome đã đăng nhập Suno trả phí.
   - Chạy `tools/browser-bridge/server/start_bridge.bat` để bật Bridge `:8765/:8766`.
   - Chạy `python scripts/suno_vocal_batch.py --config config.json --songs songs.json` để tự động tạo Workspace riêng, nhập lời tiếng Việt, xác minh `make_instrumental == False`, tải WAV gốc, kéo Aligned Lyrics và đóng gói đủ 5 lớp chứng cứ bản quyền.
3. **Bước 3 — Vẽ tranh minh họa & Tạo Thumbnail:**
   - Sinh 1 ảnh 16:9 (`1920×1080`) cho mỗi bài giữ nhất quán nhân vật Host + 1 nền Thumbnail.
   - Chạy `python scripts/build_thumbnail.py --config config.json` và mở đọc ảnh kiểm duyệt bằng `read_file`.
4. **Bước 4 — Dựng & Render Video 1080p MP4:**
   - Chạy xem trước 1 khung hình: `python scripts/render_music_video.py --config config.json --preview` → mở đọc ảnh kiểm tra màu sắc gốc (không ám tím YUV, không ô vuông thiếu glyph).
   - Chạy render full: `python scripts/render_music_video.py --config config.json` (tự động chọn GPU `h264_nvenc` / `h264_qsv` / `h264_amf`, fallback `libx264`).
5. **Bước 5 — QA Độc Lập & Phát Hành An Toàn:**
   - Chạy `python scripts/qa_verify_release.py --config config.json` → kiểm `ffprobe`, đo âm lượng, mở đọc 5 frame PNG trích từ MP4 và kiểm đủ 5 lớp bản quyền.
   - Khi upload YouTube: bắt buộc bật **Nội dung đã thay đổi / AI = Có**. Khi phát hành RouteNote: **bỏ tích YouTube Content ID**.
