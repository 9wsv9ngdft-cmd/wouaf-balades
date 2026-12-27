// 🪞 L'écran dans Safari : http://ecran-brief.local:8000 (Wi-Fi de la maison seulement).
// Montre l'image réellement affichée (lue dans la mémoire de l'écran, sans la modifier) et rejoue les gestes faits sur la page.
// Tâche à part, une image à la fois, seulement quand quelqu'un regarde : l'écran n'attend jamais le téléphone.
#pragma once
#include <atomic>
#include <algorithm>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <unistd.h>
#include "lvgl.h"
#ifdef USE_ESP32
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <esp_lcd_panel_rgb.h>
#include "esphome/components/mipi_rgb/mipi_rgb.h"
#else
#include <thread>
#include <sys/mman.h>
#endif

namespace miroir {

static const int L = 800, H = 480, PORT = 8000, CLIENTS = 4;
static const uint8_t *image = nullptr;   // RGB565, L × H
static bool inverse = false;             // octets inversés dans la mémoire de l'écran
static std::atomic<bool> allume{true};   // tenu à jour par la boucle principale
static std::atomic<bool> reveil{false};  // geste reçu alors que l'écran est éteint
static std::atomic<bool> geste{false};   // un geste attend d'être rejoué
static int g_x0, g_y0, g_x1, g_y1, g_ms;

static const char PAGE[] = R"HTML(<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-status-bar-style" content="black">
<title>L'écran de la maison</title><style>
html,body{margin:0;height:100%;background:#0b0e13;color:#f3efe6;font:16px -apple-system,system-ui,sans-serif;overscroll-behavior:none}
body{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;min-height:100dvh}
canvas{width:min(100vw,calc((100dvh - 60px)*5/3));aspect-ratio:5/3;border-radius:10px;background:#1a2130;touch-action:none;transition:opacity .4s;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}
canvas.off{opacity:.25}p{margin:0;padding:0 16px;text-align:center;color:#b6becb;min-height:1.3em}
@media(orientation:landscape) and (max-height:500px){body{gap:4px}canvas{width:min(100vw,calc((100dvh - 28px)*5/3))}p{font-size:14px}}
</style></head><body><canvas id="c" width="800" height="480" role="img" aria-label="Image de l'écran de la maison"></canvas><p id="m" role="status">Je demande l'image…</p><script>
const c=document.getElementById('c'),x=c.getContext('2d'),m=document.getElementById('m'),im=x.createImageData(800,480),o=new Uint32Array(im.data.buffer);
let vu=Date.now(),pause=false,vite=0,rate=0,minuteur;
const dire=t=>{if(m.textContent!==t)m.textContent=t};
async function tour(){
  clearTimeout(minuteur);
  if(document.hidden)return;
  if(Date.now()-vu>600000){pause=true;c.className='off';dire("En pause. Touche l'image pour reprendre.");return}
  const stop=new AbortController(),lim=setTimeout(()=>stop.abort(),15000);
  try{
    const r=await fetch('/image',{cache:'no-store',signal:stop.signal}),b=await r.arrayBuffer();
    if(!r.ok||b.byteLength!==768000)throw 0;
    const d=new DataView(b),le=r.headers.get('X-Ordre')!=='gros',on=r.headers.get('X-Allume')==='1';
    for(let i=0;i<384000;i++){const v=d.getUint16(i*2,le),R=v>>11,G=v>>5&63,B=v&31;o[i]=0xff000000|(B<<3|B>>2)<<16|(G<<2|G>>4)<<8|(R<<3|R>>2)}
    x.putImageData(im,0,0);rate=0;c.className=on?'':'off';
    dire(on?"En direct. Touche ou glisse comme sur l'écran.":"L'écran est éteint. Touche l'image pour le rallumer.");
  }catch(e){if(++rate>2){c.className='off';dire("L'écran ne répond pas. Es-tu sur le Wi-Fi de la maison ?")}}
  clearTimeout(lim);
  clearTimeout(minuteur);minuteur=setTimeout(tour,rate?3000:Date.now()<vite?150:1500);
}
let a=null;
const ou=e=>{const r=c.getBoundingClientRect();return[Math.max(0,Math.min(799,Math.round((e.clientX-r.left)/r.width*800))),Math.max(0,Math.min(479,Math.round((e.clientY-r.top)/r.height*480)))]};
c.onpointerdown=e=>{if(!e.isPrimary)return;c.setPointerCapture(e.pointerId);a=[...ou(e),Date.now()]};
c.onpointercancel=()=>{a=null};
c.onpointerup=e=>{
  if(!a)return;const[u,v,t]=a,[w,z]=ou(e),d=Date.now()-t;a=null;vu=Date.now();vite=vu+5000;
  if(pause){pause=false;tour();return}
  fetch(`/geste?${u},${v},${w},${z},${Math.min(d,2000)}`,{method:'POST',headers:{'X-Ecran':'1'}}).catch(()=>{});
  if(!rate){clearTimeout(minuteur);minuteur=setTimeout(tour,400)}
};
document.addEventListener('visibilitychange',()=>{if(!document.hidden){vu=Date.now();pause=false;tour()}});
tour();
</script></body></html>)HTML";

static bool envoyer(int s, const char *p, size_t n) {
  while (n) {
    int k = send(s, p, std::min<size_t>(n, 5760), 0);
    if (k <= 0) return false;   // téléphone parti, ou plus de 4 s sans rien recevoir
    p += k; n -= k;
#ifdef USE_ESP32
    vTaskDelay(1);
#endif
  }
  return true;
}
static void repondre(int s, const char *etat, const char *type, const char *plus, const char *corps, size_t n) {
  char t[256];
  int k = snprintf(t, sizeof t, "HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %u\r\nCache-Control: no-store\r\nConnection: close\r\n%s\r\n", etat, type, (unsigned) n, plus);
  if (envoyer(s, t, k) && n) envoyer(s, corps, n);
}
static void servir(int s) {
  static char q[1536];
  int n = 0;
  while (n < (int) sizeof q - 1) {
    int k = recv(s, q + n, sizeof q - 1 - n, 0);
    if (k <= 0) return;
    n += k; q[n] = 0;
    if (strstr(q, "\r\n\r\n")) break;
  }
  q[n] = 0;
  if (!strncmp(q, "GET / ", 6)) { repondre(s, "200 OK", "text/html; charset=utf-8", "", PAGE, sizeof PAGE - 1); return; }
  if (!strncmp(q, "GET /image", 10)) {
    if (!image) { repondre(s, "503 Service Unavailable", "text/plain", "", "", 0); return; }
    char h[64];
    snprintf(h, sizeof h, "X-Allume: %d\r\nX-Ordre: %s\r\n", allume.load() ? 1 : 0, inverse ? "gros" : "petit");
    repondre(s, "200 OK", "application/octet-stream", h, (const char *) image, L * H * 2);
    return;
  }
  // X-Ecran : un autre site ouvert sur le téléphone ne peut pas l'ajouter, donc pas toucher l'écran à notre place
  if (!strncmp(q, "POST /geste?", 12) && (strstr(q, "\r\nX-Ecran:") || strstr(q, "\r\nx-ecran:"))) {
    int a, b, c, d, ms;
    if (sscanf(q + 12, "%d,%d,%d,%d,%d", &a, &b, &c, &d, &ms) != 5) { repondre(s, "400 Bad Request", "text/plain", "", "", 0); return; }
    if (!allume) reveil = true;   // comme le doigt : le premier toucher rallume, sans appuyer sur un bouton
    else if (!geste) {
      g_x0 = std::clamp(a, 0, L - 1); g_y0 = std::clamp(b, 0, H - 1); g_x1 = std::clamp(c, 0, L - 1); g_y1 = std::clamp(d, 0, H - 1); g_ms = std::clamp(ms, 60, 2000);
      geste = true;
    }
    repondre(s, "204 No Content", "text/plain", "", "", 0);
    return;
  }
  repondre(s, "404 Not Found", "text/plain", "", "", 0);
}
static void regler(int s) {
  struct timeval t { 4, 0 };
  setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &t, sizeof t);
  setsockopt(s, SOL_SOCKET, SO_SNDTIMEO, &t, sizeof t);
}
static void tache(void *) {
  int ecoute = -1, cl[CLIENTS];
  std::fill(cl, cl + CLIENTS, -1);
  while (true) {
    if (ecoute < 0) {
      sockaddr_in ad{};
      ad.sin_family = AF_INET; ad.sin_addr.s_addr = htonl(INADDR_ANY); ad.sin_port = htons(PORT);
      int un = 1;
      ecoute = ::socket(AF_INET, SOCK_STREAM, 0);
      if (ecoute >= 0) setsockopt(ecoute, SOL_SOCKET, SO_REUSEADDR, &un, sizeof un);
      if (ecoute < 0 || bind(ecoute, (sockaddr *) &ad, sizeof ad) || listen(ecoute, 2)) {
        if (ecoute >= 0) close(ecoute);
        ecoute = -1;
        usleep(5000000);
        continue;
      }
    }
    // Safari ouvre des connexions d'avance, sans rien demander : on ne lit que celles qui parlent
    fd_set f; FD_ZERO(&f); FD_SET(ecoute, &f);
    int haut = ecoute;
    for (int s : cl) if (s >= 0) { FD_SET(s, &f); haut = std::max(haut, s); }
    int r = select(haut + 1, &f, nullptr, nullptr, nullptr);
    if (r < 0) {
      for (int &s : cl) if (s >= 0) { close(s); s = -1; }
      close(ecoute); ecoute = -1;
      usleep(1000000);
      continue;
    }
    for (int &s : cl) if (s >= 0 && FD_ISSET(s, &f)) { servir(s); shutdown(s, SHUT_RDWR); close(s); s = -1; }
    if (FD_ISSET(ecoute, &f)) {
      int s = accept(ecoute, nullptr, nullptr);
      if (s < 0) { usleep(200000); continue; }
      regler(s);
      int p = 0;
      while (p < CLIENTS && cl[p] >= 0) p++;
      if (p == CLIENTS) { close(cl[0]); std::copy(cl + 1, cl + CLIENTS, cl); p = CLIENTS - 1; }   // la plus ancienne laisse sa place
      cl[p] = s;
    }
  }
}

// rejoue le geste reçu, comme un doigt : posé, glissé jusqu'à l'arrivée, levé
static void lire(lv_indev_t *, lv_indev_data_t *d) {
  static uint32_t t0 = 0;
  static int pas = 0;
  static bool pose = false;
  if (!geste) { d->state = LV_INDEV_STATE_RELEASED; d->point.x = g_x1; d->point.y = g_y1; return; }
  if (!pose) { pose = true; pas = 0; t0 = lv_tick_get(); }
  int de = lv_tick_elaps(t0);
  // au moins 6 lectures, même si l'écran est lent : sinon un glissement passerait pour un saut
  int k = std::min(1000 * de / g_ms, 200 * pas);
  pas++;
  k = std::min(k, 1000);
  d->point.x = g_x0 + (g_x1 - g_x0) * k / 1000;
  d->point.y = g_y0 + (g_y1 - g_y0) * k / 1000;
  d->state = LV_INDEV_STATE_PRESSED;
  if (k >= 1000) { pose = false; geste = false; }   // levé à la lecture suivante
}

#ifdef USE_ESP32
struct Acces : esphome::mipi_rgb::MipiRgb {
  static esp_lcd_panel_handle_t panneau(MipiRgb *e) { return e->*(&Acces::handle_); }
  static bool gros(MipiRgb *e) { return e->*(&Acces::big_endian_); }
};
static void demarrer(esphome::mipi_rgb::MipiRgb *e) {
  void *fb = nullptr;
  if (Acces::panneau(e) && esp_lcd_rgb_panel_get_frame_buffer(Acces::panneau(e), 1, &fb) == ESP_OK) image = (const uint8_t *) fb;
  inverse = Acces::gros(e);
#else
template<class T> static void demarrer(T *) {   // essai sur ordinateur : l'image vient d'un fichier
  int f = open("/tmp/fb.raw", O_RDONLY);
  void *m = f < 0 ? MAP_FAILED : mmap(nullptr, L * H * 2, PROT_READ, MAP_SHARED, f, 0);
  if (m != MAP_FAILED) image = (const uint8_t *) m;
#endif
  auto *i = lv_indev_create();
  lv_indev_set_type(i, LV_INDEV_TYPE_POINTER);
  lv_indev_set_read_cb(i, lire);
#ifdef USE_ESP32
  xTaskCreatePinnedToCore(tache, "miroir", 5120, nullptr, 1, nullptr, 0);
#else
  std::thread(tache, nullptr).detach();
#endif
}

}  // namespace miroir
