# SPDX-License-Identifier: MIT
"""Link onarıcı: pasif (ölü) yayın linklerini bulur, kanal adına göre çalışan yenisini arar ve değiştirir.

Aday kaynakları (hepsi genel katalog / liste; rastgele web taraması yapılmaz):
  1. Uygulamadaki diğer listelerde aynı kanalın başka (çalışan) bağlantıları
  2. Varsayılan kaynaklar: iptv-org Türkiye listesi ve GitHub ana listesi (Ayarlar'dan kapatılabilir)
  3. Kullanıcının Ayarlar > Onarım'a eklediği kaynak bağlantıları

Eşleştirme: kanalın adı VE bağlantısının içinden çıkarılan ad parçaları (ör. .../kanald/kanald_1080p.m3u8
-> "kanald") katalog adlarıyla karşılaştırılır. Rakamlar birebir tutmak zorundadır (TV8 != TV8.5).
Bir aday ancak gerçekten veri akıtıyorsa (HLS için liste + ilk parça) kabul edilir.
"""
import copy
import difflib
import ipaddress
import re
import socket
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

from iptv_core import (GITHUB_PLAYLIST_URL, USER_AGENT, channel_key, decode_bytes, fetch_bytes, is_http_url,
                       parse_source)

DEFAULT_SOURCES = [
    "https://iptv-org.github.io/iptv/countries/tr.m3u",
    "https://onureroz.com/indirmeler/turk/all.m3u",
    "https://onureroz.com/indirmeler/turk/index.m3u",
    "https://onureroz.com/indirmeler/turk/karma-index.m3u",
    GITHUB_PLAYLIST_URL,
]
MIN_SCORE = 0.88
URL_WORD_WEIGHT = 0.93
MAX_CANDIDATES = 6

NAME_NOISE = {"hd", "fhd", "uhd", "sd", "4k", "hq", "yedek", "backup", "alt", "canli", "live",
              "yayin", "kanali", "channel", "stream"}
URL_NOISE = {"m3u8", "m3u", "playlist", "playlists", "index", "master", "chunklist", "chunks", "mono",
             "stream", "live", "hls", "abr", "manifest", "tracks", "smil", "mpeg", "video", "audio",
             "play", "output", "memfs", "shoutcast", "ts", "aac", "mp3", "v1a1", "tv", "www", "cdn",
             "edge", "canli", "yayin", "app", "api", "iptv", "playlistm3u8"}

_TR = str.maketrans({"ı": "i", "İ": "i", "ş": "s", "Ş": "s", "ğ": "g", "Ğ": "g", "ü": "u", "Ü": "u",
                     "ö": "o", "Ö": "o", "ç": "c", "Ç": "c"})


# --------------------------------------------------------------------------
# Ad eşleştirme
# --------------------------------------------------------------------------
def fold(text):
    text = unicodedata.normalize("NFKD", str(text).translate(_TR))
    return "".join(ch for ch in text if not unicodedata.combining(ch)).lower()


def name_tokens(name):
    s = re.sub(r"\(.*?\)|\[.*?\]", " ", fold(name))
    toks = [t for t in re.sub(r"[^a-z0-9]+", " ", s).split()
            if t not in NAME_NOISE and not re.fullmatch(r"\d{3,4}p", t)]
    if len(toks) > 1:                       # "Show TV" -> "show", ama tek başına "TV" kalır
        toks = [t for t in toks if t != "tv"] or toks
    return toks


def _looks_random(tok):
    return bool(re.fullmatch(r"[0-9a-f]{8,}", tok) or re.fullmatch(r"\d{5,}", tok)
                or (len(tok) >= 10 and re.search(r"\d", tok) and re.search(r"[a-z]", tok)))


def url_name_candidates(url):
    """Bağlantının host ilk etiketi ve yol parçalarından olası kanal adı belirteçleri."""
    p = urllib.parse.urlsplit(url)
    raws = [(p.hostname or "").split(".")[0]] + [s for s in p.path.split("/") if s]
    out = []
    for raw in raws:
        raw = re.sub(r"\.(m3u8?|ts|aac|mp3|smil|php|stream)$", "", raw, flags=re.I)
        parts = [t for t in re.split(r"[_\-.]+", fold(raw)) if t]
        parts = [t for t in parts if t not in URL_NOISE and not re.fullmatch(r"\d{3,4}p", t)
                 and not _looks_random(t)]
        parts = list(dict.fromkeys(parts))
        if parts:
            out.append(parts)
    return out


def similarity(a, b):
    ca, cb = "".join(a), "".join(b)
    if not ca or not cb:
        return 0.0
    if ca == cb:
        return 1.0
    if re.findall(r"\d+", ca) != re.findall(r"\d+", cb):   # TV8 != TV8.5, TRT1 != TRT2
        return 0.0
    if min(len(ca), len(cb)) < 4:
        return 0.0
    return difflib.SequenceMatcher(None, ca, cb).ratio()


def is_private_url(url):
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    if host in ("localhost", "") or host.endswith(".local"):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved


def make_entry(ch, src, internal=False):
    return {"name": ch["name"], "url": ch["url"], "key": ch["key"], "src": src,
            "internal": internal, "tokens": name_tokens(ch["name"])}


def find_candidates(ch, entries, exclude_keys=(), allow_private=False, limit=MAX_CANDIDATES):
    """Kanal için en olası aday girdileri [(puan, girdi)] — en iyi önce."""
    wanted = [(name_tokens(ch["name"]), 1.0)] + [(t, URL_WORD_WEIGHT) for t in url_name_candidates(ch["url"])]
    wanted = [(t, w) for t, w in wanted if t]
    best = {}
    for e in entries:
        if e["key"] in exclude_keys:
            continue
        if not allow_private and not e["internal"] and is_private_url(e["url"]):
            continue
        score = max((similarity(t, e["tokens"]) * w for t, w in wanted), default=0.0)
        if score >= MIN_SCORE and (e["key"] not in best or score > best[e["key"]][0]):
            best[e["key"]] = (score, e)
    ranked = sorted(best.values(), key=lambda x: (-x[0], not x[1]["internal"]))
    return ranked[:limit]


# --------------------------------------------------------------------------
# Yayın sağlık kontrolü
# --------------------------------------------------------------------------
def _open(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    return urllib.request.urlopen(req, timeout=timeout)


def _read_some(resp, want=1024, max_seconds=4.0):
    buf, end = b"", time.time() + max_seconds
    while len(buf) < want and time.time() < end:
        chunk = resp.read1(8192) if hasattr(resp, "read1") else resp.read(8192)
        if not chunk:
            break
        buf += chunk
    return buf


def _is_text(data):
    """Gövde okunabilir metin mi (HTML/hata sayfası), yoksa ikili medya verisi mi?"""
    if not data or b"\x00" in data:
        return False
    printable = sum(1 for b in data[:512] if b in (9, 10, 13) or 32 <= b < 127 or b >= 0xC2)
    return printable / len(data[:512]) > 0.95


def _probe(url, timeout, depth):
    if depth > 3:
        return "dead", "iç içe liste çok derin"
    if not is_http_url(url):
        return "dead", "geçersiz bağlantı"
    with _open(url, timeout) as r:
        ctype = (r.headers.get("Content-Type") or "").lower()
        head = _read_some(r, 1024, 4.0)
        if head.lstrip(b"\xef\xbb\xbf \r\n\t").startswith(b"#EXTM3U"):
            body = head
            while len(body) < 1_000_000:
                chunk = r.read(65536)
                if not chunk:
                    break
                body += chunk
            base = r.geturl()
        else:
            # Yanlış içerik türü gönderen sunucular olur (ör. .ts için text/*): karar gövdeye göre verilir.
            if "html" in ctype or (ctype.startswith("text/") and _is_text(head)):
                return "dead", "yayın yerine sayfa/metin döndü"
            return ("ok", "") if len(head) >= 100 else ("dead", "veri gelmiyor")
    lines = [l.strip() for l in decode_bytes(body).splitlines() if l.strip()]
    if any(l.startswith("#EXT-X-STREAM-INF") for l in lines):          # ana liste
        for i, l in enumerate(lines):
            if l.startswith("#EXT-X-STREAM-INF"):
                nxt = next((x for x in lines[i + 1:] if not x.startswith("#")), None)
                if nxt:
                    return _probe(urllib.parse.urljoin(base, nxt), timeout, depth + 1)
        return "dead", "alt liste yok"
    seg = next((l for l in lines if not l.startswith("#")), None)
    if seg is None:
        m = next((re.search(r'URI="([^"]+)"', l) for l in lines if l.startswith("#EXT-X-MAP")), None)
        seg = m.group(1) if m else None
    if seg is None:
        return "dead", "listede parça yok"
    with _open(urllib.parse.urljoin(base, seg), timeout) as r:
        got = _read_some(r, 188, 4.0)
    return ("ok", "") if len(got) >= 16 else ("dead", "ilk parça boş")


def probe_stream(url, timeout=7):
    """("ok" | "dead" | "unknown", neden). 'unknown': erişim engeli gibi — tarayıcıda çalışıyor olabilir,
    bu yüzden asla otomatik değiştirilmez."""
    try:
        return _probe(url, timeout, 0)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 407, 429, 451):
            return "unknown", f"erişim reddedildi (HTTP {e.code})"
        return "dead", f"HTTP {e.code}"
    except urllib.error.URLError as e:
        reason = getattr(e, "reason", e)
        if "CERTIFICATE" in str(reason).upper():
            return "unknown", "sertifika hatası"
        return "dead", f"bağlantı kurulamadı ({reason})"
    except (socket.timeout, TimeoutError):
        return "dead", "zaman aşımı"
    except Exception as e:  # noqa: BLE001
        return "dead", (str(e)[:80] or e.__class__.__name__)


def check_stream(url):
    """Geçici ağ dalgalanması yüzünden canlı linki ölü saymamak için ölü sonucu bir kez yeniden dener."""
    state, why = probe_stream(url)
    if state == "dead":
        time.sleep(1.5)
        state, why = probe_stream(url, timeout=10)
    return state, why


# --------------------------------------------------------------------------
# Katalog
# --------------------------------------------------------------------------
class Catalog:
    TTL = 1800

    def __init__(self):
        self._lock = threading.Lock()
        self._cache = {}

    def _one(self, url):
        with self._lock:
            hit = self._cache.get(url)
        if hit and time.time() - hit[0] < self.TTL:
            return hit[1], None
        try:
            items = parse_source(decode_bytes(fetch_bytes(url, timeout=20)))
        except Exception as e:  # noqa: BLE001
            return [], f"{urllib.parse.urlsplit(url).hostname}: {e}"
        host = urllib.parse.urlsplit(url).hostname or "kaynak"
        entries = [make_entry(c, host) for c in items]
        with self._lock:
            self._cache[url] = (time.time(), entries)
        return entries, None

    def load(self, sources):
        entries, errors = [], []
        if not sources:
            return entries, errors
        with ThreadPoolExecutor(min(4, len(sources))) as pool:
            for got, err in pool.map(self._one, sources):
                entries.extend(got)
                if err:
                    errors.append(err)
        return entries, errors


# --------------------------------------------------------------------------
# Onarım yöneticisi
# --------------------------------------------------------------------------
class RepairManager:
    def __init__(self, lib, allow_private=False, workers=6):
        self.lib = lib
        self.allow_private = allow_private
        self.workers = workers
        self.catalog = Catalog()
        self._lock = threading.Lock()
        self._thread = None
        self._cancel = threading.Event()
        self._job = 0
        self._state = self._idle()

    @staticmethod
    def _idle():
        return {"running": False, "job": 0, "scope": "", "total": 0, "done": 0, "ok": 0, "healed": 0,
                "failed": 0, "unknown": 0, "log": [], "errors": [], "cancelled": False}

    def sources(self):
        s = list(DEFAULT_SOURCES) if self.lib.settings["use_default_sources"] else []
        for u in self.lib.settings["repair_sources"]:
            if u not in s:
                s.append(u)
        return s

    def status(self):
        with self._lock:
            return copy.deepcopy(self._state)

    def cancel(self):
        self._cancel.set()

    def _log(self, name, status, detail=""):
        with self._lock:
            self._state["log"].append({"name": name, "status": status, "detail": detail})
            del self._state["log"][:-200]

    def _bump(self, **inc):
        with self._lock:
            for k, v in inc.items():
                self._state[k] += v

    # -- hedefler ----------------------------------------------------------
    def _collect(self, scope, list_id):
        with self.lib.lock:
            if scope == "list":
                lst = self.lib.find_list(list_id)
                chans = [dict(c) for c in lst["channels"].values()] if lst else []
            else:
                chans = list(self.lib.all_channels().values())
        seen, out = set(), []
        for c in chans:
            if c["key"] not in seen:
                seen.add(c["key"])
                out.append(c)
        return out

    def start(self, scope="list", list_id=None):
        with self._lock:
            if self._thread and self._thread.is_alive():
                return False, "Bir kontrol zaten çalışıyor"
        targets = self._collect(scope, list_id)
        if not targets:
            return False, "Kontrol edilecek kanal yok"
        with self._lock:
            self._job += 1
            self._cancel.clear()
            self._state = dict(self._idle(), running=True, job=self._job, scope=scope, total=len(targets))
            self._thread = threading.Thread(target=self._run, args=(targets,), daemon=True)
            self._thread.start()
        return True, ""

    # -- iş akışı ----------------------------------------------------------
    def _check(self, ch):
        if self._cancel.is_set():
            return None
        return check_stream(ch["url"])

    def _entries(self):
        external, errors = self.catalog.load(self.sources())
        internal = [make_entry(c, "listelerinizden", internal=True)
                    for c in self.lib.all_channels().values() if c.get("health") != "dead"]
        return internal + external, errors

    def _heal(self, ch, entries):
        """(onarıldı mı, ayrıntı)"""
        exclude = {ch["key"], *ch.get("alt_keys", [])}
        for alt in ch.get("alt_urls", []):             # aynı kanalın başka gruptaki satırından gelen yedek link
            if self._cancel.is_set():
                return False, "iptal edildi"
            if channel_key(alt) in exclude:
                continue
            if probe_stream(alt, timeout=8)[0] == "ok" and self.lib.apply_heal(ch["key"], alt, "listedeki yedek bağlantı"):
                return True, "aynı adlı yedek bağlantı çalışıyor"
        cands = find_candidates(ch, entries, exclude, self.allow_private)
        if not cands:
            return False, "katalogda eşleşen kanal yok"
        for score, e in cands:
            if self._cancel.is_set():
                return False, "iptal edildi"
            state, _why = probe_stream(e["url"], timeout=8)
            if state != "ok":
                continue
            if self.lib.apply_heal(ch["key"], e["url"], e["src"]):
                return True, f"“{e['name']}” bağlantısı bulundu ({e['src']})"
        return False, f"{len(cands)} aday denendi, çalışan çıkmadı"

    def _run(self, targets):
        try:
            dead = []
            with ThreadPoolExecutor(self.workers) as pool:
                futs = {pool.submit(self._check, ch): ch for ch in targets}
                for f in as_completed(futs):
                    ch, res = futs[f], f.result()
                    if res is None:
                        continue
                    state, why = res
                    if state == "ok":
                        self.lib.mark_health(ch["key"], "ok")
                        self._bump(ok=1, done=1)
                        self._log(ch["name"], "ok")
                    elif state == "unknown":
                        self._bump(unknown=1, done=1)
                        self._log(ch["name"], "unknown", why)
                    else:
                        self.lib.mark_health(ch["key"], "dead")
                        dead.append((ch, why))
            if dead and not self._cancel.is_set():
                entries, errors = self._entries()
                with self._lock:
                    self._state["errors"] = errors
                with ThreadPoolExecutor(4) as pool:
                    futs = {pool.submit(self._heal, ch, entries): (ch, why) for ch, why in dead}
                    for f in as_completed(futs):
                        ch, why = futs[f]
                        healed, detail = f.result()
                        if healed:
                            self._bump(healed=1, done=1)
                            self._log(ch["name"], "healed", detail)
                        else:
                            self._bump(failed=1, done=1)
                            self._log(ch["name"], "failed", f"pasif ({why}); {detail}")
        finally:
            self.lib.save()
            with self._lock:
                self._state["running"] = False
                self._state["cancelled"] = self._cancel.is_set()

    # -- tek kanal (oynatıcı hata verdiğinde) ------------------------------
    def repair_channel(self, channel_id):
        chans = [c for c in self.lib.all_channels().values() if c["id"] == channel_id]
        if not chans:
            return {"healed": False, "alive": False, "reason": "Kanal bulunamadı"}
        ch = chans[0]
        state, why = probe_stream(ch["url"])
        if state != "dead":
            return {"healed": False, "alive": True, "reason": "Bağlantı yanıt veriyor" + (f" ({why})" if why else "")}
        self.lib.mark_health(ch["key"], "dead")
        entries, errors = self._entries()
        healed, detail = self._heal(ch, entries)
        self.lib.save()
        new = next((c for c in self.lib.all_channels().values() if c["id"] == channel_id), ch)
        return {"healed": healed, "alive": False, "url": new["url"] if healed else "", "reason": detail,
                "errors": errors}

