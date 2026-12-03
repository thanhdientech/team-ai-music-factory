# HƯỚNG DẪN CÀI ĐẶT CHROME EXTENSION — SUNO 0-QUOTA DOWNLOADER + PHÁP LÝ 5 LỚP (TEAM 17 v1.4.0)

1. Giải nén file ZIP này ra 1 thư mục cố định (hoặc trỏ thẳng vào thư mục team-ai-music-factory/extensions/suno-zero-quota-downloader).
2. Mở Google Chrome (hoặc Edge / Cốc Cốc), vào thanh địa chỉ gõ:
   chrome://extensions/
3. Bật "Chế độ dành cho nhà phát triển" (Developer mode) ở góc trên bên phải.
4. Bấm "Tải tiện ích đã giải nén" (Load unpacked) -> chọn thư mục chứa file manifest.json.
   (Nếu đã cài bản v1.0 trước đó: chỉ cần bấm nút Reload ↻ ngay trên thẻ Extension).
5. Ghim (Pin) icon "Suno 0-Quota Downloader" lên thanh Chrome.

CÁCH DÙNG (TỐN 0/60 LƯỢT TẢI SUNO — KÈM TRỌN BỘ KHUNG PHÁP LÝ 5 LỚP):
- Để lấy đủ JSON ownership_reason="subscribed" & billing từ máy chủ Suno: chỉ cần đăng nhập sẵn tài khoản Suno trả phí trên Chrome đó.
- Mở Extension -> dán link (hoặc bấm "Quét tab Suno" / "Nạp .txt") -> giữ tích "Tải kèm Khung Pháp Lý 5 Lớp (0 lượt Suno)" -> bấm "Tải Nhạc + Pháp Lý" (hoặc bấm nút "Pháp lý" nếu chỉ muốn xuất riêng bộ hồ sơ pháp lý).
- Kết quả lưu gọn trong Downloads\Suno_0_Quota\:
  * <TenBai>.wav / .m4a / .mp3 (đã xóa hậu tố "- usesuno.com")
  * legal_evidence\<TenBai>_<id>\:
      01_raw_clip_metadata.json        (JSON gốc từ Suno có ownership_reason="subscribed")
      02_raw_billing_snapshot.json     (Xác nhận gói Suno Pro/Premier đang active)
      03_aligned_lyrics.json           (Lời bài hát khớp từng mili-giây nếu bài có lời)
      04_HUMAN_LYRICS_ORIGINAL.txt     (Bản ghi lời bài hát gốc kèm dấu thời gian UTC)
      05_LEGAL_SUMMARY_PROOF.json      (Hồ sơ tổng hợp pháp lý đầy đủ)
      06_CONTENT_ID_DISPUTE_READY_EN.txt (Thư kháng cáo YouTube Content ID tiếng Anh điền sẵn)
