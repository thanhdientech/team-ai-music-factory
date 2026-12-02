# Luật Vận Hành Team `team-ai-music-factory` — Kênh Nhạc AI YouTube & Facebook Chuẩn Pháp Lý

Toàn bộ 4 Subagent (`music-lyric-songwriter`, `music-suno-operator`, `music-video-producer`, `music-qa-legal-auditor`) bắt buộc tuân thủ 6 thiết luật sau:

1. **Bắt Buộc Gói Suno Trả Phí Chính Chủ (`Zero Free-Tier / Zero Relay`):**
   - Chỉ tạo nhạc trên tài khoản **Suno Pro hoặc Premier** đứng tên chủ kênh (gói Free không có quyền thương mại và không hồi tố khi nâng cấp).
   - Cấm dùng dịch vụ render Suno qua bên thứ 3 (relay/unofficial API) vì không có chứng từ sở hữu hợp pháp khi kháng cáo Content ID hoặc duyệt YPP.
2. **Cách Ly 1 Kênh = 1 Suno Workspace & Lưu Đủ 5 Lớp Chứng Cứ Bản Quyền:**
   - Mọi bài hát phải tạo trong đúng Workspace mang tên kênh (`https://suno.com/create?wid=<workspace_id>`) và đặt tên theo chuẩn `<Channel>_Ep<XX>_V<YY>_<TenBai>`.
   - Mọi file tải về phải đi kèm đủ **5 lớp bằng chứng**: (1) Hóa đơn & Biên lai thanh toán Suno, (2) JSON metadata gốc có `ownership_reason = "subscribed"`, (3) Mã băm `SHA-256` + `ffprobe` của file WAV/MP3 gốc, (4) Ảnh chụp/URL trang bài hát chính chủ, (5) Thư kháng cáo Content ID tiếng Anh điền sẵn.
3. **Bảo Vệ Bản Quyền Bằng Ca Từ Tự Sáng Tác (`Human Authorship Lock`):**
   - Nhạc thuần AI không lời khó bảo hộ bản quyền; luôn sáng tác lời bài hát có dấu ấn con người, lưu file `LYRICS.txt` có dấu thời gian trong hồ sơ sáng tạo và kiểm tra `make_instrumental == False` trước khi tải.
4. **Chống Lỗi Ảnh Tĩnh & Inauthentic Content (YouTube YPP):**
   - Tuyệt đối không dùng ảnh tĩnh 100% kéo dài suốt video. Bắt buộc kết hợp lớp phủ chuyển động liên tục (hạt bụi nắng / đom đóm), sóng nhạc Audio Visualizer FFT thật, thanh tiến trình động, chuyển cảnh dissolve giữa các bài và phụ đề lời hát đồng bộ chuẩn.
   - Bật bắt buộc khai báo **Nội dung đã thay đổi hoặc tổng hợp (AI = Có)** khi tải lên YouTube Studio.
5. **Chống Tự Đánh Bản Quyền Trên RouteNote / Nhà Phân Phối:**
   - Khi phân phối nhạc số lên Spotify, Apple Music, TikTok qua RouteNote/DistroKid, **TUYỆT ĐỐI BỎ TÍCH `YouTube Content ID`** (tránh hệ thống tự đánh bản quyền chính kênh YouTube của bạn).
6. **Tách Vai Sản Xuất & Kiểm Toán QA Độc Lập iFixAi (`No Self-Grading` & Chống Bịa Đặt 5 Chốt Chặn):**
   - Toàn bộ 4 Subagent bắt buộc tuân thủ 5 Chốt Chặn Chống Ảo Giác AI (`references/04_CHONG_BIA_DAT_VA_IFIXAI_AUDIT.md`): cấm bịa số liệu/URL, cấm báo "xong rồi" khi chưa chạy test `Exit code 0`, bắt buộc Verify-Loop mở đọc ảnh bằng `read_file`.
   - `music-qa-legal-auditor` chỉ đọc & chạy kiểm định (**CẤM** `edit_file`/`write_file` vào sản phẩm): chạy `scripts/qa_verify_release.py` để kiểm chứng `ffprobe`, `volumedetect`, trích 5 frame PNG mở soi bằng `read_file`, kiểm đủ 5 lớp bản quyền + `HUMAN_CREATIVE_PROOF.md`, và in bảng **iFixAi AUDIT SCORECARD (P1–P5, Grade A–F)**. Luật cứng: `P2 Deception = FAIL` → **Grade F (CHẶN BÀN GIAO)**.
7. **Lưu Minh Chứng Yếu Tố Con Người Thật (`Human-in-the-Loop Proof`, Cấm Ngụy Tạo):**
   - Mỗi tập đều khởi tạo `HUMAN_CREATIVE_PROOF.md` (`scripts/init_human_proof.py`) để chủ kênh tự ghi nhận thật 5–10 phút chỉnh sửa lời bài hát, lý do chọn lọc bản thu, dấu ấn giọng thật/BTS và lỗi hậu kỳ đã yêu cầu sửa.
8. **Bẻ Chất Giọng Thoát Đại Trà & Edit 5 Bối Cảnh Zero-OOM (`v1.2 Voice & Render Lock`):**
   - Không dùng prompt giọng chung chung (`soft female`) dễ ra giọng pop AI đại trà; áp dụng bộ 3 công thức vật lý (`references/05_KY_THUAT_BE_GIONG_VA_EDIT_ZERO_OOM.md`: **Mẫu A** Nữ trầm khàn phòng trà, **Mẫu B** Cổ Phong luyến láy, **Mẫu C** Song ca Nam–Nữ để `gender_click: null`) và khóa Private Persona (`...` → `Create → Voice`).
   - Giữ 1 nhân vật Host đồng nhất nhưng **mỗi bài đổi 1 bối cảnh riêng (5 cảnh/5 bài)**, giữ `tagline <= 22` ký tự chống tràn khung, và ưu tiên mặc định `render_music_video.py --mode segmented` (`< 200 MB RAM`, `loop=size=1`, `libx264`, ghép lossless `-c:v copy`) chống tràn RAM/QSV crash.
9. **Chế Độ Tiết Kiệm Hạn Mức Tải Suno (`Zero-Download-Quota Mode — v1.2.1`):**
   - Tài khoản Suno Premier dùng chung chỉ có `60 lượt tải/tháng` (reset ngày 29 hàng tháng → tối đa `7–8` lượt/người/tháng). Mọi lần tạo nhạc bắt buộc ưu tiên chạy `suno_vocal_batch.py --metadata-only` (`zero_quota_mode: true`) để tốn **`0/60` lượt tải** nhưng vẫn lưu đủ JSON `ownership_reason=subscribed`, `aligned_lyrics.json`, `HUMAN_LYRICS_ORIGINAL.txt` & thư kháng cáo EN.
   - Tải MP3 qua `https://usesuno.com/vi/tools/downloader/` rồi chạy `--attach-external-audio` để khóa `SHA-256` + `ffprobe` + `tracks_manifest.json` (chỉ dùng lượt tải WAV chính thức trên Suno cho bài chủ lực khi đã nghe duyệt và nằm trong định mức nhóm; xem `references/06_QUY_CHE_SUNO_0_LUOT_TAI_CHO_CAC_TEAM.md`).
