#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
usesuno_auto_downloader.py — Backward-compatible wrapper (v2.1.0).
usesuno.com ngừng hoạt động từ 03/12/2026 -> tự động chuyển tiếp sang suno_zero_quota_downloader.py
(MasterAudio.pro + dự phòng tự động SunoDownload.io -> Suno-Down.com, 0/60 lượt Suno).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import suno_zero_quota_downloader as _v2


def main():
    print(
        "[i] Lưu ý: usesuno.com đã ngừng hoạt động -> tự chuyển sang suno_zero_quota_downloader.py v2.1.0 "
        "(MasterAudio.pro + tự dự phòng nguồn ngoài, 0/60 lượt Suno).",
        flush=True,
    )
    _v2.main()


if __name__ == "__main__":
    main()
