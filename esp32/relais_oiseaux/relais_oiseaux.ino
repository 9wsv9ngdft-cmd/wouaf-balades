// 📡 Relais Wi-Fi pour la caméra à oiseaux : ESP32 classique (WROOM)
//
//   box  <-- Wi-Fi de la maison -->  relais  <-- Wi-Fi « relais » -->  caméra
//
// À brancher sur un chargeur USB, à l'intérieur, entre la box et la caméra.
// Quand la caméra passe par lui, le relais prend le nom oiseaux.local et lui transmet l'image et le son :
// la page, BirdNET-Go et l'écran gardent les mêmes adresses.
// État du relais : http://relais-oiseaux.local:8090 sans caméra, http://oiseaux.local:8090 avec.
//
// Arduino IDE : carte « ESP32 Dev Module ». Ne sert qu'à la caméra, pas aux téléphones.

#include <WiFi.h>
#include <ESPmDNS.h>
#include <WebServer.h>
#include "esp_netif.h"
#include "esp_wifi.h"
#include "lwip/prot/ip.h"
#include "lwip/lwip_napt.h"

#include "wifi_secret.h"    // WIFI_NOM, WIFI_MOT_DE_PASSE : la box
#include "relais_secret.h"  // RELAIS_NOM, RELAIS_MOT_DE_PASSE : le réseau réservé à la caméra

const uint16_t PORTS[] = {80, 81, 82};           // page, image, son

WebServer etat(8090);
volatile uint32_t ipCamera = 0;                  // 0 = la caméra ne passe pas par le relais
volatile bool aRefaire = true;                   // box ou caméra : quelque chose a changé

void surEvenement(arduino_event_id_t e, arduino_event_info_t i) {
  if (e == ARDUINO_EVENT_WIFI_AP_STAIPASSIGNED) ipCamera = i.wifi_ap_staipassigned.ip.addr;
  else if (e == ARDUINO_EVENT_WIFI_AP_STADISCONNECTED) ipCamera = 0;
  else if (e != ARDUINO_EVENT_WIFI_STA_GOT_IP) return;
  aRefaire = true;
}

// À lancer dans la tâche réseau : lwIP n'aime pas être modifié d'ailleurs.
esp_err_t ouvrirPorts(void *) {
  static uint32_t ancienne = 0;
  uint32_t moi = WiFi.localIP(), cam = ipCamera;
  if (ancienne && (ancienne != moi || !cam)) {
    for (uint16_t p : PORTS) ip_portmap_remove(IP_PROTO_TCP, p);
    ancienne = 0;
  }
  if (moi && cam) {
    for (uint16_t p : PORTS) ip_portmap_add(IP_PROTO_TCP, moi, p, cam, p);
    ancienne = moi;
  }
  return ESP_OK;
}

void mettreAJour() {
  esp_netif_tcpip_exec(ouvrirPorts, nullptr);
  // Un seul appareil à la fois porte le nom oiseaux.local : le relais seulement s'il a la caméra.
  static String ancien;
  String nom = ipCamera ? "oiseaux" : "relais-oiseaux";
  if (nom != ancien) {
    MDNS.end();
    if (MDNS.begin(nom.c_str())) MDNS.addService("http", "tcp", ipCamera ? 80 : 8090);
    ancien = nom;
  }
  Serial.printf("Box : %s (%d dBm). Caméra : %s\n", WiFi.localIP().toString().c_str(), WiFi.RSSI(),
                ipCamera ? IPAddress(ipCamera).toString().c_str() : "absente");
}

void envoyerEtat() {
  wifi_sta_list_t l = {};
  esp_wifi_ap_get_sta_list(&l);
  char s[160];
  snprintf(s, sizeof s, "{\"box_dbm\":%d,\"camera\":%s,\"camera_dbm\":%d,\"depuis_s\":%u}", WiFi.RSSI(),
           ipCamera ? "true" : "false", l.num ? l.sta[0].rssi : 0, (unsigned)(millis() / 1000));
  etat.send(200, "application/json", s);
}

// Box absente ou refus : nouvel essai toutes les 30 s, redémarrage au bout de 10 min.
void garderBox() {
  static uint32_t vu = millis(), essai = millis();
  uint32_t t = millis();
  if (WiFi.status() == WL_CONNECTED) {
    vu = essai = t;
    return;
  }
  if (t - vu > 600000) ESP.restart();
  if (t - essai < 30000) return;
  essai = t;
  Serial.println("Box : nouvel essai");
  WiFi.disconnect();
  delay(200);
  WiFi.begin(WIFI_NOM, WIFI_MOT_DE_PASSE);
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\nRelais de la caméra à oiseaux");
  WiFi.onEvent(surEvenement);
  WiFi.setHostname("relais-oiseaux");
  WiFi.mode(WIFI_AP_STA);
  WiFi.setSleep(false);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_NOM, WIFI_MOT_DE_PASSE);
  // Le relais suit ensuite tout seul le canal de la box. Deux appareils au plus.
  bool ok = WiFi.softAP(RELAIS_NOM, RELAIS_MOT_DE_PASSE, 1, 0, 2) && WiFi.AP.enableNAPT(true);
  esp_wifi_set_inactive_time(WIFI_IF_AP, 30);    // caméra débranchée : oubliée en 30 s
  Serial.println(ok ? "Relais ouvert" : "Relais : erreur au démarrage");
  etat.on("/", envoyerEtat);
  etat.on("/etat", envoyerEtat);
  etat.begin();
}

void loop() {
  garderBox();
  if (aRefaire && WiFi.status() == WL_CONNECTED) {
    aRefaire = false;
    mettreAJour();
  }
  etat.handleClient();
  delay(5);
}
