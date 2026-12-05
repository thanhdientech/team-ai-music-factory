# Hậu Kỳ Chuyên Nghiệp: Tách Stem UVR5 2-Pass, 3 Bước Khử Mùi AI, BandLab Mastering & Xuất File REAPER

🎚️ Tài liệu bổ sung · Tách stem UVR5

## Tách Nhạc Với UVR5 — Quy Trình 2 Pass

Kết hợp 2 model khác nhau trong Ultimate Vocal Remover (UVR5) để có bộ stem sạch nhất: MDX-Net tách vocal/nhạc nền trước, sau đó Demucs tách tiếp nhạc nền thành từng nhạc cụ riêng.

        PASS 1

#### Tách chính với MDX-Net

            Choose Process Method
            MDX-Net

            Model
            Kim_Vocal_2 hoặc MDX23C

Hai model cho vocal sạch và ít artifacts nhất.

            Segment Size
            256 hoặc Auto

Giúp AI phân tích ngữ cảnh không gian tốt hơn.

            Overlap
            4 hoặc 8

Càng cao càng giảm hiện tượng giật pha/sột soạt ở ranh giới khung hình, dù thời gian render lâu hơn.

        ▶

Chọn cả **Save Vocals** và **Save Instrumental** → Bấm **Start Processing**.

        PASS 2

#### Tách đa nhạc cụ (Drums, Bass...) với Demucs

            Choose Process Method
            Demucs

            Model
            htdemucs_ft

Model fine-tuned tối ưu nhất cho dải trầm và nhạc cụ gõ.

            Stem Selection
            All Stems

Vocal, Drums, Bass, Other.

            Shifts
            2 hoặc 4

Tăng số lần quét không gian stereo để giảm hiện tượng biến dạng âm thanh.

            Overlap
            0.25

        ▶

Bấm **Start Processing** để bắt đầu tách.

---

## Cheatsheet 3 Bước Khử Mùi AI Bằng 4 VST3 Miễn Phí Trong REAPER (Anti-AI Mixing Chain)

Chuỗi plugin miễn phí chuẩn hóa: **`TDR Nova`** (`tokyodawn.net/tdr-nova/`) → **`TDR Kotelnikov`** (`tokyodawn.net/tdr-kotelnikov/`) → **`LoudMax`** (`loudmax.blogspot.com/`) → **`Youlean Loudness Meter 2`** (`youlean.co/youlean-loudness-meter/`).

### Bước 1 — Cắt Tần Số Rác & Đè Cộng Hưởng Chói Kiểu AI Với TDR Nova (Dynamic EQ)
- Gắn `VST3: TDR Nova` trên track **`BEAT`** (và nhẹ trên `Master`):
  - Bật **`HP` (High-Pass)** cắt gọn dải siêu trầm thừa dưới **`~30 Hz`**.
  - Bật **`LP` (Low-Pass)** làm mượt dải cao chói/sạn kim loại AI trên **`~16–18 kHz`**.
  - Dùng `Band I–IV` chế độ Dynamic EQ đè nhẹ vùng mid-low đục (`200–400 Hz`) và vùng gắt (`2–5 kHz`) để mở không gian rõ cho Vocal.

### Bước 2 — Nén Kết Dính & Chặn Đỉnh An Toàn Với TDR Kotelnikov + LoudMax (Master Glue & Limiter)
- Gắn **`VST3: TDR Kotelnikov`** trên track **`Master`** để nén nhẹ kết dính (glue) beat và vocal mượt tự nhiên.
- Gắn **`VST3: LoudMax`** ngay sau Kotelnikov: kéo **`Thresh`** đạt độ lớn mong muốn và **khóa trần đầu ra (`Out / Ceiling`) cứng ở `-1.0 dB`**.

### Bước 3 — Kiểm Chuẩn Độ Lớn Với Youlean Loudness Meter 2 (LUFS & True Peak Verification)
- Đặt **`VST3: Youlean Loudness Meter 2`** ở vị trí **CUỐI CÙNG** trên track **`Master`**.
- Nghe qua đoạn cao trào (Chorus) và đối chiếu chuẩn:
  - **`Integrated LUFS`:** mục tiêu **`-12` đến `-14 LUFS`** (mẫu chuẩn khóa học: `-12.2 LUFS` Integrated, `-11.6 LUFS` Short Term, `10.7 LU` Loudness Range).
  - **`True Peak Max`:** bắt buộc **`<= -1.0 dB`** để chống méo vỡ tiếng trên YouTube/Spotify.

## Master AI Nhanh Với BandLab Mastering (Online AI Mastering)

- Truy cập `https://www.bandlab.com/mastering`, tải bản mix lên và thử 4 preset:
  - **`Universal`**: cân bằng tổng thể đa thể loại.
  - **`Fire`**: tăng lực punch, độ sáng và độ nổi bật (thường dùng cho Pop/Ballad hiện đại).
  - **`Clarity`**: làm trong và sắc nét dải mid-high.
  - **`Tape`**: thêm độ ấm analog giảm cảm giác kỹ thuật số.
- Luôn dùng nút A/B **`Original / Mastered`** để so sánh trước khi xuất file.

## Thông Số Xuất File Chuẩn Trên REAPER (REAPER Render to File Settings)

- `File -> Render`:
  - `Source`: **`Master mix`** · `Bounds`: **`Entire project`**
  - `Sample rate`: **`44100 Hz`** (nhạc số) hoặc **`48000 Hz`** (ghép video YouTube) · `Channels`: **`Stereo`**
  - Lưu trữ gốc/phân phối: **`WAV (24-bit PCM)`**
  - Nghe nhanh/gửi demo: **`MP3 (encoder by LAME)` · `Constant bitrate (CBR)` · `320 kbps`**
