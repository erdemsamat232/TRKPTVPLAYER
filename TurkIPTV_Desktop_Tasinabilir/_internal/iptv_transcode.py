# SPDX-License-Identifier: MIT
"""Codec köprüsü: tarayıcının (WebView2/Chromium) çalamadığı ses/video codec'lerini ffmpeg ile anında
dönüştürüp yerel bir adresten akıtır.

Desteklenen girdiler (ffmpeg'in çözebildiği her şey; öne çıkanlar):
  Video : H.265/HEVC, VP9, AV1, MPEG-2, MPEG-4 ASP (Xvid/DivX), VC-1, H.263, 10-bit/4:2:2 H.264
  Ses   : AC-3, E-AC-3 (Dolby Digital Plus), DTS, MP2, AAC-LATM, Opus, Vorbis, FLAC
Çıktı  : H.264 + AAC (fMP4)  |  yalnızca ses ise MP3  |  tarayıcı H.264 çalamıyorsa VP8 + Opus (WebM)

Güvenlik: sunucu yalnızca 127.0.0.1'e bağlanır ve her istekte rastgele bir oturum anahtarı ister; böylece
tarayıcıdaki başka bir sayfa bu köprüyü kullanamaz.
"""
import atexit
import collections
import http.server
import os
import re
import secrets
import shutil
import tempfile
import time
import subprocess
import threading
import urllib.parse

from iptv_core import USER_AGENT, get_resource_path, is_http_url

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)   # Windows'ta konsol penceresi açılmasın

SUPPORTED_VIDEO = ["H.265 / HEVC", "VP9", "AV1", "MPEG-2", "MPEG-4 (Xvid/DivX)", "VC-1", "H.263",
                   "10-bit / 4:2:2 H.264"]
SUPPORTED_AUDIO = ["AC-3 (Dolby Digital)", "E-AC-3 (DD+)", "DTS", "MP2", "AAC-LATM", "Opus", "Vorbis", "FLAC"]


def find_ffmpeg():
    exe = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    local = get_resource_path(os.path.join("bin", exe))
    if os.path.isfile(local):
        return local
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg  # pip install imageio-ffmpeg: ffmpeg'i paketle birlikte getirir
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # noqa: BLE001
        return None


def probe_full(ffmpeg, url, timeout=15):
    """(açıldı mı, video codec, egzotik mi, ses codec, canlı mı). Canlı: süre bilgisi yok ('Duration: N/A')."""
    cmd = [ffmpeg, "-hide_banner", "-user_agent", USER_AGENT, "-analyzeduration", "3000000",
           "-probesize", "3000000", "-i", url]
    try:
        out = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.PIPE, timeout=timeout, creationflags=NO_WINDOW)
        err = out.stderr.decode("utf-8", "replace")
    except subprocess.TimeoutExpired as e:
        err = (e.stderr or b"").decode("utf-8", "replace") if isinstance(e.stderr, bytes) else ""
    if "Input #0" not in err:
        return False, None, False, None, False
    live = not re.search(r"Duration: \d", err)
    vcodec = acodec = None
    exotic = False
    for line in err.splitlines():
        m = re.search(r"Stream #\d+:\d+.*?: (Video|Audio): (\w+)", line)
        if not m or "attached pic" in line:
            continue
        if m.group(1) == "Video" and vcodec is None:
            vcodec = m.group(2).lower()
            exotic = bool(re.search(r"10le|10be|yuv4[24]\d?p|gbr|rgb", line))
        elif m.group(1) == "Audio" and acodec is None:
            acodec = m.group(2).lower()
    return True, vcodec, exotic, acodec, live


def probe_codecs(ffmpeg, url, timeout=15):
    """(açıldı mı, video codec, egzotik mi, ses codec). Egzotik: 10-bit / 4:2:2 / 4:4:4 vb."""
    return probe_full(ffmpeg, url, timeout)[:4]


TIMESHIFT_MINUTES = 90
TS_SEGMENT = 4   # sn


def build_timeshift_command(ffmpeg, url, vcodec, exotic, outdir, minutes=TIMESHIFT_MINUTES, seg=TS_SEGMENT):
    """Canlı yayını `minutes` dakikalık kayan pencereli yerel HLS'e yazar (H.264 + AAC, MPEG-TS parçaları)."""
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-user_agent", USER_AGENT]
    if url.lower().startswith("http"):
        cmd += ["-reconnect", "1", "-reconnect_streamed", "1", "-reconnect_delay_max", "5"]
    cmd += ["-fflags", "+genpts+discardcorrupt", "-analyzeduration", "4000000", "-probesize", "4000000",
            "-i", url, "-map", "0:v:0", "-map", "0:a:0?"]
    if vcodec == "h264" and not exotic:
        cmd += ["-c:v", "copy"]
    else:
        cmd += ["-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency", "-pix_fmt", "yuv420p",
                "-vf", "scale='min(1920,iw)':-2", "-g", str(seg * 25), "-sc_threshold", "0",
                "-force_key_frames", f"expr:gte(t,n_forced*{seg})"]
    cmd += ["-c:a", "aac", "-b:a", "128k", "-ac", "2", "-ar", "48000",
            "-f", "hls", "-hls_time", str(seg), "-hls_list_size", str(int(minutes * 60 / seg)),
            "-hls_flags", "delete_segments+omit_endlist+independent_segments+temp_file",
            "-hls_delete_threshold", "3",
            "-hls_segment_filename", os.path.join(outdir, "seg%d.ts"), os.path.join(outdir, "index.m3u8")]
    return cmd


def build_command(ffmpeg, url, vcodec, exotic, h264_ok):
    """(komut listesi, içerik türü)"""
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-user_agent", USER_AGENT]
    if url.lower().startswith("http"):
        cmd += ["-reconnect", "1", "-reconnect_streamed", "1", "-reconnect_delay_max", "5"]
    cmd += ["-fflags", "+genpts+discardcorrupt", "-analyzeduration", "4000000", "-probesize", "4000000",
            "-i", url]
    if vcodec is None:                                   # yalnızca ses (radyo)
        return cmd + ["-map", "0:a:0", "-vn", "-c:a", "libmp3lame", "-b:a", "128k", "-ac", "2",
                      "-ar", "44100", "-f", "mp3", "pipe:1"], "audio/mpeg"
    if h264_ok:
        if vcodec == "h264" and not exotic:
            video = ["-c:v", "copy"]                     # video zaten uyumlu: yalnızca sesi dönüştür
        else:
            video = ["-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency",
                     "-pix_fmt", "yuv420p", "-vf", "scale='min(1920,iw)':-2", "-g", "50", "-sc_threshold", "0"]
        return (cmd + ["-map", "0:v:0", "-map", "0:a:0?"] + video +
                ["-c:a", "aac", "-b:a", "128k", "-ac", "2", "-ar", "48000", "-f", "mp4",
                 "-movflags", "frag_keyframe+empty_moov+default_base_moof", "pipe:1"]), "video/mp4"
    return (cmd + ["-map", "0:v:0", "-map", "0:a:0?", "-c:v", "libvpx", "-deadline", "realtime",
                   "-cpu-used", "8", "-b:v", "2M", "-pix_fmt", "yuv420p", "-vf", "scale='min(1280,iw)':-2",
                   "-c:a", "libopus", "-b:a", "96k", "-ac", "2", "-f", "webm", "pipe:1"]), "video/webm"


class Transcoder:
    def __init__(self):
        self.token = secrets.token_urlsafe(18)
        self.base = None
        self._lock = threading.Lock()
        self._server = None
        self._procs = set()
        self._ffmpeg = None
        self._checked = False
        self._ts = None   # etkin durdur-izle oturumu: {sid, dir, proc, url, started}
        atexit.register(self.shutdown)

    def ffmpeg_path(self):
        if not self._checked:
            self._ffmpeg, self._checked = find_ffmpeg(), True
        return self._ffmpeg

    def available(self):
        return bool(self.ffmpeg_path())

    def _track(self, proc, add):
        with self._lock:
            (self._procs.add if add else self._procs.discard)(proc)

    def start(self):
        with self._lock:
            if self._server:
                return self.base
            outer = self

            class Handler(http.server.BaseHTTPRequestHandler):
                protocol_version = "HTTP/1.0"   # bağlantı kapanınca akış biter (Content-Length gerekmez)

                def log_message(self, *a, **k):
                    pass

                def _fail(self, code, text):
                    try:
                        body = text.encode("utf-8")
                        self.send_response(code)
                        self.send_header("Content-Type", "text/plain; charset=utf-8")
                        self.send_header("Content-Length", str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)
                    except OSError:
                        pass

                def _serve_ts(self, path):
                    m = re.fullmatch(r"/t/([\w-]+)/(\w+)/([\w.]+)", path)
                    if not (m and secrets.compare_digest(m.group(1), outer.token)):
                        return self._fail(403, "yetkisiz")
                    sess = outer._ts
                    if not sess or sess["sid"] != m.group(2):
                        return self._fail(404, "oturum yok")
                    fp = os.path.join(sess["dir"], m.group(3))
                    try:
                        with open(fp, "rb") as f:
                            body = f.read()
                    except OSError:
                        return self._fail(404, "yok")
                    ctype = "application/vnd.apple.mpegurl" if fp.endswith(".m3u8") else "video/mp2t"
                    try:
                        self.send_response(200)
                        self.send_header("Content-Type", ctype)
                        self.send_header("Content-Length", str(len(body)))
                        self.send_header("Cache-Control", "no-store")
                        self.send_header("Access-Control-Allow-Origin", "*")
                        self.end_headers()
                        self.wfile.write(body)
                    except OSError:
                        pass

                def do_GET(self):
                    parts = urllib.parse.urlsplit(self.path)
                    if parts.path.startswith("/t/"):
                        return self._serve_ts(parts.path)
                    if not (parts.path.startswith("/s/") and secrets.compare_digest(parts.path[3:], outer.token)):
                        return self._fail(403, "yetkisiz")
                    q = urllib.parse.parse_qs(parts.query)
                    url = (q.get("u") or [""])[0]
                    h264_ok = (q.get("h264") or ["1"])[0] != "0"
                    if not is_http_url(url):
                        return self._fail(400, "geçersiz bağlantı")
                    ffmpeg = outer.ffmpeg_path()
                    if not ffmpeg:
                        return self._fail(503, "ffmpeg bulunamadı")
                    opened, vcodec, exotic, acodec = probe_codecs(ffmpeg, url)
                    if not opened or (vcodec is None and acodec is None):
                        return self._fail(502, "yayın açılamadı")
                    cmd, ctype = build_command(ffmpeg, url, vcodec, exotic, h264_ok)
                    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                            stderr=subprocess.PIPE, creationflags=NO_WINDOW)
                    outer._track(proc, True)
                    tail = collections.deque(maxlen=20)
                    threading.Thread(target=lambda: [tail.append(l) for l in proc.stderr], daemon=True).start()
                    try:
                        chunk = proc.stdout.read1(65536)
                        if not chunk:
                            proc.wait(timeout=3)
                            return self._fail(502, b"".join(tail).decode("utf-8", "replace")[-300:] or "dönüştürülemedi")
                        self.send_response(200)
                        self.send_header("Content-Type", ctype)
                        self.send_header("Cache-Control", "no-store")
                        self.send_header("Access-Control-Allow-Origin", "*")
                        self.end_headers()
                        while chunk:
                            self.wfile.write(chunk)
                            chunk = proc.stdout.read1(65536)
                    except (OSError, ValueError, subprocess.TimeoutExpired):
                        pass                          # tarayıcı kanalı değiştirdi/kapattı
                    finally:
                        proc.kill()
                        outer._track(proc, False)

            class Server(http.server.ThreadingHTTPServer):
                daemon_threads = True

            self._server = Server(("127.0.0.1", 0), Handler)
            self.base = f"http://127.0.0.1:{self._server.server_port}"
            threading.Thread(target=self._server.serve_forever, daemon=True).start()
            return self.base

    def url_for(self, src_url, h264=True):
        base = self.start()
        return f"{base}/s/{self.token}?" + urllib.parse.urlencode({"u": src_url, "h264": "1" if h264 else "0"})

    # -- durdur-izle (canlı yayın tamponu) ----------------------------------
    def stop_timeshift(self, only=None):
        """Etkin oturumu durdurur; `only` verilirse yalnızca o oturum etkinse (yeni oturuma dokunmaz)."""
        with self._lock:
            sess = self._ts
            if sess is None or (only is not None and sess is not only):
                sess = only if only is not None else None
            else:
                self._ts = None
        if not sess:
            return
        try:
            sess["proc"].kill()
        except OSError:
            pass
        shutil.rmtree(sess["dir"], ignore_errors=True)

    def start_timeshift(self, url, minutes=TIMESHIFT_MINUTES, wait=30):
        """Canlı yayını yerel HLS tamponuna yazmaya başlar. Tek oturum: yenisi eskisini durdurur.
        Dönüş: {ok, url} ya da {ok: False, reason: 'vod'|'audio'|'open'|'ffmpeg'|'timeout'|..., error}"""
        self.stop_timeshift()
        ffmpeg = self.ffmpeg_path()
        if not ffmpeg:
            return {"ok": False, "reason": "ffmpeg", "error": "ffmpeg bulunamadı"}
        if not is_http_url(url):
            return {"ok": False, "reason": "url", "error": "geçersiz bağlantı"}
        opened, vcodec, exotic, _acodec, live = probe_full(ffmpeg, url)
        if not opened:
            return {"ok": False, "reason": "open", "error": "yayın açılamadı"}
        if vcodec is None:
            return {"ok": False, "reason": "audio", "error": "yalnızca ses: tampon yok"}
        if not live:
            return {"ok": False, "reason": "vod", "error": "yayın canlı değil"}
        base = self.start()
        outdir = tempfile.mkdtemp(prefix="turkiptv_ts_")
        sid = secrets.token_hex(4)
        cmd = build_timeshift_command(ffmpeg, url, vcodec, exotic, outdir, minutes)
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.PIPE, creationflags=NO_WINDOW)
        tail = collections.deque(maxlen=20)
        threading.Thread(target=lambda: [tail.append(l) for l in proc.stderr], daemon=True).start()
        sess = {"sid": sid, "dir": outdir, "proc": proc, "url": url, "started": time.time()}
        with self._lock:
            self._ts = sess
        playlist = os.path.join(outdir, "index.m3u8")
        deadline = time.time() + wait
        while time.time() < deadline:
            if self._ts is not sess:                       # arada başka kanal açıldı
                self.stop_timeshift(only=sess)
                return {"ok": False, "reason": "superseded", "error": "yeni kanal açıldı"}
            if proc.poll() is not None:
                err = b"".join(tail).decode("utf-8", "replace")[-300:]
                self.stop_timeshift(only=sess)
                return {"ok": False, "reason": "ffmpeg", "error": err or "ffmpeg durdu"}
            try:
                with open(playlist, "r", encoding="utf-8") as f:
                    if f.read().count("#EXTINF") >= 1:
                        return {"ok": True, "sid": sid, "minutes": minutes,
                                "url": f"{base}/t/{self.token}/{sid}/index.m3u8"}
            except OSError:
                pass
            time.sleep(0.4)
        self.stop_timeshift(only=sess)
        return {"ok": False, "reason": "timeout", "error": "tampon zamanında hazırlanamadı"}

    def timeshift_alive(self):
        with self._lock:
            sess = self._ts
        return bool(sess and sess["proc"].poll() is None)

    def shutdown(self):
        self.stop_timeshift()
        with self._lock:
            procs, self._procs = list(self._procs), set()
            server, self._server = self._server, None
        for p in procs:
            try:
                p.kill()
            except OSError:
                pass
        if server:
            server.shutdown()
