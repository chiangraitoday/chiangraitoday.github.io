/* Phone notifications only (24 Dec 2026, step 74). It keeps no copy of the page: old air data is worse than none. */
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));
self.addEventListener("push", e => {
  let m = {}; try { m = e.data.json() } catch (x) {}
  if (!m.t) m = { t: "Chiang Rai Today", b: "", u: "/" };
  e.waitUntil(self.registration.showNotification(m.t, { body: m.b, icon: "/icon-192.png?v=2", tag: m.k || "crt", renotify: true, data: { u: m.u || "/" } }));
});
self.addEventListener("notificationclick", e => {
  e.notification.close();
  let u = new URL((e.notification.data || {}).u || "/", self.location.origin); if (u.origin !== self.location.origin) u = new URL("/", self.location.origin);
  e.waitUntil(self.clients.openWindow(u.href));
});
