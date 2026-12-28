// 🥕 L'Atelier Végétal sur le petit écran OLED 128x64 (ESP32 du kit Elegoo)
// L'écran montre la recette ouverte sur le téléphone : il la lit sur le Mac (mac/atelier/atelier.py), par le Wi-Fi de la maison.
// Rien à reprogrammer quand on ajoute une recette.
//
// Branchements : OLED SDA = D21, SCL = D22, VCC = 3V3, GND = GND
//   Bouton Précédent : D18 et GND.  Bouton Suivant : D19 et GND.  (facultatifs)
//   Petit buzzer actif : D23 et GND.  (facultatif, sonne quand un minuteur est fini)
// Bibliothèques : Adafruit SSD1306 et Adafruit GFX. Carte : ESP32 Dev Module.

#include <WiFi.h>
#include <ESPmDNS.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

// ======= À REMPLIR =======
const char* WIFI_NOM  = "NomDeTaBox";
const char* WIFI_CODE = "MotDePasseWiFi";
// =========================

const char* MAC_NOM = "Mac-mini-de-Emmanuelle";  // son nom en .local, sans « .local »
IPAddress mac(192, 168, 1, 101);                 // sa dernière adresse connue, corrigée toute seule
const int PORT = 8104;

const int PRECEDENT = 18, SUIVANT = 19, BUZZER = 23;
const unsigned long LIRE = 1500, PAR_PAGE = 5000;

Adafruit_SSD1306 ecran(128, 64, &Wire, -1);

const int MAX_PAGES = 32, MAX_LIGNES = 4;
String titres[MAX_PAGES], lignes[MAX_PAGES][MAX_LIGNES];
int nbPages = 0, page = 0, rates = 0;
bool sonne = false;
String recette;  // ce qui est affiché, sans le minuteur : s'il change, on revient au début
unsigned long lu = 0, tourne = 0;

struct Bouton { int broche; bool bas; unsigned long quand; };
Bouton precedent = {PRECEDENT, false, 0}, suivant = {SUIVANT, false, 0};

void message(const String& a, const String& b = "") {
  ecran.clearDisplay();
  ecran.setTextSize(1);
  ecran.setCursor(0, 20); ecran.println(a);
  ecran.setCursor(0, 34); ecran.println(b);
  ecran.display();
}

void afficher() {
  if (!nbPages) return;
  ecran.clearDisplay();
  ecran.setTextSize(titres[page].length() > 10 ? 1 : 2);  // la bande jaune fait 16 points de haut
  ecran.setCursor(0, 0);
  ecran.print(titres[page]);
  ecran.setTextSize(1);
  for (int i = 0; i < MAX_LIGNES; i++) {
    ecran.setCursor(0, 18 + i * 12);
    ecran.print(lignes[page][i]);
  }
  ecran.display();
}

// « @1 » = un minuteur sonne ; « #Titre » = nouvelle page ; le reste = les lignes de la page
void decouper(const String& texte) {
  String nouvelle;
  bool minuteur = false;
  int ligne = 0;
  nbPages = 0;
  sonne = false;
  for (int debut = 0; debut < (int)texte.length();) {
    int fin = texte.indexOf('\n', debut);
    if (fin < 0) fin = texte.length();
    String l = texte.substring(debut, fin);
    debut = fin + 1;
    if (l.startsWith("@")) { sonne = l[1] == '1'; continue; }
    if (l.startsWith("#")) {
      if (nbPages >= MAX_PAGES) break;
      titres[nbPages] = l.substring(1);
      for (int i = 0; i < MAX_LIGNES; i++) lignes[nbPages][i] = "";
      minuteur = l.startsWith("#C'EST") || isDigit(l[1]);
      nbPages++;
      ligne = 0;
    } else if (nbPages && ligne < MAX_LIGNES) {
      lignes[nbPages - 1][ligne++] = l;
    }
    if (!minuteur) nouvelle += l;
  }
  if (nouvelle != recette) {
    recette = nouvelle;
    // une nouvelle étape passe avant le minuteur
    page = nbPages > 1 && isDigit(titres[0][0]) ? 1 : 0;
    tourne = millis();
  }
  if (sonne || page >= nbPages) page = 0;
}

String adresse(const char* chemin) {
  return "http://" + mac.toString() + ":" + PORT + "/atelier/" + chemin;
}

void lire() {
  lu = millis();
  if (WiFi.status() != WL_CONNECTED) {
    sonne = false;
    if (++rates % 10 == 0) { message("Wi-Fi perdu", "Je reessaie..."); recette = ""; WiFi.reconnect(); }
    return;
  }
  HTTPClient http;
  http.setConnectTimeout(1500);
  http.setTimeout(2000);
  int code = http.begin(adresse("ecran")) ? http.GET() : 0;
  if (code == 200) {
    rates = 0;
    decouper(http.getString());
    afficher();
  } else {
    sonne = false;
    if (++rates % 5 == 0) {
      message("Le Mac ne repond pas", mac.toString());
      recette = "";
      IPAddress trouve = MDNS.queryHost(MAC_NOM, 2000);
      if (trouve != IPAddress()) mac = trouve;
    }
  }
  http.end();
  lu = millis();
}

void avancer(int pas) {
  if (WiFi.status() != WL_CONNECTED) return;
  HTTPClient http;
  http.setConnectTimeout(1500);
  http.setTimeout(2000);
  if (http.begin(adresse("cours"))) {
    http.addHeader("Content-Type", "application/json");
    http.POST(pas > 0 ? "{\"pas\":1}" : "{\"pas\":-1}");
    http.end();
  }
  lire();
}

bool appuye(Bouton& b) {
  bool bas = digitalRead(b.broche) == LOW;
  if (bas == b.bas || millis() - b.quand < 40) return false;  // 40 ms : le bouton rebondit
  b.bas = bas;
  b.quand = millis();
  return bas;
}

void setup() {
  Serial.begin(115200);
  pinMode(PRECEDENT, INPUT_PULLUP);
  pinMode(SUIVANT, INPUT_PULLUP);
  pinMode(BUZZER, OUTPUT);
  digitalWrite(BUZZER, LOW);
  Wire.begin(21, 22);
  Wire.beginTransmission(0x3C);
  byte place = Wire.endTransmission() == 0 ? 0x3C : 0x3D;
  if (!ecran.begin(SSD1306_SWITCHCAPVCC, place)) {
    Serial.println("Ecran introuvable : verifie SDA (D21) et SCL (D22)");
    while (true) delay(1000);
  }
  ecran.setTextColor(SSD1306_WHITE);
  ecran.setTextWrap(false);
  message("Connexion au Wi-Fi...", WIFI_NOM);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_NOM, WIFI_CODE);
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) delay(500);
  if (WiFi.status() != WL_CONNECTED) message("Wi-Fi rate", "Verifie nom et code");
  MDNS.begin("atelier-ecran");
}

void loop() {
  if (appuye(suivant)) avancer(1);
  if (appuye(precedent)) avancer(-1);
  if (millis() - lu > LIRE) lire();
  if (nbPages > 1 && !sonne && millis() - tourne > PAR_PAGE) {
    page = (page + 1) % nbPages;
    tourne = millis();
    afficher();
  }
  digitalWrite(BUZZER, sonne && millis() % 1000 < 150 ? HIGH : LOW);
  delay(10);
}
