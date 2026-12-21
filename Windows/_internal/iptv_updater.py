# SPDX-License-Identifier: MIT
"""Arka planda liste güncelleyici: uygulama açıkken her 7 günde bir bağlantı (link) kaynaklı listeleri
yeniden indirip günceller; dosya kaynaklı listeler dosya hâlâ yerindeyse yenilenir."""
import threading
import time

from iptv_core import AUTO_UPDATE_DAYS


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
        # Açılıştan kısa süre sonra bir kez bak (arayüz yüklensin), sonra düzenli aralıklarla.
        if self._stop.wait(20):
            return
        while True:
            try:
                if self.due():
                    self.run_once()
            except Exception as e:  # noqa: BLE001  - zamanlayıcı asla ölmesin
                print("[otomatik güncelleme] hata:", repr(e))
            if self._stop.wait(self.poll):
                return

    def run_once(self):
        """Tüm yenilenebilir listeleri güncelle. Zaten çalışıyorsa False döner."""
        if not self._busy.acquire(blocking=False):
            return False
        try:
            lib = self.api._lib
            targets = [l for l in list(lib.lists) if l["kind"] in ("link", "file")]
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
