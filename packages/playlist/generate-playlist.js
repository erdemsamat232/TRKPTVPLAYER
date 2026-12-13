const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

// Environment variables and paths
const OUTPUT_DIR = process.argv[2] || process.env.OUTPUT_DIR || './public';
const SOURCE_URL = process.env.SOURCE_URL || 'https://iptv-org.github.io/iptv/countries/tr.m3u';
const CUSTOM_M3U_PATH = process.env.CUSTOM_M3U_PATH || './ozel-kanallar.m3u';
const YT_COOKIES_PATH = process.env.YT_COOKIES_PATH || './cookies.txt';
const USER_AGENT = process.env.USER_AGENT || 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36';
const REMOVE_NOT_WORKING = process.env.REMOVE_NOT_WORKING === '1';

const YOUTUBE_CHANNELS = [
  // ULUSAL KANALLAR
  { name: 'ATV', tvgId: 'ATV.tr', logo: 'https://imgur.com', group: 'Ulusal', ytUrl: 'https://www.youtube.com/@atv/live' },
  { name: 'Kanal D', tvgId: 'KanalD.tr', logo: 'https://imgur.com', group: 'Ulusal', ytUrl: 'https://www.youtube.com/@kanald/live' },
  { name: 'Show TV', tvgId: 'ShowTV.tr', logo: 'https://imgur.com', group: 'Ulusal', ytUrl: 'https://www.youtube.com/@showtv/live' },
  { name: 'Star TV', tvgId: 'StarTV.tr', logo: 'https://imgur.com', group: 'Ulusal', ytUrl: 'https://www.youtube.com/@startv/live' },
  { name: 'NOW', tvgId: 'NOW.tr', logo: 'https://imgur.com', group: 'Ulusal', ytUrl: 'https://www.youtube.com/@NOWTurkiye/live' },
  { name: 'TV8', tvgId: 'TV8.tr', logo: 'https://imgur.com', group: 'Ulusal', ytUrl: 'https://www.youtube.com/@TV8/live' },

  // HABER KANALLARI
  { name: 'TRT Haber', tvgId: 'TRTHaber.tr', logo: 'https://imgur.com', group: 'Haber', ytUrl: 'https://www.youtube.com/@trthaber/live' },
  { name: 'Habertürk TV', tvgId: 'HaberturkTV.tr', logo: 'https://imgur.com', group: 'Haber', ytUrl: 'https://www.youtube.com/@HaberturkTV/live' },
  { name: 'Halk TV', tvgId: 'HalkTV.tr', logo: 'https://imgur.com', group: 'Haber', ytUrl: 'https://www.youtube.com/@halktv/live' },
  { name: 'NTV', tvgId: 'NTV.tr', logo: 'https://imgur.com', group: 'Haber', ytUrl: 'https://www.youtube.com/@ntv/live' },
  { name: 'CNN Türk', tvgId: 'CNNTurk.tr', logo: 'https://imgur.com', group: 'Haber', ytUrl: 'https://www.youtube.com/@cnnturk/live' },
  { name: 'Sözcü TV', tvgId: 'SozcuTV.tr', logo: 'https://imgur.com', group: 'Haber', ytUrl: 'https://www.youtube.com/@SozcuTelevizyonu/live' },

  // SPOR KANALLARI
  { name: 'A Spor', tvgId: 'ASpor.tr', logo: 'https://imgur.com', group: 'Spor', ytUrl: 'https://www.youtube.com/@aspor/live' },
  { name: 'TRT Spor', tvgId: 'TRTSpor.tr', logo: 'https://imgur.com', group: 'Spor', ytUrl: 'https://www.youtube.com/@trtspor/live' },
  { name: 'TRT Spor Yıldız', tvgId: 'TRTSporYildiz.tr', logo: 'https://imgur.com', group: 'Spor', ytUrl: 'https://www.youtube.com/@trtsporyildiz/live' },
  { name: 'HT Spor', tvgId: 'HTSpor.tr', logo: 'https://imgur.com', group: 'Spor', ytUrl: 'https://www.youtube.com/@htspor/live' },

  // BELGESEL KANALLARI
  { name: 'TRT Belgesel', tvgId: 'TRTBelgesel.tr', logo: 'https://imgur.com', group: 'Belgesel', ytUrl: 'https://www.youtube.com/@trtbelgesel/live' },

  // MÜZİK KANALLARI
  { name: 'Kral Pop TV', tvgId: 'KralPop.tr', logo: 'https://imgur.com', group: 'Müzik', ytUrl: 'https://www.youtube.com/@kralmuzik/live' },
  { name: 'Number1 Türk TV', tvgId: 'Number1Turk.tr', logo: 'https://imgur.com', group: 'Müzik', ytUrl: 'https://www.youtube.com/@Number1TurkTV/live' },
  { name: 'PowerTürk TV', tvgId: 'PowerTurkTV.tr', logo: 'https://imgur.com', group: 'Müzik', ytUrl: 'https://www.youtube.com/@powerturk/live' }
];

function parseM3uContent(rawM3u) {
  const lines = rawM3u.split('\n').map(l => l.trim()).filter(Boolean);
  const channels = [];

  for (let i = 0; i < lines.length; i++) {
    if (lines[i].startsWith('#EXTINF:')) {
      const info = lines[i];
      const url = lines[i + 1];
      if (url && !url.startsWith('#')) {
        const nameMatch = info.match(/,(.*)$/);
        const name = nameMatch ? nameMatch[1].trim() : 'Bilinmeyen Kanal';
        channels.push({ info, url, name });
        i++;
      }
    }
  }
  return channels;
}

function getYoutubeStreamUrl(ytUrl) {
  try {
    const hasCookies = fs.existsSync(YT_COOKIES_PATH) && fs.statSync(YT_COOKIES_PATH).size > 0;
    const cookieArg = hasCookies ? `--cookies "${YT_COOKIES_PATH}"` : '';
    const cmd = `yt-dlp ${cookieArg} -g -f best --user-agent "${USER_AGENT}" "${ytUrl}"`;
    const url = execSync(cmd, { stdio: ['pipe', 'pipe', 'ignore'] }).toString().trim();
    return url.startsWith('http') ? url : null;
  } catch {
    return null;
  }
}

async function checkStream(url) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 8000);

  try {
    const res = await fetch(url, {
      headers: { 'User-Agent': USER_AGENT },
      signal: controller.signal
    });
    clearTimeout(timeoutId);

    if (!res.ok) return false;
    const contentType = res.headers.get('content-type') || '';
    const text = await res.text();

    return (
      text.includes('#EXTM3U') ||
      text.includes('<MPD') ||
      contentType.includes('audio/') ||
      contentType.includes('mpegurl')
    );
  } catch {
    clearTimeout(timeoutId);
    return false;
  }
}

async function main() {
  const validEntries = ['#EXTM3U'];
  let workingCount = 0;
  let removedCount = 0;

  // 1. CUSTOM M3U
  if (fs.existsSync(CUSTOM_M3U_PATH)) {
    console.log(`Reading custom list: ${CUSTOM_M3U_PATH}`);
    const customRaw = fs.readFileSync(CUSTOM_M3U_PATH, 'utf8');
    const customChannels = parseM3uContent(customRaw);

    for (const ch of customChannels) {
      const isWorking = await checkStream(ch.url);
      if (isWorking || !REMOVE_NOT_WORKING) {
        validEntries.push(`${ch.info}\n${ch.url}`);
        if (isWorking) workingCount++;
        console.log(`[CUSTOM - ${isWorking ? 'WORKING' : 'KEPT'}] ${ch.name}`);
      } else {
        removedCount++;
        console.log(`[CUSTOM - REMOVED] ${ch.name}`);
      }
    }
  }

  // 2. FETCH MAIN LIST
  console.log(`\nFetching main list: ${SOURCE_URL}`);
  const response = await fetch(SOURCE_URL);
  if (!response.ok) {
    throw new Error(`Failed to fetch main list! HTTP Code: ${response.status}`);
  }

  const rawM3u = await response.text();
  const channels = parseM3uContent(rawM3u);

  for (const ch of channels) {
    const isCustomYt = YOUTUBE_CHANNELS.some(
      yt => yt.name.toLowerCase() === ch.name.toLowerCase()
    );
    if (isCustomYt) continue;

    const isWorking = await checkStream(ch.url);
    if (isWorking) {
      validEntries.push(`${ch.info}\n${ch.url}`);
      workingCount++;
      console.log(`[WORKING] ${ch.name}`);
    } else if (!REMOVE_NOT_WORKING) {
      validEntries.push(`${ch.info}\n${ch.url}`);
      console.log(`[NOT WORKING - KEPT] ${ch.name}`);
    } else {
      removedCount++;
      console.log(`[NOT WORKING - REMOVED] ${ch.name}`);
    }
  }

  // 3. YOUTUBE LIVE STREAMS
  const cookieActive = fs.existsSync(YT_COOKIES_PATH) && fs.statSync(YT_COOKIES_PATH).size > 0;
  console.log(`\nUpdating YouTube streams (Cookies: ${cookieActive ? 'ACTIVE' : 'INACTIVE'})...`);

  for (const yt of YOUTUBE_CHANNELS) {
    const streamUrl = getYoutubeStreamUrl(yt.ytUrl);
    if (streamUrl) {
      const extinf = `#EXTINF:-1 tvg-id="${yt.tvgId}" tvg-logo="${yt.logo}" group-title="${yt.group}",${yt.name}`;
      validEntries.push(`${extinf}\n${streamUrl}`);
      workingCount++;
      console.log(`[UPDATED - YT] ${yt.name}`);
    } else {
      console.log(`[FAILED - YT] Could not fetch link for ${yt.name}`);
    }
  }

  if (!fs.existsSync(OUTPUT_DIR)) {
    fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  }

  const outputPath = path.join(OUTPUT_DIR, 'tr.m3u');
  fs.writeFileSync(outputPath, validEntries.join('\n') + '\n', 'utf8');

  console.log(`\nDone! Working: ${workingCount}, Removed: ${removedCount}`);
  console.log(`Saved to: ${outputPath}`);
}

main().catch(err => {
  console.error('Critical Error:', err.message);
  process.exit(1);
});
