"""Gõ Giọng Nói TBTV: giữ phím nóng để nói, thả ra là chữ được dán vào ô đang gõ.

Toàn bộ nhận dạng chạy trên máy. Chương trình không mở kết nối mạng nào,
không lưu âm thanh, không ghi nội dung đã nói vào nhật ký. Câu chữ đã nhận được lưu trong lich-su.txt trên máy.
"""
import json
import logging
import os
import queue
import sys
import threading
import time
from pathlib import Path

PHIEN_BAN = "1.0.2"
TEN = "Gõ Giọng Nói TBTV"
MAC = sys.platform == "darwin"
GIU_TOI_THIEU = 0.35
# màu lấy theo logo Tây Bắc TV
XANH, XANH_DAM, XANH_NHAT = "#1c6b39", "#14532d", "#e7f4ea"
CAM, NEN, CHU = "#f7a400", "#ffffff", "#1f2a22"
TOI_DA_GIAY = 120

if MAC:
    DU_LIEU = Path.home() / "Library" / "Application Support" / "GoGiongNoi"
    PHIM_CHON = {"Option phải (⌥)": "alt_r", "Command phải (⌘)": "cmd_r", "F8": "f8", "F9": "f9"}
else:
    DU_LIEU = Path(os.environ.get("APPDATA", Path.home())) / "GoGiongNoi"
    PHIM_CHON = {"Ctrl phải": "ctrl_r", "F8": "f8", "F9": "f9"}
DU_LIEU.mkdir(parents=True, exist_ok=True)
CAU_HINH = DU_LIEU / "cau-hinh.json"
THAY_THE = DU_LIEU / "thay-the.txt"
LICH_SU = DU_LIEU / "lich-su.txt"

logging.basicConfig(filename=DU_LIEU / "nhat-ky.log", level=logging.INFO,
                    format="%(asctime)s %(message)s", encoding="utf-8")
log = logging.getLogger("gogiong")


def thu_muc_goc():
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def thu_muc_mo_hinh():
    return thu_muc_goc() / "models" / "vietasr" / "int8"


def nap_mo_hinh():
    import sherpa_onnx
    m = thu_muc_mo_hinh()
    return sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=str(m / "encoder.int8.onnx"), decoder=str(m / "decoder.int8.onnx"),
        joiner=str(m / "joiner.int8.onnx"), tokens=str(m / "tokens.txt"),
        num_threads=max(1, min(4, os.cpu_count() or 2)),
        decoding_method="modified_beam_search")


def doc_thay_the():
    """Mỗi dòng trong thay-the.txt: chữ máy nghe nhầm => chữ đúng."""
    if not THAY_THE.exists():
        THAY_THE.write_text(
            "# Sửa từ máy hay nghe nhầm. Mỗi dòng: nghe nhầm => viết đúng\n"
            "# Ví dụ:\n# tây bắc ti vi => Tây Bắc TV\n", encoding="utf-8")
    cap = []
    for dong in THAY_THE.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        if "=>" in dong and not dong.lstrip().startswith("#"):
            a, b = (x.strip() for x in dong.split("=>", 1))
            if a:
                cap.append((a, b))
    return cap


def thay(chu, cap):
    import re
    for a, b in cap:
        chu = re.sub(r"(?<!\w)" + re.escape(a) + r"(?!\w)", lambda _: b, chu, flags=re.IGNORECASE)
    return chu


def nhan_dang(mo_hinh, am, tan_so):
    s = mo_hinh.create_stream()
    s.accept_waveform(tan_so, am)
    mo_hinh.decode_stream(s)
    return thay(s.result.text.strip(), doc_thay_the())


def doc_wav(duong_dan):
    import wave
    import numpy as np
    with wave.open(str(duong_dan)) as w:
        am = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        return am, w.getframerate()


def ghi_lich_su(chu):
    """Lưu câu chữ (không lưu âm thanh). Lỗi ghi file thì vẫn dán chữ bình thường."""
    try:
        with open(LICH_SU, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%d/%m/%Y %H:%M')}  {chu}\n")
    except OSError:
        log.exception("Không ghi được lịch sử")


def mo_file(duong_dan):
    if MAC:
        import subprocess
        subprocess.run(["open", "-t", str(duong_dan)])
    else:
        os.startfile(duong_dan)


def doc_cau_hinh():
    try:
        return json.loads(CAU_HINH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def chi_mot_ban():
    """Trả về False nếu chương trình đã đang chạy."""
    global _khoa
    if MAC:
        import fcntl
        _khoa = open(DU_LIEU / "dang-chay.lock", "w")
        try:
            fcntl.flock(_khoa, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return False
        return True
    import ctypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    _khoa = k.CreateMutexW(None, False, "Local\\GoGiongNoiTBTV")
    return ctypes.get_last_error() != 183


def va_loi_pynput_mac():
    """macOS 14+ sập nếu pynput hỏi bố cục phím ở luồng phụ: lấy sẵn một lần ở luồng chính."""
    import contextlib
    from pynput._util import darwin
    from pynput.keyboard import _darwin
    with darwin.keycode_context() as ctx:
        san = ctx

    @contextlib.contextmanager
    def co_san():
        yield san

    darwin.keycode_context = co_san
    _darwin.keycode_context = co_san


def quyen_mac(hoi=False):
    """Trả về danh sách quyền còn thiếu trên Mac."""
    thieu = []
    try:
        from ApplicationServices import AXIsProcessTrustedWithOptions, kAXTrustedCheckOptionPrompt
        if not AXIsProcessTrustedWithOptions({kAXTrustedCheckOptionPrompt: hoi}):
            thieu.append("Trợ năng (Accessibility)")
        import Quartz
        if not Quartz.CGPreflightListenEventAccess():
            thieu.append("Giám sát đầu vào (Input Monitoring)")
            if hoi:
                Quartz.CGRequestListenEventAccess()
    except Exception:
        log.exception("Không kiểm tra được quyền")
    return thieu


def dan(chu, ban_phim):
    """Dán qua bộ nhớ tạm (giữ đúng dấu tiếng Việt, không đụng bộ gõ) rồi trả lại nội dung cũ."""
    import pyperclip
    from pynput.keyboard import Key, KeyCode
    try:
        cu = pyperclip.paste()
    except Exception:
        cu = None
    pyperclip.copy(chu)
    time.sleep(0.08)
    v = KeyCode.from_vk(9 if MAC else 0x56)
    with ban_phim.pressed(Key.cmd if MAC else Key.ctrl):
        ban_phim.press(v)
        ban_phim.release(v)
    time.sleep(0.6)
    if cu:
        try:
            pyperclip.copy(cu)
        except Exception:
            pass


def trang_tri(goc, tk, ttk):
    """Biểu tượng cửa sổ, màu sắc và dải logo trên đầu."""
    hinh = thu_muc_goc()
    goc.configure(bg=NEN)
    if MAC:
        goc.anh_bieu_tuong = tk.PhotoImage(file=hinh / "bieu-tuong.png")
        goc.iconphoto(True, goc.anh_bieu_tuong)
    else:
        goc.iconbitmap(str(hinh / "bieu-tuong.ico"))
    kieu = ttk.Style(goc)
    kieu.theme_use("clam")
    kieu.configure(".", background=NEN, foreground=CHU)
    kieu.configure("TButton", background=XANH_NHAT, foreground=XANH_DAM, bordercolor="#b9d8c1",
                   lightcolor=XANH_NHAT, darkcolor=XANH_NHAT, padding=(12, 6), focuscolor=XANH_NHAT)
    kieu.map("TButton", background=[("active", "#d3ebd9")])
    kieu.configure("Chinh.TButton", background=XANH, foreground="white", bordercolor=XANH,
                   lightcolor=XANH, darkcolor=XANH, focuscolor=XANH)
    kieu.map("Chinh.TButton", background=[("active", XANH_DAM)])
    kieu.configure("TCombobox", fieldbackground=NEN, bordercolor="#b9d8c1", arrowcolor=XANH_DAM,
                   lightcolor=NEN, padding=3)
    kieu.map("TCombobox", fieldbackground=[("readonly", NEN)], selectbackground=[("readonly", NEN)],
             selectforeground=[("readonly", CHU)])

    ti_le = goc.winfo_fpixels("1i") / (72 if MAC else 96)
    co = 100 if ti_le < 1.25 else 150 if ti_le < 1.75 else 200
    goc.anh_logo = tk.PhotoImage(file=hinh / f"logo-{co}.png")
    dau = tk.Frame(goc, bg=XANH_DAM)
    dau.grid(row=0, column=0, sticky="ew")
    tk.Label(dau, image=goc.anh_logo, bg=XANH_DAM).pack(pady=(12, 4))
    tk.Label(dau, text="GÕ GIỌNG NÓI", bg=XANH_DAM, fg="white",
             font=("", 13, "bold")).pack(pady=(0, 10))
    tk.Frame(goc, bg=CAM, height=4).grid(row=1, column=0, sticky="ew")


class UngDung:
    def __init__(self, goc):
        import tkinter as tk
        from tkinter import ttk
        import sounddevice as sd
        from pynput import keyboard

        self.tk, self.sd, self.goc = tk, sd, goc
        self.viec = queue.Queue()      # luồng phụ gửi việc về luồng giao diện
        self.mo_hinh = None
        self.stream = None
        self.khoi = []
        self.so_mau = 0
        self.dang_giu = False
        self.huy = False
        self.khoa = threading.Lock()
        self.ban_phim = keyboard.Controller()
        ch = doc_cau_hinh()

        goc.title(TEN)
        goc.resizable(False, False)
        trang_tri(goc, tk, ttk)
        khung = ttk.Frame(goc, padding=16)
        khung.grid(row=2, column=0)
        self.trang_thai = tk.StringVar(value="Đang nạp bộ nhận dạng…")
        nhan_tt = tk.Label(khung, textvariable=self.trang_thai, font=("", 11, "bold"), wraplength=360,
                           bg=XANH_NHAT, fg=XANH_DAM, padx=10, pady=9)
        nhan_tt.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        def to_mau(*_):
            tt = self.trang_thai.get()
            nen, chu = ((CAM, CHU) if tt.startswith("●") else
                        (XANH_NHAT, XANH_DAM) if tt.startswith("Sẵn sàng") else ("#fff3d6", "#6b4700"))
            nhan_tt.configure(bg=nen, fg=chu)

        self.trang_thai.trace_add("write", to_mau)
        to_mau()

        ttk.Label(khung, text="Giữ phím để nói:").grid(row=1, column=0, sticky="w")
        ten_phim = ch.get("phim") if ch.get("phim") in PHIM_CHON else next(iter(PHIM_CHON))
        self.phim = tk.StringVar(value=ten_phim)
        self.ten_phim_hien_tai = ten_phim      # luồng nghe phím đọc biến thường, không đụng Tk
        ttk.Combobox(khung, textvariable=self.phim, values=list(PHIM_CHON), state="readonly",
                     width=28).grid(row=1, column=1, sticky="e", pady=2)

        ttk.Label(khung, text="Míc:").grid(row=2, column=0, sticky="w")
        self.mic = tk.StringVar(value=ch.get("mic", "Míc mặc định của máy"))
        self.o_mic = ttk.Combobox(khung, textvariable=self.mic, state="readonly", width=28,
                                  postcommand=self.liet_ke_mic)
        self.o_mic.grid(row=2, column=1, sticky="e", pady=2)

        ttk.Label(khung, text="Câu vừa nói:").grid(row=3, column=0, sticky="w", pady=(10, 2))
        # khoá ô: nếu cửa sổ này đang được chọn thì lệnh dán không chèn thêm câu thứ hai vào đây
        self.o_chu = tk.Text(khung, width=44, height=4, wrap="word", state="disabled", font=("", 11),
                             bg="#f6faf7", fg=CHU, relief="flat", padx=8, pady=6,
                             highlightthickness=1, highlightbackground="#b9d8c1")
        self.o_chu.grid(row=4, column=0, columnspan=2)
        ttk.Button(khung, text="Chép lại", command=self.chep, style="Chinh.TButton").grid(row=5, column=0, sticky="w", pady=6)
        ttk.Button(khung, text="Sửa từ hay nhầm", command=self.mo_thay_the).grid(row=5, column=1, sticky="e")
        ttk.Button(khung, text="Xem lịch sử", command=self.xem_lich_su).grid(row=5, column=0, columnspan=2, pady=6)
        ttk.Label(khung, text="Giọng nói được xử lý ngay trên máy này, không gửi lên mạng,\n"
                              "không lưu file ghi âm. Câu chữ lưu trên máy này.", foreground=XANH, justify="center"
                  ).grid(row=6, column=0, columnspan=2, pady=(4, 10))
        ttk.Button(khung, text="Thu nhỏ", command=goc.iconify).grid(row=7, column=0, sticky="w")
        ttk.Button(khung, text="Thoát hẳn", command=goc.destroy).grid(row=7, column=1, sticky="e")
        goc.protocol("WM_DELETE_WINDOW", goc.iconify)
        self.phim.trace_add("write", lambda *_: self.luu())
        self.mic.trace_add("write", lambda *_: self.luu())

        if MAC:
            va_loi_pynput_mac()
            quyen_mac(hoi=True)
        self.nghe = keyboard.Listener(on_press=self.nhan, on_release=self.tha)
        self.nghe.start()
        threading.Thread(target=self.nap, daemon=True).start()
        goc.after(50, self.xu_ly_viec)

    # ---- giao diện (chỉ chạy ở luồng chính) ----
    def xu_ly_viec(self):
        while not self.viec.empty():
            loai, gt = self.viec.get()
            if loai == "san_sang":
                self.trang_thai.set(self.cau_san_sang())   # hỏi quyền Mac ở luồng chính
            elif loai == "tt":
                self.trang_thai.set(gt)
            elif loai == "bat":
                self.bat_dau()
            elif loai == "tat":
                self.ket_thuc()
            elif loai == "chu":
                self.o_chu.configure(state="normal")
                self.o_chu.delete("1.0", "end")
                self.o_chu.insert("1.0", gt)
                self.o_chu.configure(state="disabled")
        self.goc.after(30, self.xu_ly_viec)

    def cau_san_sang(self):
        thieu = quyen_mac() if MAC else []
        if thieu:
            return ("Cần bật quyền " + ", ".join(thieu) + " trong Cài đặt hệ thống → "
                    "Quyền riêng tư & Bảo mật, rồi mở lại phần mềm.")
        return f"Sẵn sàng. Giữ {self.phim.get()} và nói."

    def liet_ke_mic(self):
        ten = ["Míc mặc định của máy"]
        for _, d in self.ds_mic():
            if d["name"] not in ten:
                ten.append(d["name"])
        self.o_mic["values"] = ten

    def ds_mic(self):
        sd = self.sd
        if self.stream is None:
            sd._terminate()
            sd._initialize()       # thấy được míc vừa cắm
        api = None
        if not MAC:
            api = next((i for i, a in enumerate(sd.query_hostapis()) if a["name"] == "MME"), None)
        return [(i, d) for i, d in enumerate(sd.query_devices())
                if d["max_input_channels"] > 0 and (api is None or d["hostapi"] == api)]

    def luu(self):
        self.ten_phim_hien_tai = self.phim.get()
        CAU_HINH.write_text(json.dumps({"phim": self.phim.get(), "mic": self.mic.get()},
                                       ensure_ascii=False), encoding="utf-8")
        if self.mo_hinh:
            self.trang_thai.set(self.cau_san_sang())

    def chep(self):
        self.goc.clipboard_clear()
        self.goc.clipboard_append(self.o_chu.get("1.0", "end").strip())

    def mo_thay_the(self):
        doc_thay_the()
        mo_file(THAY_THE)

    def xem_lich_su(self):
        LICH_SU.touch()
        mo_file(LICH_SU)

    # ---- phím nóng ----
    def dung_phim(self, key):
        return getattr(key, "name", None) == PHIM_CHON.get(self.ten_phim_hien_tai)

    def nhan(self, key):
        if self.dung_phim(key):
            if not self.dang_giu:
                self.dang_giu, self.huy = True, False
                self.viec.put(("bat", None))
        elif self.dang_giu:
            self.huy = True            # đang bấm tổ hợp phím, không phải muốn nói

    def tha(self, key):
        if self.dang_giu and self.dung_phim(key):
            self.dang_giu = False
            self.viec.put(("tat", None))

    # ---- thu âm ----
    def thu(self, indata, frames, t, status):
        if self.so_mau < TOI_DA_GIAY * self.tan_so:
            self.khoi.append(indata[:, 0].copy())
            self.so_mau += frames

    def bat_dau(self):
        if self.stream is not None or self.mo_hinh is None:
            return
        try:
            chon = next((i for i, d in self.ds_mic() if d["name"] == self.mic.get()), None)
            d = self.sd.query_devices(chon, "input")
            self.tan_so = int(d["default_samplerate"])
            self.khoi, self.so_mau = [], 0
            self.stream = self.sd.InputStream(device=chon, samplerate=self.tan_so, channels=1,
                                              dtype="float32", callback=self.thu)
            self.stream.start()
            self.t_bat = time.time()
            self.trang_thai.set("● Đang nghe… thả phím khi nói xong")
        except Exception:
            log.exception("Không mở được míc")
            self.stream = None
            self.trang_thai.set("Không mở được míc. Kiểm tra míc và quyền dùng míc.")

    def ket_thuc(self):
        if self.stream is None:
            return
        self.stream.stop()
        self.stream.close()
        self.stream = None
        giu = time.time() - self.t_bat
        dinh = max((float(abs(k).max()) for k in self.khoi), default=0.0)
        log.info("Giữ %.1fs, độ to lớn nhất %.3f, hủy=%s", giu, dinh, self.huy)
        if self.huy or giu < GIU_TOI_THIEU or not self.khoi:
            self.trang_thai.set(self.cau_san_sang())
            return
        import numpy as np
        self.trang_thai.set("Đang đổi ra chữ…")
        threading.Thread(target=self.chuyen, args=(np.concatenate(self.khoi), self.tan_so),
                         daemon=True).start()

    def chuyen(self, am, tan_so):
        import numpy as np
        with self.khoa:
            try:
                if np.abs(am).max() < 0.005:
                    self.viec.put(("tt", "Không nghe thấy tiếng. Kiểm tra míc rồi nói lại."))
                    return
                t0 = time.time()
                chu = nhan_dang(self.mo_hinh, am, tan_so)
                log.info("%.1fs âm, %.2fs xử lý, %d ký tự", len(am) / tan_so, time.time() - t0, len(chu))
                if chu:
                    ghi_lich_su(chu)
                    self.viec.put(("chu", chu))
                    dan(chu + " ", self.ban_phim)
                self.viec.put(("tt", f"Sẵn sàng. Giữ {self.ten_phim_hien_tai} và nói."))
            except Exception:
                log.exception("Lỗi nhận dạng")
                self.viec.put(("tt", "Có lỗi khi nhận dạng, anh chị thử lại."))

    def nap(self):
        try:
            self.mo_hinh = nap_mo_hinh()
            self.viec.put(("san_sang", None))
            log.info("Sẵn sàng, bản %s", PHIEN_BAN)
        except Exception:
            log.exception("Không nạp được bộ nhận dạng")
            self.viec.put(("tt", "Không nạp được bộ nhận dạng. Anh chị cài lại phần mềm."))


def tu_kiem_tra(wav, ra):
    """Chạy không cần người: nhận dạng 1 file, thử giao diện và bộ nhớ tạm, ghi kết quả ra file."""
    kq = {"phien_ban": PHIEN_BAN, "he_dieu_hanh": sys.platform}
    try:
        import platform
        import tkinter as tk
        import pyperclip
        import sounddevice as sd
        from pynput import keyboard
        kq["may"] = f"{platform.platform()} {platform.machine()}"
        t0 = time.time()
        m = nap_mo_hinh()
        kq["giay_nap"] = round(time.time() - t0, 2)
        am, r = doc_wav(wav)
        t0 = time.time()
        kq["chu"] = nhan_dang(m, am, r)
        kq["giay_nhan_dang"] = round(time.time() - t0, 2)
        kq["giay_am"] = round(len(am) / r, 2)
        goc = tk.Tk()
        goc.update()
        goc.destroy()
        kq["giao_dien"] = True
        pyperclip.copy(kq["chu"])
        kq["bo_nho_tam"] = pyperclip.paste() == kq["chu"]
        keyboard.Controller()
        kq["so_mic"] = sum(1 for d in sd.query_devices() if d["max_input_channels"] > 0)
        kq["dat"] = bool(kq["chu"]) and kq["bo_nho_tam"]
    except Exception as e:
        kq["loi"] = repr(e)
        kq["dat"] = False
    Path(ra).write_text(json.dumps(kq, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if kq["dat"] else 1


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--tu-kiem-tra":
        sys.exit(tu_kiem_tra(sys.argv[2], sys.argv[3]))
    if not chi_mot_ban():
        sys.exit(0)
    import tkinter as tk
    if not MAC:
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    goc = tk.Tk()
    UngDung(goc)
    goc.mainloop()


if __name__ == "__main__":
    main()
