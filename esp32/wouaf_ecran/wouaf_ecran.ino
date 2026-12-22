// 📟 Wouaf Balades sur un écran OLED 128x64 (SSD1306, I2C : SDA = 21, SCL = 22)
// L'ESP32 demande au serveur de l'app l'adresse /ecran toutes les 5 minutes,
// puis fait défiler 3 écrans : Roxy (dernière sortie), Podium (semaine), Famille.
// Bibliothèques : Adafruit SSD1306 + Adafruit GFX (installées avec SSD1306).

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

// ======= À REMPLIR =======
const char* WIFI_NOM  = "NomDeTaBox";
const char* WIFI_CODE = "MotDePasseWiFi";
const char* CLE       = "CleDeLaMaison";   // 🔑 la clé de la maison (la même que HOUSE_KEY dans Cloudflare)
// Ces 3 valeurs restent sur ton ordinateur : ne jamais les renvoyer sur GitHub (le dépôt est public).
// =========================

const char* ADRESSE = "https://wouaf-notifs.6fgbcr2vtp.workers.dev/ecran";
const unsigned long RAFRAICHIR = 5UL * 60UL * 1000UL;  // 5 minutes
const unsigned long PAR_ECRAN  = 5000;                 // 5 secondes par écran

Adafruit_SSD1306 ecran(128, 64, &Wire, -1);

const int MAX_ECRANS = 6, MAX_LIGNES = 4;
String titres[MAX_ECRANS];
String lignes[MAX_ECRANS][MAX_LIGNES];
int nbEcrans = 0;
int actuel = 0;
unsigned long dernierAppel = 0, dernierDefilement = 0;

void message(const String& a, const String& b = "") {
  ecran.clearDisplay();
  ecran.setTextSize(1);
  ecran.setCursor(0, 20); ecran.println(a);
  ecran.setCursor(0, 34); ecran.println(b);
  ecran.display();
}

// Le serveur envoie des lignes ; une ligne qui commence par « # » = nouvel écran.
void decouper(const String& texte) {
  nbEcrans = 0;
  int ligne = 0, debut = 0;
  while (debut < (int)texte.length()) {
    int fin = texte.indexOf('\n', debut);
    if (fin < 0) fin = texte.length();
    String l = texte.substring(debut, fin);
    debut = fin + 1;
    if (l.startsWith("#")) {
      if (nbEcrans >= MAX_ECRANS) break;
      titres[nbEcrans] = l.substring(1);
      for (int i = 0; i < MAX_LIGNES; i++) lignes[nbEcrans][i] = "";
      nbEcrans++;
      ligne = 0;
    } else if (nbEcrans > 0 && ligne < MAX_LIGNES) {
      lignes[nbEcrans - 1][ligne++] = l;
    }
  }
}

void telecharger() {
  if (WiFi.status() != WL_CONNECTED) { WiFi.reconnect(); return; }
  WiFiClientSecure client;
  client.setInsecure();  // simple : on ne vérifie pas le certificat
  HTTPClient http;
  if (http.begin(client, ADRESSE)) {
    http.addHeader("X-Cle", CLE);
    int code = http.GET();
    if (code == 200) { decouper(http.getString()); actuel = 0; }
    else if (code == 401) message("Cle refusee", "voir CLE en haut");
    else if (nbEcrans == 0) message("Serveur injoignable", "code " + String(code));
    http.end();
  }
}

void afficher(int n) {
  ecran.clearDisplay();
  ecran.setTextSize(2);
  ecran.setCursor(0, 0);
  ecran.println(titres[n]);
  ecran.setTextSize(1);
  for (int i = 0; i < MAX_LIGNES; i++) {
    ecran.setCursor(0, 20 + i * 11);
    ecran.println(lignes[n][i]);
  }
  // petits points en bas à droite : quel écran on regarde
  for (int i = 0; i < nbEcrans; i++) {
    int x = 128 - (nbEcrans - i) * 6;
    if (i == n) ecran.fillCircle(x, 2, 2, SSD1306_WHITE);
    else ecran.drawCircle(x, 2, 2, SSD1306_WHITE);
  }
  ecran.display();
}

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);
  if (!ecran.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println("Ecran introuvable (adresse 0x3C ?)");
    while (true) delay(1000);
  }
  ecran.setTextColor(SSD1306_WHITE);
  message("Connexion au WiFi...", WIFI_NOM);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_NOM, WIFI_CODE);
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) delay(500);
  if (WiFi.status() != WL_CONNECTED) message("WiFi rate :(", "verifie nom et code");
  else { message("WiFi OK !", "Je demande a Roxy..."); telecharger(); }
  dernierAppel = millis();
}

void loop() {
  if (millis() - dernierAppel > RAFRAICHIR) { telecharger(); dernierAppel = millis(); }
  if (nbEcrans > 0 && millis() - dernierDefilement > PAR_ECRAN) {
    afficher(actuel);
    actuel = (actuel + 1) % nbEcrans;
    dernierDefilement = millis();
  }
  delay(50);
}
