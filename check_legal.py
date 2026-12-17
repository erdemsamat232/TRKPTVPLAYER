# SPDX-License-Identifier: MIT
"""İlk kurulum / ilk açılış Sorumluluk Bildirgesi yönetimi ve onay penceresi."""
from datetime import datetime
import json
import os
import shutil
import sys

from iptv_core import APP_NAME, get_data_dir, get_resource_path, read_json, write_json_atomic

DISCLAIMER_VERSION = 1

FALLBACK_DISCLAIMER = """TÜRK IPTV DESKTOP - SORUMLULUK BİLDİRGESİ VE YASAL UYARI
=================================================================

Lütfen uygulamayı kurmadan ve kullanmadan önce aşağıdaki koşulları dikkatle okuyunuz:

1. UYGULAMANIN NİTELİĞİ
Türk IPTV Desktop, yalnızca kullanıcının kendi sağladığı M3U/M3U8 oynatma listelerini,
bağlantıları veya medya dosyalarını oynatmaya yarayan bağımsız bir masaüstü medya
oynatıcı yazılımıdır. Yazılımın kendisi herhangi bir televizyon yayını, film, dizi,
radyo kanalı, içerik akışı veya yayın bağlantısı barındırmaz, sunmaz, dağıtmaz ve
aracılık etmez.

2. YASAL VE CEZAİ SORUMLULUK
Bu uygulama vasıtasıyla;
- Telif hakkı koruması altındaki içeriklerin hak sahibinin izni olmaksızın izlenmesi,
- Şifreli, abonelik gerektiren veya ücretli yayınların yetkisiz/yasal olmayan
  yollarla açılması, izlenmesi veya paylaşılması,
- Türkiye Cumhuriyeti kanunlarına (5846 sayılı Fikir ve Sanat Eserleri Kanunu,
  5651 sayılı Kanun vb.) veya kullanıcının bulunduğu ülkenin yürürlükteki
  mevzuatına aykırı yayınlara erişilmesi

durumunda doğabilecek tüm hukuki, cezai, idari ve mali sorumluluklar MÜNHASIRAN
KULLANICIYA AİTTİR.

3. ÜÇÜNCÜ TARAF KAYNAKLAR VE BAĞLANTILAR
Kullanıcının uygulamaya eklediği harici M3U/Nuvio listeleri, URL'ler veya
onarıcı/katalog kaynakları üzerinde yazılım geliştiricisinin hiçbir kontrolü,
denetimi veya onay sorumluluğu bulunmamaktadır. Bu kaynakların yasallığından,
içeriğinden ve erişilebilirliğinden yalnızca ilgili kaynağı ekleyen kullanıcı
sorumludur.

4. GARANTİ REDDİ VE LİSANS
Bu yazılım uluslararası geçerliliğe sahip ücretsiz açık kaynak MIT Lisansı
kapsamında "OLDUĞU GİBİ" (AS-IS) sunulmaktadır. Geliştirici (ERDEM EV),
yazılımın kullanımından veya kötüye kullanımından doğabilecek doğrudan ya da
dolaylı hiçbir zarar veya hukuki uyuşmazlıktan sorumlu tutulamaz.

5. KABUL VE RED
- "Kabul Ediyorum" seçeneğini onayladığınızda yukarıdaki tüm şartları okuduğunuzu,
  anladığınızı ve yasal sorumluluğun tamamen tarafınıza ait olduğunu kabul etmiş
  sayılırsınız.
- "Reddediyorum" seçeneğini seçtiğinizde kurulum/açılış derhal sonlandırılır,
  ekran kapatılır ve kurulum dosyaları sistemden kaldırılır.
"""


def get_disclaimer_text():
    for path in (
        get_resource_path("SORUMLULUK_BILDIRGESI.txt"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "SORUMLULUK_BILDIRGESI.txt"),
    ):
        try:
            with open(path, "r", encoding="utf-8") as f:
                txt = f.read().strip()
                if txt:
                    return txt
        except OSError:
            pass
    return FALLBACK_DISCLAIMER.strip()


def peek_data_dir():
    override = os.environ.get("TURKIPTV_DATA")
    if override:
        return override
    root = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(root, APP_NAME)


def is_disclaimer_accepted(data_dir=None):
    base = data_dir or peek_data_dir()
    st = read_json(os.path.join(base, "settings.json"))
    if isinstance(st, dict) and st.get("disclaimer_accepted") and int(st.get("disclaimer_version") or 0) >= DISCLAIMER_VERSION:
        return True
    # Kurulum sırasında uygulama klasörüne yazılan işaret dosyası (varsa)
    candidates = [get_resource_path("installed_accepted.json")]
    if getattr(sys, "frozen", False):
        candidates.append(os.path.join(os.path.dirname(sys.executable), "installed_accepted.json"))
    for marker in candidates:
        if os.path.isfile(marker):
            mk = read_json(marker)
            if isinstance(mk, dict) and mk.get("disclaimer_accepted") and int(mk.get("disclaimer_version") or 0) >= DISCLAIMER_VERSION:
                return True
    return False


def record_disclaimer_accepted(data_dir=None, install_dir=None):
    base = data_dir or get_data_dir()
    os.makedirs(base, exist_ok=True)
    settings_path = os.path.join(base, "settings.json")
    st = read_json(settings_path)
    if not isinstance(st, dict):
        st = {}
    stamp = datetime.now().isoformat(timespec="seconds")
    st["disclaimer_accepted"] = True
    st["disclaimer_version"] = DISCLAIMER_VERSION
    st["disclaimer_accepted_at"] = stamp
    write_json_atomic(settings_path, st)
    if install_dir:
        try:
            os.makedirs(install_dir, exist_ok=True)
            write_json_atomic(os.path.join(install_dir, "installed_accepted.json"), {
                "disclaimer_accepted": True,
                "disclaimer_version": DISCLAIMER_VERSION,
                "disclaimer_accepted_at": stamp,
            })
        except OSError:
            pass


def cleanup_unaccepted_data(data_dir=None):
    """İlk açılışta reddedilirse geride boş ayar/veri klasörü bırakmaz."""
    base = data_dir or peek_data_dir()
    if os.path.isdir(base):
        try:
            if not os.listdir(base):
                shutil.rmtree(base, ignore_errors=True)
        except OSError:
            pass


def enable_dpi_awareness():
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                import ctypes
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


def show_first_run_disclaimer():
    """Taşınabilir/doğrudan çalıştırmada ilk kez açılıyorsa Sorumluluk Bildirgesi penceresini gösterir.
    Kullanıcı Kabul ederse True, Reddeder veya pencereyi kapatırsa False döner."""
    enable_dpi_awareness()
    import tkinter as tk
    from tkinter import scrolledtext

    accepted = {"value": False}
    root = tk.Tk()
    root.title("Türk IPTV Desktop — İlk Kurulum ve Sorumluluk Bildirgesi")
    root.configure(bg="#0f0f15")
    root.resizable(True, True)

    w, h = 720, 560
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")
    root.minsize(580, 440)

    ico = get_resource_path("icon.ico")
    if os.path.isfile(ico):
        try:
            root.iconbitmap(ico)
        except Exception:
            pass

    hdr = tk.Frame(root, bg="#181824", padx=20, pady=14)
    hdr.pack(fill="x")
    tk.Label(
        hdr, text="Türk IPTV Desktop — Sorumluluk Bildirgesi",
        font=("Segoe UI", 14, "bold"), fg="#a855f7", bg="#181824", anchor="w",
    ).pack(fill="x")
    tk.Label(
        hdr, text="Devam etmek için aşağıdaki yasal sorumluluk bildirgesini okuyup kabul etmelisiniz. "
                  "Onay verdiğinizde bu ekran bir daha gösterilmez.",
        font=("Segoe UI", 9), fg="#b8b8cc", bg="#181824", anchor="w", wraplength=660, justify="left",
    ).pack(fill="x", pady=(4, 0))

    body = tk.Frame(root, bg="#0f0f15", padx=20, pady=12)
    body.pack(fill="both", expand=True)

    txt = scrolledtext.ScrolledText(
        body, wrap="word", font=("Consolas", 10), bg="#13131d", fg="#f1f1f7",
        insertbackground="#ffffff", relief="flat", borderwidth=1, padx=12, pady=10,
    )
    txt.insert("1.0", get_disclaimer_text())
    txt.configure(state="disabled")
    txt.pack(fill="both", expand=True)

    foot = tk.Frame(root, bg="#181824", padx=20, pady=14)
    foot.pack(fill="x")

    def on_accept():
        accepted["value"] = True
        root.destroy()

    def on_decline():
        accepted["value"] = False
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_decline)

    tk.Button(
        foot, text="❌ Reddediyorum (Çıkış)", command=on_decline,
        font=("Segoe UI", 10, "bold"), bg="#2a2a3d", fg="#ffffff",
        activebackground="#ef4444", activeforeground="#ffffff",
        relief="flat", padx=16, pady=8, cursor="hand2",
    ).pack(side="left")

    tk.Button(
        foot, text="✅ Kabul Ediyorum ve Devam Et", command=on_accept,
        font=("Segoe UI", 10, "bold"), bg="#a855f7", fg="#ffffff",
        activebackground="#9333ea", activeforeground="#ffffff",
        relief="flat", padx=18, pady=8, cursor="hand2",
    ).pack(side="right")

    root.mainloop()
    return accepted["value"]
