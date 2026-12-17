# SPDX-License-Identifier: MIT
"""Türk IPTV Desktop - pywebview tabanlı masaüstü IPTV / radyo oynatıcı."""
import sys
import os

import hashlib
import json
import os
import re
import threading

from iptv_core import *  # noqa: F401,F403  (çekirdek yardımcılar ve Library)
from iptv_core import _split_extinf  # noqa: F401
from iptv_legal import (cleanup_unaccepted_data, is_disclaimer_accepted,
                        record_disclaimer_accepted, show_first_run_disclaimer)
from iptv_repair import RepairManager, probe_stream
from iptv_updater import AutoUpdater
from iptv_transcode import SUPPORTED_AUDIO, SUPPORTED_VIDEO, Transcoder

# --------------------------------------------------------------------------
# JS köprüsü
# --------------------------------------------------------------------------
def _safe(fn):
    def wrapper(self, *a, **kw):
        try:
            return fn(self, *a, **kw)
        except Exception as e:  # arayüze okunur hata dön
            print(f"[{fn.__name__}] hata:", repr(e))
            return {"success": False, "error": str(e) or e.__class__.__name__}
    wrapper.__name__ = fn.__name__
    return wrapper


class Api:
    def __init__(self, data_dir=None, allow_private=False, seed_default=True):
        # Alt çizgili: pywebview public alanları JS'e açmaya çalışır.
        self._lib = Library(data_dir or get_data_dir(), seed_default=seed_default)
        self._repair = RepairManager(self._lib, allow_private=allow_private)
        self._tc = Transcoder()
        self._updater = AutoUpdater(self)

    # -- veri --------------------------------------------------------------
    def get_app_data(self):
        data = self._lib.snapshot()
        data["settings"]["ffmpeg"] = self._tc.available()
        data["settings"]["codecs"] = {"video": SUPPORTED_VIDEO, "audio": SUPPORTED_AUDIO}
        return data

    # -- liste ekleme ------------------------------------------------------
    @_safe
    def add_list(self, source, name=""):
        source = (source or "").strip()
        if not source:
            return {"success": False, "error": "Bir bağlantı veya liste içeriği girin"}
        if re.match(r"^https?://\S+$", source, re.I):
            text = decode_bytes(fetch_bytes(source))
            kind, origin = "link", source
            default_name = list_name_from_url(source)
        else:
            text = source
            kind, origin = "text", "text:" + hashlib.sha1(source.encode("utf-8")).hexdigest()[:12]
            default_name = "Yapıştırılan liste"
        return self._import(text, kind, origin, (name or "").strip() or default_name)

    def _pick_files(self):
        import webview  # geç içe aktarım: testlerde pywebview gerekmesin
        dialog_type = getattr(getattr(webview, "FileDialog", None), "OPEN", None)
        if dialog_type is None:
            dialog_type = webview.OPEN_DIALOG
        return webview.windows[0].create_file_dialog(
            dialog_type, allow_multiple=True,
            file_types=("Oynatma listeleri (*.m3u;*.m3u8;*.txt;*.json)", "Tüm dosyalar (*.*)"))

    @_safe
    def add_list_from_file(self):
        paths = self._pick_files()
        if not paths:
            return {"success": False, "cancelled": True}
        total_added = total_updated = lists = 0
        last = None
        errors = []
        for path in paths:
            try:
                if os.path.getsize(path) > MAX_DOWNLOAD:
                    raise ValueError("Dosya çok büyük (en fazla 25 MB)")
                with open(path, "rb") as f:
                    text = decode_bytes(f.read())
                res = self._import(text, "file", os.path.abspath(path),
                                   os.path.splitext(os.path.basename(path))[0])
                if res["success"]:
                    lists += 1
                    total_added += res["added"]
                    total_updated += res["updated"]
                    last = res
                else:
                    errors.append(f"{os.path.basename(path)}: {res['error']}")
            except Exception as e:
                errors.append(f"{os.path.basename(path)}: {e}")
        if not lists:
            return {"success": False, "error": "; ".join(errors) or "Dosya okunamadı"}
        return {"success": True, "lists": lists, "added": total_added, "updated": total_updated,
                "total": last["total"], "list_id": last["list_id"], "name": last["name"],
                "errors": errors}

    def _import(self, text, kind, origin, name):
        items = parse_source(text)
        if not items:
            return {"success": False, "error": "Geçerli kanal veya yayın bulunamadı"}
        lst, added, updated = self._lib.import_list(items, kind, origin, name)
        return {"success": True, "added": added, "updated": updated, "total": len(lst["channels"]),
                "list_id": lst["id"], "name": lst["name"]}

    @_safe
    def refresh_list(self, list_id):
        """Listeyi kaynağından (öncelik: bağlantı) yeniler; var olan kanallar güncellenir, yeniler eklenir."""
        lst = self._lib.find_list(list_id)
        if not lst:
            return {"success": False, "error": "Liste bulunamadı"}
        try:
            if lst["kind"] == "link":
                text = decode_bytes(fetch_bytes(lst["origin"], timeout=20))
            elif lst["kind"] == "file":
                if not os.path.exists(lst["origin"]):
                    raise ValueError("Dosya artık bulunamıyor: " + lst["origin"])
                with open(lst["origin"], "rb") as f:
                    text = decode_bytes(f.read())
            else:
                return {"success": False, "error": "Bu liste yenilenemez (kaynak bağlantı/dosya yok)"}
            res = self._import(text, lst["kind"], lst["origin"], lst["name"])
        except Exception as e:  # noqa: BLE001
            self._lib.mark_checked(list_id, str(e) or e.__class__.__name__)
            raise
        self._lib.mark_checked(list_id, "" if res["success"] else res["error"])
        return res

    @_safe
    def update_all_lists(self):
        """'Şimdi güncelle': tüm yenilenebilir listeleri arka plan iş parçacığında günceller."""
        if self._updater.state.get("running"):
            return {"success": False, "error": "Güncelleme zaten sürüyor"}
        threading.Thread(target=self._updater.run_once, daemon=True).start()
        return {"success": True}

    def get_update_status(self):
        st = dict(self._updater.state)
        st["last_auto_update"] = self._lib.settings.get("last_auto_update", 0)
        return st

    @_safe
    def move_list(self, list_id, pos):
        new_pos = self._lib.move_list(list_id, pos)
        if new_pos is None:
            return {"success": False, "error": "Liste taşınamadı"}
        return {"success": True, "pos": new_pos}

    @_safe
    def rename_list(self, list_id, name):
        return {"success": self._lib.rename_list(list_id, name)}

    # -- favoriler / izlemeye devam ---------------------------------------
    @_safe
    def toggle_favorite(self, ch_id):
        return {"success": True, "on": self._lib.toggle_favorite(ch_id)}

    @_safe
    def save_progress(self, ch_id, pos, dur, list_id=""):
        return {"success": self._lib.save_progress(ch_id, pos, dur, list_id)}

    @_safe
    def get_progress(self, ch_id):
        return {"success": True, "progress": self._lib.get_progress(ch_id)}

    @_safe
    def clear_progress(self, pid):
        return {"success": self._lib.clear_progress(pid)}

    @_safe
    def delete_list(self, list_id):
        return {"success": self._lib.delete_list(list_id)}

    @_safe
    def remove_list_channel(self, list_id, ch_id):
        return {"success": self._lib.remove_channel(list_id, ch_id)}

    @_safe
    def move_list_channel(self, list_id, ch_id, pos):
        """Kanalı listede 1..N konumuna taşır (yukarı/aşağı oklar da bunu kullanır)."""
        new_pos = self._lib.move_channel(list_id, ch_id, pos)
        if new_pos is None:
            return {"success": False, "error": "Kanal taşınamadı"}
        return {"success": True, "pos": new_pos}

    # -- codec köprüsü -----------------------------------------------------
    @_safe
    def get_transcode_url(self, url, h264=True):
        if not self._tc.available():
            return {"success": False, "error": "ffmpeg bulunamadı (pip install imageio-ffmpeg ya da "
                                               "ffmpeg.exe'yi bin klasörüne koyun)"}
        return {"success": True, "url": self._tc.url_for(url, bool(h264))}

    @_safe
    def start_timeshift(self, url):
        """Canlı yayın için 90 dk'lık durdur-izle tamponu. Başarısızsa arayüz doğrudan oynatmaya döner."""
        if not self._lib.settings.get("timeshift"):
            return {"success": False, "reason": "off", "error": "Durdur-izle kapalı"}
        res = self._tc.start_timeshift(url)
        return {"success": res["ok"], **{k: v for k, v in res.items() if k != "ok"}}

    @_safe
    def stop_timeshift(self):
        self._tc.stop_timeshift()
        return {"success": True}

    @_safe
    def set_channel_transcode(self, ch_id, flag):
        return {"success": self._lib.set_transcode(ch_id, bool(flag))}

    # -- link onarıcı ------------------------------------------------------
    @_safe
    def diagnose(self, url):
        """Oynatıcı hata verince: bağlantı gerçekten ölü mü, yoksa codec/format sorunu mu?"""
        state, why = probe_stream(url, timeout=6)
        return {"success": True, "state": state, "alive": state != "dead", "reason": why}

    @_safe
    def repair_channel(self, ch_id):
        res = self._repair.repair_channel(ch_id)
        res["success"] = True
        return res

    @_safe
    def start_repair(self, scope="list", list_id=None):
        ok, err = self._repair.start(scope if scope in ("list", "all") else "list", list_id)
        return {"success": ok, "error": err}

    def get_repair_status(self):
        return self._repair.status()

    def cancel_repair(self):
        self._repair.cancel()
        return {"success": True}

    @_safe
    def set_option(self, name, value):
        return {"success": self._lib.set_option(name, value)}

    @_safe
    def set_repair_sources(self, text):
        return {"success": True, "sources": self._lib.set_repair_sources(text)}

    # -- GitHub ------------------------------------------------------------
    @_safe
    def update_from_github(self):
        text = decode_bytes(fetch_bytes(GITHUB_PLAYLIST_URL, timeout=15))
        items = parse_source(text)
        if not items:
            return {"success": False, "error": "Listede kanal bulunamadı"}
        added, updated = self._lib.update_system(items)
        return {"success": True, "added": added, "updated": updated, "total": len(items)}

    @_safe
    def force_github_sync(self):
        text = decode_bytes(fetch_bytes(GITHUB_PLAYLIST_URL, timeout=15))
        items = parse_source(text)
        if not items:
            return {"success": False, "error": "GitHub listesinden kanal bulunamadı"}
        added, updated = self._lib.update_system(items)
        found_link = False
        for lst in self._lib.lists:
            if lst.get("kind") == "link" and GITHUB_PLAYLIST_URL in lst.get("source", ""):
                found_link = True
                self._lib.refresh_list(lst["id"])
        if not found_link:
            self._lib.import_list(items, "link", GITHUB_PLAYLIST_URL, "🇹🇷 Ulusal Kanallar ve Radyolar")
        self._lib.save()
        return {"success": True, "added": added, "updated": updated, "total": len(items)}

    @_safe
    def check_app_update(self):
        try:
            raw = decode_bytes(fetch_bytes(GITHUB_UPDATE_URL, timeout=4))
            if raw.startswith(b'\xef\xbb\xbf'):
                raw = raw[3:]
            data = json.loads(raw.decode('utf-8', errors='ignore'))
        except Exception:
            data = {"version": APP_VERSION, "name": "Türk IPTV Desktop", "download_url": "https://github.com/erdemsamat232/Turk_IPTV_Desktop_v8"}
        ver = data.get('version') or data.get('tag_name') or APP_VERSION
        return {"success": True,
                "message": f"ℹ️ Depodaki son sürüm: {data.get('name', 'Türk IPTV Desktop')} "
                           f"(v{ver}) · Yüklü sürüm: v{APP_VERSION} (Sürüm güncel)"}

    # -- ebeveyn kilidi ----------------------------------------------------
    def verify_pin(self, pin):
        return self._lib.verify_pin(pin)

    @_safe
    def toggle_channel_lock(self, channel_id_, pin):
        locked = self._lib.toggle_lock(channel_id_, pin)
        if locked is None:
            return {"success": False, "error": "Hatalı PIN"}
        return {"success": True, "locked": locked}

    @_safe
    def set_parental_pin(self, new_pin, current_pin):
        ok, err = self._lib.set_pin(new_pin, current_pin)
        return {"success": ok, "error": err}

    # -- pencere -----------------------------------------------------------
    def toggle_fullscreen(self):
        try:
            import webview
            webview.windows[0].toggle_fullscreen()
        except Exception as e:
            print("Tam ekran hatası:", e)


def check_startup_update():
    try:
        data = json.loads(decode_bytes(fetch_bytes(GITHUB_UPDATE_URL, timeout=5)))
        remote_version = data.get("version", APP_VERSION)
        if remote_version != APP_VERSION:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            answer = messagebox.askyesno(
                "Güncelleme Mevcut",
                f"Türk IPTV Desktop için yeni bir güncelleme mevcut (v{remote_version}).\n\nŞimdi güncellemek istiyor musunuz?\n\n('Hayır' seçilirse uygulama kapatılacaktır.)"
            )
            root.destroy()
            if answer:
                import webbrowser
                webbrowser.open(data.get("download_url", "https://github.com/erdemsamat232/Turk_IPTV_Desktop_v8"))
                sys.exit(0)
            else:
                sys.exit(0)
    except Exception as e:
        print("Açılış güncelleme kontrolü hatası:", e)


def main():
    check_startup_update()
    if not is_disclaimer_accepted():
        if not show_first_run_disclaimer():
            cleanup_unaccepted_data()
            return
        record_disclaimer_accepted()

    import webview
    api = Api()
    api._updater.start()
    print("Veri klasörü:", api._lib.dir)
    # Ekran boyutunu alıp ortalayarak başlatmak için:
    import tkinter as tk
    root = tk.Tk()
    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()
    root.destroy()
    w, h = 1152, 648
    x = max(0, (sw - w) // 2)
    y = max(0, (sh - h) // 2)

    webview.create_window(
        "Türk IPTV Desktop", get_resource_path("index.html"), js_api=api,
        width=w, height=h, x=x, y=y, min_size=(900, 560), background_color="#0f0f15")
    webview.start()


if __name__ == "__main__":
    main()



