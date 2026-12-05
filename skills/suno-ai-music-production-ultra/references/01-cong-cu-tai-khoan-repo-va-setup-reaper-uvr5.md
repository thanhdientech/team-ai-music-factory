# Phần Mềm, Repo GitHub, Tài Khoản & Cấu Hình Setup (UVR5, REAPER, VST3, Suno)

## Danh Sách Phần Mềm & Repo GitHub Chính Thức Cần Cài (Software & Official Repos)

| Phần mềm / Plugin | Repo GitHub / Link tải chính thức | Vai trò | Lưu ý bắt buộc |
| :--- | :--- | :--- | :--- |
| **UVR5 v5.6.0 (Ultimate Vocal Remover)** | `https://github.com/Anjok07/ultimatevocalremovergui/releases/tag/v5.6.0` | Tách Stem 2 Pass (`MDX-Net` + `Demucs`) | **BẮT BUỘC cài trên ổ `C:\`**. GPU AMD/Intel Arc dùng bản **DirectML**; NVIDIA dùng bản CUDA / Beta Roformer. |
| **REAPER (DAW)** | `https://www.reaper.fm/download.php` | Mix, căn nhịp BPM, gắn FX khử mùi AI, Render WAV/MP3 | Nhẹ, ổn định, hỗ trợ VST3 đầy đủ. |
| **TDR Nova (VST3 Free)** | `https://www.tokyodawn.net/tdr-nova/` | Dynamic EQ — Bước 1 Khử Mùi AI | Cài vào `C:\Program Files\Common Files\VST3\` rồi Re-scan. |
| **TDR Kotelnikov (VST3 Free)** | `https://www.tokyodawn.net/tdr-kotelnikov/` | Mastering Compressor kết dính bản phối | Đặt trên track `Master` sau TDR Nova. |
| **LoudMax (VST3 Free)** | `https://loudmax.blogspot.com/` (hoặc Splice) | Look-Ahead Limiter nâng độ lớn | Khóa trần đầu ra (`Out / Ceiling`) ở `-1.0 dB`. |
| **Youlean Loudness Meter 2 (VST3 Free)** | `https://youlean.co/youlean-loudness-meter/` | Đo chuẩn LUFS & True Peak | Đặt cuối cùng trên chuỗi FX `Master`. |
| **MuseScore (Free Open Source)** | `https://musescore.org/` | Soạn giai điệu MIDI sạch | Dùng cho sáng tác giai điệu gốc nạp vào REAPER/Suno. |
| **Waves VST3 Bundle (Tùy chọn trả phí)** | `https://www.waves.com/` | Mix nâng cao (`CLA Vocals`, `L1 Limiter`, `C1 Comp`, `DeEsser`, `H-Delay`, `Q10`, `Renaissance Bass`, `SoundShifter Pitch`) | Không bắt buộc — thay thế tốt bằng 4 VST miễn phí trên. |

## Tài Khoản Nền Tảng Web & Cách Kiếm Credit Miễn Phí (Accounts & Suno Pricing)

- **Suno AI (`https://suno.com/`):**
  - **Pro Plan (`$10/tháng` hoặc `$8/tháng` trả theo năm):** 2,500 credits/tháng (~500 bài), quyền thương mại, hàng đợi ưu tiên, tạo 10 bài cùng lúc.
  - **Premier Plan (`$30/tháng` hoặc `$24/tháng` trả theo năm):** 10,000 credits/tháng (~2,000 bài), quyền thương mại đầy đủ.
  - **Cảnh báo:** Gói Free chỉ dùng phi thương mại; mọi bài khai thác thương mại phải dùng lượt Download hợp lệ thuộc gói trả phí (không quay màn hình/rip stream).
  - **Kiếm thêm credit miễn phí:** Tham gia chấm điểm A/B 20 giây (`Đoạn A` vs `Đoạn B`) khi popup khảo sát của Suno hiện lên.
- **Google Gemini (`https://gemini.google.com/`) / ChatGPT:** Chuyển ý tưởng tiếng Việt sang Prompt tiếng Anh chuẩn nhạc lý.
- **BandLab Mastering (`https://www.bandlab.com/mastering`):** Tài khoản miễn phí dùng Master AI nhanh (4 preset `Universal / Fire / Clarity / Tape`).

## Cấu Hình REAPER Audio Device & Template 4 Track Chuẩn (REAPER Setup)

1. Mở `Options -> Preferences -> Audio -> Device`:
   - `Audio system`: **WASAPI (Windows 7/8/10/11/Vista)**
   - `Mode`: **Shared mode**
   - `Block size`: **512 samples**
   - `Input channels`: **2** · `Output channels`: **2** · tick **Enable**.
2. Lưu Project Template 4 track chuẩn: **`Master`** (mixer dưới cùng) + Track 1 **`BEAT`** + Track 2 **`Vocal`** + Track 3 **`Vox`** (bè/vocal phụ).
3. Cấu trúc thư mục mỗi bài hát: `01_Prompt_Lyrics/` · `02_Suno_Demo_Raw/` · `03_UVR5_Stems/` · `04_Reaper_Project/` · `05_Final_Master/`.
