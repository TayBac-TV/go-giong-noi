# -*- mode: python ; coding: utf-8 -*-
# Đóng gói bằng: pyinstaller --noconfirm GoGiongNoi.spec  (chạy được trên Windows và macOS)
import sys
from PyInstaller.utils.hooks import collect_all, collect_submodules

datas = [("models/vietasr/int8", "models/vietasr/int8")]
binaries, hidden = [], collect_submodules("pynput")
d, b, h = collect_all("sherpa_onnx")
datas, binaries, hidden = datas + d, binaries + b, hidden + h

a = Analysis(["src/gogiong.py"], binaries=binaries, datas=datas, hiddenimports=hidden,
             excludes=["matplotlib", "scipy", "torch"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="GoGiongNoi", console=False, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, name="GoGiongNoi", upx=False)

if sys.platform == "darwin":
    app = BUNDLE(coll, name="GoGiongNoi.app", bundle_identifier="tv.taybac.gogiongnoi",
                 info_plist={
                     "CFBundleDisplayName": "Gõ Giọng Nói TBTV",
                     "CFBundleShortVersionString": "1.0.0",
                     "NSHighResolutionCapable": True,
                     "NSMicrophoneUsageDescription": "Phần mềm nghe giọng nói để đổi ra chữ ngay trên máy.",
                 })
