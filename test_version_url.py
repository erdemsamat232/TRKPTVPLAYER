import urllib.request
import ssl

urls = [
    "https://raw.githubusercontent.com/erdemsamat232/Turk_IPTV_Desktop_v8/master/version.json",
    "https://raw.githubusercontent.com/erdemsamat232/Turk_IPTV_Desktop_v8/main/version.json",
    "https://raw.githubusercontent.com/erdemsamat232/TRKPTVPLAYER/master/version.json",
    "https://raw.githubusercontent.com/erdemsamat232/TRKPTVPLAYER/main/version.json"
]

ctx = ssl.create_default_context()
for url in urls:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, context=ctx, timeout=5) as resp:
            print("FOUND:", url, resp.read().decode('utf-8'))
            break
    except Exception as e:
        print("FAILED:", url, e)
