/* 초곡샬레어린이집 앱 — 오프라인 캐시 서비스워커
   전략:
   - 설치 시 작은 껍데기 자산을 미리 캐시(실패해도 설치는 계속)
   - index.html(공개용 샘플 화면, 큰 파일)은 첫 방문 후 백그라운드로 저장
   - 화면 이동(navigation)은 네트워크 우선 → 실패하면 캐시된 index.html
   - 정적 자산은 캐시 우선 + 백그라운드 갱신 */
const CACHE = 'chogok-chalet-v22';
const ASSETS = [
  './manifest.webmanifest',
  './apple-touch-icon.png',
  './icon-192.png',
  './icon-512.png'
];

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    // 작은 자산 먼저 — 하나가 실패해도 설치는 막지 않는다
    await Promise.all(ASSETS.map(url => cache.add(url).catch(() => {})));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', event => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;

  if (req.mode === 'navigate') {
    event.respondWith((async () => {
      try {
        const res = await fetch(req);
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then(c => c.put('./index.html', copy)).catch(() => {});
        }
        return res;
      } catch (e) {
        const cached = await caches.match('./index.html', { ignoreSearch: true })
          || await caches.match('./', { ignoreSearch: true })
          || await caches.match(req, { ignoreSearch: true });
        if (cached) return cached;
        return new Response(
          '<!doctype html><meta charset="utf-8"><title>오프라인</title>' +
          '<div style="font-family:-apple-system,sans-serif;padding:48px 24px;text-align:center;color:#2B333A">' +
          '<h2>오프라인 상태예요</h2><p>인터넷에 연결한 뒤 다시 열어 주세요.</p></div>',
          { headers: { 'Content-Type': 'text/html; charset=utf-8' } }
        );
      }
    })());
    return;
  }

  event.respondWith((async () => {
    const cached = await caches.match(req, { ignoreSearch: true });
    const network = fetch(req).then(res => {
      if (res && res.ok) {
        const copy = res.clone();
        caches.open(CACHE).then(c => c.put(req, copy)).catch(() => {});
      }
      return res;
    }).catch(() => cached);
    return cached || network;
  })());
});
