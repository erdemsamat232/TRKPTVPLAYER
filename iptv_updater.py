# SPDX-License-Identifier: MIT
"""Arka planda çalışan Bağımsız İşçi Servisi (Background Worker): uygulama açıldığında ve periyodik olarak
GitHub'dan kanal listelerini sessizce indirip günceller, arayüzü asla bloke etmez."""
import threading
import time

from iptv_core import AUTO_UPDATE_DAYS, GITHUB_PLAYLIST_URL, fetch_bytes, decode_bytes, parse_source


class AutoUpdater:
    def __init__(self, api, poll_seconds=900, interval_days=AUTO_UPDATE_DAYS):
        self.api = api
        self.poll = poll_seconds
        self.interval = interval_days * 86400
        self._stop = threading.Event()
        self._busy = threading.Lock()
        self._thread = None
        self.state = {"running": False, "done": 0, "total": 0, "added": 0, "updated": 0, "errors": [], "finished": 0}

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def due(self, now=None):
        s = self.api._lib.settings
        return bool(s.get("auto_update")) and (now or time.time()) - float(s.get("last_auto_update") or 0) >= self.interval

    def _loop(self):
        # Açılıştan hemen sonra arka planda ilk senkronizasyonu sessizce çalıştır
        try:
            self.run_once()
        except Exception as e:
            print("[Background Worker] İlk açılış senkronizasyon hatası:", repr(e))

        while True:
            try:
                if self.due():
                    self.run_once()
            except Exception as e:
                print("[Background Worker] Döngü hatası:", repr(e))
            if self._stop.wait(self.poll):
                return

    def run_once(self):
        """Tüm yenilenebilir listeleri arka planda güvenle günceller."""
        if not self._busy.acquire(blocking=False):
            return False
        try:
            lib = self.api._lib
            targets = [lst for lst in list(lib.lists) if lst["kind"] in ("link", "file")]
            if not targets:
                try:
                    text = decode_bytes(fetch_bytes(GITHUB_PLAYLIST_URL, timeout=10))
                    items = parse_source(text)
                    if items:
                        lib.import_list(items, "link", GITHUB_PLAYLIST_URL, "🇹🇷 Ulusal Kanallar ve Radyolar")
                except Exception:
                    pass
                targets = [lst for lst in list(lib.lists) if lst["kind"] in ("link", "file")]

            self.state = {"running": True, "done": 0, "total": len(targets), "added": 0, "updated": 0,
                          "errors": [], "finished": 0}
            for lst in targets:
                res = self.api.refresh_list(lst["id"])
                if res.get("success"):
                    self.state["added"] += res.get("added", 0)
                    self.state["updated"] += res.get("updated", 0)
                else:
                    self.state["errors"].append(f"{lst['name']}: {res.get('error', 'hata')}")
                self.state["done"] += 1
            lib.set_last_auto_update(time.time())
            self.state["running"] = False
            self.state["finished"] = int(time.time())
            return True
        finally:
            self._busy.release()
