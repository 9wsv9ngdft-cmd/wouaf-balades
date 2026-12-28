// 🐦 Caméra à oiseaux : Seeed Studio XIAO ESP32S3 Sense (caméra + micro), sans Home Assistant
//
// Sur l'iPhone, même Wi-Fi que la carte :  http://oiseaux.local   (ou l'adresse IP du Moniteur série)
//   image en direct + bouton « Écouter » + bouton « Photo »
//   Pour en faire une appli : Safari > Partager > Sur l'écran d'accueil
// Pour BirdNET-Go sur le Mac (flux de type HTTP) :  http://oiseaux.local:82/son.wav
//
// Arduino IDE :
//   1. Gestionnaire de cartes : « esp32 » par Espressif, version 4.0 (compilé avec celle-ci ; 3.x devrait aller)
//   2. Type de carte : XIAO_ESP32S3
//   3. Outils > PSRAM : « OPI PSRAM »      (sinon la caméra ne démarre pas)
//   4. Clipser l'antenne, remplir le Wi-Fi ci-dessous, téléverser, ouvrir le Moniteur série à 115200
//
// Aucun mot de passe sur la page et le micro capte aussi les voix :
// rester sur le Wi-Fi de la maison, ne pas ouvrir de port sur la box.

#include <WiFi.h>
#include <ESPmDNS.h>
#include <WebServer.h>
#include <ESP_I2S.h>
#include <Preferences.h>
#include <atomic>
#include "esp_camera.h"
#include "lwip/sockets.h"

// ---------- À remplir ----------
// Si un fichier wifi_secret.h existe à côté, c'est lui qui donne WIFI_NOM et WIFI_MOT_DE_PASSE.
#if __has_include("wifi_secret.h")
#include "wifi_secret.h"
#else
const char *WIFI_NOM = "NOM_DU_WIFI";            // 2,4 GHz seulement
const char *WIFI_MOT_DE_PASSE = "MOT_DE_PASSE";
#endif
// Relais Wi-Fi facultatif (relais_oiseaux.ino) : si relais_secret.h existe, la caméra prend le plus fort des deux.
#if __has_include("relais_secret.h")
#include "relais_secret.h"
#else
const char *RELAIS_NOM = "", *RELAIS_MOT_DE_PASSE = "";
#endif

// ---------- Réglages ----------
const framesize_t TAILLE = FRAMESIZE_SVGA;       // 800x600 ; si ça saccade : FRAMESIZE_VGA
const int QUALITE = 12;                          // 10 = plus beau et plus lourd, 20 = plus léger
const int IMAGES_PAR_SECONDE = 5;                // 10 = plus fluide, mais la carte chauffe plus
const int VOLUME = 8;                            // son trop faible : 16 ; son qui sature : 4

// ---------- Broches de la XIAO ESP32S3 Sense ----------
const int MICRO_HORLOGE = 42, MICRO_DONNEES = 41;
const uint32_t FREQ = 32000;                     // garde les sons jusqu'à 16 kHz : les cris aigus passent

const int MAX_SPECTATEURS = 3;                   // images en même temps
const int MAX_AUDITEURS = 3;                     // son en même temps (BirdNET-Go compte pour un)
const size_t RESERVE = 128 * 1024;               // 2 s de son par auditeur, en PSRAM

WebServer page(80);
WiFiServer serveurImage(81);
WiFiServer serveurSon(82);
I2SClass micro;

struct Auditeur {
  WiFiClient c;
  uint8_t *reserve = nullptr;                    // réserve tournante : absorbe les coupures du Wi-Fi
  size_t debut = 0, plein = 0;
};
Auditeur aud[MAX_AUDITEURS];

bool cameraOk = false, microOk = false;
bool imageOk = false;                            // la dernière image demandée est arrivée
// Boutons de la page, gardés en mémoire :
bool retournee = false;                          // image tournée de 180°
bool miroir = false;                             // gauche et droite échangées

// ==================== Page web ====================
const char PAGE[] PROGMEM = R"HTML(<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Oiseaux">
<title>Oiseaux</title><style>
body{margin:0;background:#10160f;color:#f2f4ec;font:17px -apple-system,system-ui,sans-serif;text-align:center}
img{display:block;width:100%;max-width:900px;min-height:200px;margin:0 auto;background:#000}
main{padding:16px}button,a{display:inline-block;margin:6px;padding:14px 22px;border:0;border-radius:14px;
background:#3d7a3a;color:#fff;font:600 17px -apple-system,system-ui,sans-serif;text-decoration:none}
a,.o{background:#33402f}p{color:#c3ccba;min-height:1.4em}</style></head><body>
<img id="i" alt="Image de la caméra en direct"><main>
<button id="b">🔊 Écouter</button><a href="/photo.jpg" target="_blank">📷 Photo</a>
<button id="r" class="o">🔄 Retourner</button><button id="m" class="o">🪞 Miroir</button>
<p id="t" role="status"></p></main><script>
const h=location.hostname,i=document.getElementById('i'),b=document.getElementById('b'),t=document.getElementById('t');
const voir=()=>{i.src='http://'+h+':81/?'+Date.now()};
i.onerror=()=>{t.textContent='Image coupée, nouvel essai…';setTimeout(voir,3000)};
i.onload=()=>{if(t.textContent.startsWith('Image'))t.textContent=''};
document.addEventListener('visibilitychange',()=>{if(document.hidden)i.removeAttribute('src');else voir()});voir();
const regler=async(u,m)=>{
  try{const r=await fetch(u,{method:'POST'});if(!r.ok)throw 0;t.textContent=m+' La caméra s\'en souviendra.'}
  catch(e){t.textContent='La caméra ne répond pas. Réessaie.'}
};
document.getElementById('r').onclick=()=>regler('/retourner','Image tournée d\'un demi-tour.');
document.getElementById('m').onclick=()=>regler('/miroir','Gauche et droite échangées.');
let c=null,stop=null;
function fin(m){if(stop)stop.abort();stop=null;if(c)c.close();c=null;b.textContent='🔊 Écouter';t.textContent=m||''}
b.onclick=async()=>{
  if(c){fin();return}
  c=new (window.AudioContext||window.webkitAudioContext)();c.resume();const moi=c;
  stop=new AbortController();b.textContent='⏹ Couper le son';t.textContent='Connexion au micro…';
  try{
    const r=await fetch('http://'+h+':82/son.wav',{signal:stop.signal});
    if(!r.ok)throw new Error(r.status);
    const l=r.body.getReader();let reste=new Uint8Array(0),saut=44,quand=0;
    for(;;){
      const {done,value}=await l.read();if(done)throw new Error('fin');if(c!==moi)return;
      let d=new Uint8Array(reste.length+value.length);d.set(reste);d.set(value,reste.length);
      if(saut){const n=Math.min(saut,d.length);d=d.slice(n);saut-=n}
      const n=d.length>>1;if(n<1600){reste=d;continue}
      reste=d.slice(n*2);const v=new DataView(d.buffer,d.byteOffset,n*2),a=moi.createBuffer(1,n,FREQ_SON),x=a.getChannelData(0);
      for(let k=0;k<n;k++)x[k]=v.getInt16(k*2,true)/32768;
      const m=moi.currentTime;
      if(quand>m+1.5)continue;            // trop de retard : on saute un morceau
      if(quand<m+.05)quand=m+.35;         // petite avance contre les coupures
      const s=moi.createBufferSource();s.buffer=a;s.connect(moi.destination);s.start(quand);quand+=a.duration;
      t.textContent='En direct. Rien ? Enlève le mode silencieux et monte le volume.';
    }
  }catch(e){if(c===moi)fin('Son coupé. Touche « Écouter » pour réessayer.')}
};
</script></body></html>)HTML";

void envoyerPage() {
  String p = FPSTR(PAGE);
  p.replace("FREQ_SON", String(FREQ));
  page.send(200, "text/html; charset=utf-8", p);
}

// Toutes les images passent par ici. Après 3 échecs de suite, le capteur est relancé (une fois par minute
// au plus, le son continue), mais jamais pendant qu'une image est en cours d'envoi.
bool demarrerCamera();
SemaphoreHandle_t verrouImage = xSemaphoreCreateMutex();
std::atomic<int> imagesSorties{0};

camera_fb_t *prendreImage() {
  static int echecs = 0;
  static uint32_t relance = 0;
  xSemaphoreTake(verrouImage, portMAX_DELAY);
  camera_fb_t *f = cameraOk ? esp_camera_fb_get() : nullptr;
  imageOk = f;
  if (f) {
    echecs = 0;
    imagesSorties++;
  } else if (++echecs >= 3 && !imagesSorties && (!relance || millis() - relance > 60000)) {
    Serial.println("Plus d'image : capteur relancé");
    if (cameraOk) esp_camera_deinit();
    cameraOk = imageOk = demarrerCamera();
    relance = millis();
    echecs = 0;
  }
  xSemaphoreGive(verrouImage);
  return f;
}

void rendreImage(camera_fb_t *f) {
  esp_camera_fb_return(f);
  imagesSorties--;
}

void envoyerPhoto() {
  camera_fb_t *f = prendreImage();
  if (!f) {
    page.send(503, "text/plain; charset=utf-8", "Caméra indisponible");
    return;
  }
  page.sendHeader("Cache-Control", "no-store");
  page.send_P(200, "image/jpeg", (const char *)f->buf, f->len);
  rendreImage(f);
}

bool surRelais = false;                          // la caméra passe par le relais

void envoyerEtat() {
  char s[200];
  snprintf(s, sizeof s, "{\"camera\":%s,\"image_ok\":%s,\"micro\":%s,\"puce_c\":%.0f,\"wifi_dbm\":%d,\"relais\":%s,\"psram_libre\":%u}",
           cameraOk ? "true" : "false", imageOk ? "true" : "false", microOk ? "true" : "false", temperatureRead(), WiFi.RSSI(),
           surRelais ? "true" : "false", (unsigned)ESP.getFreePsram());
  page.send(200, "application/json", s);
}

// ==================== Réseau ====================
// Lit et oublie la demande du navigateur (on répond toujours la même chose), 1 s au plus.
void lireDemande(WiFiClient &c) {
  uint32_t t0 = millis();
  int suite = 0;                                 // fin de demande = \r\n\r\n
  while (c.connected() && millis() - t0 < 1000 && suite < 4) {
    int o = c.read();
    if (o < 0) {
      delay(2);
      continue;
    }
    if (o == '\r' || o == '\n') suite++;
    else suite = 0;
  }
}

bool envoyerTout(WiFiClient &c, const uint8_t *d, size_t n) {
  uint32_t t0 = millis();
  while (n) {
    int e = send(c.fd(), d, n, MSG_DONTWAIT);
    if (e > 0) {
      d += e;
      n -= e;
    } else if (e < 0 && errno != EAGAIN && errno != EWOULDBLOCK) {
      return false;
    } else {
      if (millis() - t0 > 2000) return false;    // téléphone parti ou trop loin
      delay(2);
    }
  }
  return true;
}

// ==================== Image ====================
void tacheImage(void *) {
  static WiFiClient vus[MAX_SPECTATEURS];
  uint32_t derniere = 0;
  for (;;) {
    WiFiClient n = serveurImage.accept();
    if (n) {
      int place = -1;
      for (int k = 0; k < MAX_SPECTATEURS; k++)
        if (!vus[k].connected()) place = k;
      lireDemande(n);
      if (place < 0) {
        n.print("HTTP/1.1 503 Occupe\r\nConnection: close\r\n\r\n");
        n.stop();
      } else {
        n.setNoDelay(true);
        n.print("HTTP/1.1 200 OK\r\nContent-Type: multipart/x-mixed-replace; boundary=img\r\n"
                "Cache-Control: no-store\r\nConnection: close\r\n\r\n");
        vus[place].stop();
        vus[place] = n;
      }
    }
    bool quelquun = false;
    for (auto &v : vus) quelquun |= v.connected();
    if (!quelquun || millis() - derniere < 1000u / IMAGES_PAR_SECONDE) {
      delay(quelquun ? 3 : 50);
      continue;
    }
    derniere = millis();
    camera_fb_t *f = prendreImage();
    if (!f) {
      delay(100);
      continue;
    }
    char tete[96];
    int l = snprintf(tete, sizeof tete, "--img\r\nContent-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n", (unsigned)f->len);
    for (auto &v : vus) {
      if (!v.connected()) continue;
      if (!envoyerTout(v, (uint8_t *)tete, l) || !envoyerTout(v, f->buf, f->len) || !envoyerTout(v, (const uint8_t *)"\r\n", 2))
        v.stop();
    }
    rendreImage(f);
  }
}

// ==================== Son ====================
void ajouter(Auditeur &a, const uint8_t *d, size_t n) {
  if (a.plein + n > RESERVE) return;             // réserve pleine : ce morceau entier est perdu
  size_t fin = (a.debut + a.plein) % RESERVE, p = min(n, RESERVE - fin);
  memcpy(a.reserve + fin, d, p);
  memcpy(a.reserve, d + p, n - p);
  a.plein += n;
}

void vider(Auditeur &a) {
  while (a.plein) {
    int e = send(a.c.fd(), a.reserve + a.debut, min(a.plein, RESERVE - a.debut), MSG_DONTWAIT);
    if (e <= 0) {
      if (e < 0 && errno != EAGAIN && errno != EWOULDBLOCK) a.c.stop();
      return;
    }
    a.debut = (a.debut + e) % RESERVE;
    a.plein -= e;
  }
}

void nouvelAuditeur(WiFiClient n) {
  Auditeur *a = nullptr;
  for (auto &x : aud)
    if (!x.c.connected() && x.reserve) a = &x;
  lireDemande(n);
  if (!a || !microOk) {
    n.print("HTTP/1.1 503 Occupe\r\nAccess-Control-Allow-Origin: *\r\nConnection: close\r\n\r\n");
    n.stop();
    return;
  }
  n.setNoDelay(true);
  n.print("HTTP/1.1 200 OK\r\nContent-Type: audio/wav\r\nAccess-Control-Allow-Origin: *\r\n"
          "Cache-Control: no-store\r\nConnection: close\r\n\r\n");
  // en-tête WAV d'un son « sans fin » : mono, 16 bits
  uint8_t w[44];
  auto u32 = [&](int p, uint32_t v) { memcpy(w + p, &v, 4); };
  auto u16 = [&](int p, uint16_t v) { memcpy(w + p, &v, 2); };
  memcpy(w, "RIFF", 4);
  u32(4, 0xFFFFFFFF);
  memcpy(w + 8, "WAVEfmt ", 8);
  u32(16, 16);
  u16(20, 1);
  u16(22, 1);
  u32(24, FREQ);
  u32(28, FREQ * 2);
  u16(32, 2);
  u16(34, 16);
  memcpy(w + 36, "data", 4);
  u32(40, 0xFFFFFFFF);
  a->c.stop();
  a->c = n;
  a->debut = a->plein = 0;
  ajouter(*a, w, sizeof w);
}

void tacheSon(void *) {
  static int16_t s[FREQ / 50];                   // 20 ms
  float moyenne = 0;
  for (;;) {
    WiFiClient n = serveurSon.accept();
    if (n) nouvelAuditeur(n);
    size_t lus = microOk ? micro.readBytes((char *)s, sizeof s) : 0;
    if (!lus) {
      delay(20);
      continue;
    }
    for (size_t k = 0; k < lus / 2; k++) {       // enlève le décalage du micro, puis monte le volume
      moyenne += (s[k] - moyenne) * 0.005f;
      s[k] = constrain((s[k] - moyenne) * VOLUME, -32768.0f, 32767.0f);
    }
    for (auto &a : aud) {
      if (!a.c.connected()) continue;
      ajouter(a, (uint8_t *)s, lus);
      vider(a);
    }
  }
}

// ==================== Démarrage ====================
void orienterImage() {
  sensor_t *k = esp_camera_sensor_get();
  bool base = k->id.PID == OV3660_PID;           // ce modèle est monté tête en bas
  k->set_vflip(k, base != retournee);
  k->set_hmirror(k, retournee != miroir);
}

// Inverse un des deux réglages, l'applique et le garde en mémoire.
void changerOrientation(bool &reglage, const char *nom) {
  if (!cameraOk) return page.send(503, "text/plain; charset=utf-8", "Caméra indisponible");
  reglage = !reglage;
  xSemaphoreTake(verrouImage, portMAX_DELAY);
  if (cameraOk) orienterImage();
  xSemaphoreGive(verrouImage);
  Preferences m;
  m.begin("oiseaux", false);
  m.putBool(nom, reglage);
  m.end();
  page.send(200, "text/plain", reglage ? "1" : "0");
}

bool demarrerCamera() {
  camera_config_t c = {};
  c.ledc_channel = LEDC_CHANNEL_0;
  c.ledc_timer = LEDC_TIMER_0;
  c.pin_d0 = 15;
  c.pin_d1 = 17;
  c.pin_d2 = 18;
  c.pin_d3 = 16;
  c.pin_d4 = 14;
  c.pin_d5 = 12;
  c.pin_d6 = 11;
  c.pin_d7 = 48;
  c.pin_xclk = 10;
  c.pin_pclk = 13;
  c.pin_vsync = 38;
  c.pin_href = 47;
  c.pin_sccb_sda = 40;
  c.pin_sccb_scl = 39;
  c.pin_pwdn = -1;
  c.pin_reset = -1;
  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_JPEG;
  c.frame_size = TAILLE;
  c.jpeg_quality = QUALITE;
  c.fb_count = 2;
  c.fb_location = CAMERA_FB_IN_PSRAM;
  c.grab_mode = CAMERA_GRAB_LATEST;
  esp_err_t e = esp_camera_init(&c);
  if (e != ESP_OK) {
    Serial.printf("Caméra : erreur 0x%x. Nappe et module bien clipsés ?\n", e);
    return false;
  }
  orienterImage();
  Serial.printf("Caméra prête (modèle 0x%x)\n", esp_camera_sensor_get()->id.PID);
  return true;
}

// Wi-Fi le plus fort parmi la box et le relais. Le relais n'est repris que s'il existe.
int chercherWifi(bool relaisSeul) {
  int n = WiFi.scanNetworks(), meilleur = -1;
  for (int k = 0; k < n; k++) {
    bool relais = RELAIS_NOM[0] && WiFi.SSID(k) == RELAIS_NOM;
    if (!relais && (relaisSeul || WiFi.SSID(k) != WIFI_NOM)) continue;
    if (meilleur < 0 || WiFi.RSSI(k) > WiFi.RSSI(meilleur)) meilleur = k;
  }
  return meilleur;
}

void connecterWifi() {
  int k = chercherWifi(false);
  surRelais = k >= 0 && RELAIS_NOM[0] && WiFi.SSID(k) == RELAIS_NOM;
  const char *nom = surRelais ? RELAIS_NOM : WIFI_NOM, *passe = surRelais ? RELAIS_MOT_DE_PASSE : WIFI_MOT_DE_PASSE;
  if (k < 0) WiFi.begin(nom, passe);
  else {
    uint8_t borne[6];
    memcpy(borne, WiFi.BSSID(k), 6);
    Serial.printf("\nWi-Fi choisi : %s, %d dBm\n", surRelais ? "relais" : "box", (int)WiFi.RSSI(k));
    WiFi.begin(nom, passe, WiFi.channel(k), borne);
  }
  WiFi.scanDelete();
}

// Derrière le relais, c'est lui qui porte le nom oiseaux.local.
void annoncer() {
  MDNS.end();
  if (MDNS.begin(surRelais ? "oiseaux-camera" : "oiseaux")) MDNS.addService("http", "tcp", 80);
}

// Wi-Fi absent ou refusé par la box : nouvel essai complet toutes les 20 s, redémarrage au bout de 10 min.
// Box trop faible : toutes les 5 min, cherche si le relais est nettement meilleur.
void garderWifi() {
  static uint32_t vu = millis(), essai = millis(), recherche = millis();
  static bool connecte = false;
  uint32_t t = millis();
  if (WiFi.status() == WL_CONNECTED) {
    vu = essai = t;
    if (!connecte) annoncer();
    connecte = true;
    if (RELAIS_NOM[0] && !surRelais && t - recherche > 300000) {
      recherche = t;
      int force = WiFi.RSSI(), k = force < -75 ? chercherWifi(true) : -1;
      bool mieux = k >= 0 && WiFi.RSSI(k) > force + 10;
      WiFi.scanDelete();
      if (mieux) {
        WiFi.disconnect();
        delay(200);
        connecterWifi();
        connecte = false;
      }
    }
    return;
  }
  connecte = false;
  if (t - vu > 600000) ESP.restart();
  if (t - essai < 20000) return;
  Serial.println("\nWi-Fi : nouvel essai");
  WiFi.disconnect();
  delay(200);
  connecterWifi();
  essai = millis();
}

void setup() {
  setCpuFrequencyMhz(160);                       // au lieu de 240 : chauffe moins
  Serial.begin(115200);
  delay(1500);
  Serial.println("\nCaméra à oiseaux");
  if (!psramFound()) Serial.println("PSRAM absente : Outils > PSRAM > OPI PSRAM, puis téléverser à nouveau");
  else {
    Preferences m;
    m.begin("oiseaux", false);
    retournee = m.getBool("retournee", false);
    miroir = m.getBool("miroir", false);
    m.end();
    cameraOk = imageOk = demarrerCamera();
    for (auto &a : aud) a.reserve = (uint8_t *)ps_malloc(RESERVE);
  }
  micro.setPinsPdmRx(MICRO_HORLOGE, MICRO_DONNEES);
  microOk = micro.begin(I2S_MODE_PDM_RX, FREQ, I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO);
  Serial.println(microOk ? "Micro prêt" : "Micro : erreur au démarrage");

  WiFi.mode(WIFI_STA);
  WiFi.setHostname("oiseaux");
  WiFi.setSleep(false);                          // son et image sans coupures
  WiFi.setAutoReconnect(true);
  connecterWifi();
  Serial.print("Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    garderWifi();
    delay(500);
    Serial.print(".");
  }
  garderWifi();                                  // annonce le nom oiseaux.local
  Serial.printf("\nOuvre sur l'iPhone : http://oiseaux.local  ou  http://%s\n", WiFi.localIP().toString().c_str());

  page.on("/", envoyerPage);
  page.on("/photo.jpg", envoyerPhoto);
  page.on("/etat", envoyerEtat);
  page.on("/retourner", HTTP_POST, [] { changerOrientation(retournee, "retournee"); });
  page.on("/miroir", HTTP_POST, [] { changerOrientation(miroir, "miroir"); });
  page.begin();
  serveurImage.begin();
  serveurSon.begin();
  xTaskCreatePinnedToCore(tacheImage, "image", 8192, nullptr, 2, nullptr, 1);
  xTaskCreatePinnedToCore(tacheSon, "son", 8192, nullptr, 4, nullptr, 1);
}

void loop() {
  garderWifi();
  page.handleClient();
  delay(5);
}
