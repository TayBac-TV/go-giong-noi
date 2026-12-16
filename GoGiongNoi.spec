# -*- mode: python ; coding: utf-8 -*-
# Đóng gói bằng: pyinstaller --noconfirm GoGiongNoi.spec  (chạy được trên Windows và macOS)
import sys
from PyInstaller.utils.hooks import collect_all, collect_submodules

datas = [("models/vietasr/int8", "models/vietasr/int8")]
datas += [(f, ".") for f in ['bieu-tuong.png', 'bieu-tuong.ico', 'logo-100.png', 'logo-150.png', 'logo-200.png']]
binaries, hidden = [], collect_submodules("pynput")
d, b, h = collect_all("sherpa_onnx")
datas, binaries, hidden = datas + d, binaries + b, hidden + h

a = Analysis(["gogiong.py"], binaries=binaries, datas=datas, hiddenimports=hidden,
             excludes=["matplotlib", "scipy", "torch"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="GoGiongNoi", console=False, upx=False,
          icon="bieu-tuong.icns" if sys.platform == "darwin" else "bieu-tuong.ico")
coll = COLLECT(exe, a.binaries, a.datas, name="GoGiongNoi", upx=False)

if sys.platform == "darwin":
    app = BUNDLE(coll, name="GoGiongNoi.app", icon="bieu-tuong.icns", bundle_identifier="tv.taybac.gogiongnoi",
                 info_plist={
                     "CFBundleDisplayName": "Gõ Giọng Nói TBTV",
                     "CFBundleShortVersionString": "1.0.2",
                     "NSHighResolutionCapable": True,
                     "NSMicrophoneUsageDescription": "Phần mềm nghe giọng nói để đổi ra chữ ngay trên máy.",
                 })
