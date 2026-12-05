# HƯỚNG DẪN CÀI ĐẶT CHROME EXTENSION — SUNO 0-QUOTA DOWNLOADER + PHÁP LÝ 5 LỚP (TEAM 17 v2.0.0)

## ĐIỂM MỚI TRONG BẢN v2.0.0:
- Thay thế hoàn toàn usesuno.com (đã ngừng hoạt động từ 03/12/2026) bằng nguồn chính:
  1. MasterAudio.pro (https://masteraudio.pro/tools/suno-downloader) — tải WAV 24-bit/48kHz, M4A, MP3 320.
  2. Tự động chuyển dự phòng sang nguồn ngoài khác: SunoDownload.io -> Suno-Down.com nếu nguồn chính gặp lỗi.
- KHÓA CỨNG QUY TẮC 0/60 LƯỢT SUNO: Nếu toàn bộ các nguồn tải bên ngoài đều lỗi -> DỪNG LẠI và báo lỗi,
  TUYỆT ĐỐI KHÔNG tự tải trực tiếp chính chủ từ suno.com (giữ nguyên quota tải tháng cho nhạc chính thức).
- Tự động lấy tên bài gốc từ trang nguồn và đổi tên file sạch (bỏ tiền tố "MAP-").
- Quét tab Suno hỗ trợ cả trang bài lẻ (/song/<uuid>) lẫn Workspace (?wid=...) và Library.

## CÀI ĐẶT / CẬP NHẬT TRÊN CHROME:
1. Mở Google Chrome (hoặc Edge / Cốc Cốc), vào thanh địa chỉ gõ:
   chrome://extensions/
2. Nếu đã cài bản v1.x trước đó: bấm nút Reload (↻) ngay trên thẻ "Suno 0-Quota Downloader (Team 17)"
   và xác nhận cấp quyền host mới (masteraudio.pro, sunodownload.io, suno-down.com) nếu Chrome hỏi.
3. Nếu cài mới lần đầu:
   - Bật "Chế độ dành cho nhà phát triển" (Developer mode) ở góc trên bên phải.
   - Bấm "Tải tiện ích đã giải nén" (Load unpacked) -> chọn thư mục:
     <thu_muc_repo>\extensions\suno-zero-quota-downloader
   - Ghim (Pin) icon "Suno 0-Quota Downloader" lên thanh công cụ Chrome.

## CÁCH DÙNG (TỐN 0/60 LƯỢT TẢI SUNO — KÈM TRỌN BỘ KHUNG PHÁP LÝ 5 LỚP):
- Mở Side Panel -> dán link (hoặc bấm "Quét tab Suno" / "Nạp .txt")
- Chọn định dạng: WAV (24-bit/48kHz), M4A (nhanh nhất), hoặc MP3 320.
- Chọn Nguồn tải ngoài: mặc định "Tự động: MasterAudio -> SunoDownload -> SunoDown".
- Tích hoặc bỏ tích "Tải kèm Khung Pháp Lý 5 Lớp (0 lượt Suno)" tùy nhu cầu thử nghiệm hay sản xuất.
- Bấm "Tải Nhạc + Pháp Lý" (hoặc "Bắt đầu tải (0 lượt)").
- Kết quả tự gom gọn theo cấu trúc 2 ngăn khớp 1-1 trong Downloads\<Thư_mục_của_bạn>\:
  * 01_Nhac_Audio\<TenBaiGoc>_<id8>.wav / .m4a / .mp3 (bỏ tiền tố MAP-, có mã id8 chống trùng "(1)")
  * 02_Ho_So_Phap_Ly\<TenBaiGoc>_<id8>\ (nếu tích Pháp Lý 5 Lớp, khớp tên 1-1 với file nhạc):
      00_HO_SO_PHAP_LY_XEM_NHANH.html
      01_raw_clip_metadata.json
      02_raw_billing_snapshot.json
      03_aligned_lyrics.json
      04_HUMAN_LYRICS_ORIGINAL.txt
      05_LEGAL_SUMMARY_PROOF.json
      06_CONTENT_ID_DISPUTE_READY_EN.txt
