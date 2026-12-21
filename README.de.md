<p align="center">
  <img src="assets/icon.png" width="112" alt="Insel im Sonnenuntergang">
</p>

<h1 align="center">Zakuro Alola</h1>
<p align="center">
  PS5-Homebrew für deine eigene Kopie von <em>Pokémon Ultrasonne</em><br>
  <a href="README.md">English</a> · <a href="#schnellstart">Schnellstart</a> · <a href="#dualsense">DualSense</a> · <a href="#spielstand-mitnehmen">Spielstand</a> · <a href="NOTICE.md">Mitwirkende</a>
</p>

## Warum ich Zakuro Alola gebaut habe

Ich wollte **Pokémon Ultrasonne** auf dem Fernseher spielen, den unteren Bildschirm mit dem DualSense-Touchpad bedienen und bekannte Strecken mit R1 vorspulen. Bei meinem bisherigen Setup hat der Ton beim Vorspulen immer wieder gestottert.

Schon mit Version 0.4 spielt sich Ultrasonne auf meiner **ganz normalen PS5** deutlich flüssiger. Selbst in großen Städten läuft das Spiel rund. Beim Vorspulen mit R1 höre ich keine Tonaussetzer mehr. Das Spielgefühl ist inzwischen so gut, dass ich das Projekt teilen wollte.

*Diese Erfahrung bezieht sich auf meine private 0.4-Fassung. Die eingebaute Vorspulfunktion der öffentlichen Version blendet den Ton beim Halten von R1 aus und beim Loslassen wieder ein.*

<p align="center">
  <img src="assets/start.png" width="60%" alt="Startbildschirm mit Inselmotiv und Bestätigungstasten">
  <img src="docs/pause.png" width="35%" alt="Pausenmenü mit Bildschirmaufteilung und Grafikoptionen">
</p>

**0.4.0 · Quellcode · Experimentell.** Das Hauptbild füllt den größten Teil des Fernsehers. Den unteren Bildschirm bedienst du über das Touchpad. Das deutsche Pausenmenü, dreifache interne Auflösung und die Berechnung der Vertex-Shader auf der CPU sind voreingestellt.

Die App läuft als x86-64-Programm auf der PS5. [3dsrecomp](https://github.com/fearkov/3dsrecomp) übersetzt auf deinem Computer die unterstützten ARM-Befehle. [Zakuro](https://github.com/fearkov/zakuro) übernimmt die übrigen Befehle, die 3DS-Hardware und die Systemdienste. Für die Grafik kommt [PS5_Vulkan](https://github.com/mihawk-99/PS5_Vulkan) zum Einsatz. Bei normalem Tempo bleibt das ursprüngliche Spieltiming erhalten. Ein 60-FPS-Patch ist nicht aktiv.

> [!IMPORTANT]
> Das Repository enthält Quellcode und eigene Menübilder. Du brauchst eine eigene, bereits entschlüsselte Kopie des Basisspiels mit der Kennung `00040000001B5000`. Behalte Spielkopie, übersetzten Code, fertige App, Spielstände, Schlüssel, Cheats und Protokolle für dich. Das Projekt lädt kein Spiel herunter und enthält keine Werkzeuge zum Entschlüsseln oder Verändern der Konsole.

## Schnellstart

Du brauchst Python ab 3.10, eine **lokale Docker-Engine für Linux-Container** mit Unix-Socket und eine PS5, die bereits kompatible native Homebrew-Ordner starten kann. Eine unveränderte PS5 mit der üblichen Systemsoftware kann die App nicht direkt starten.

1. Entpacke das Quellarchiv oder klone das Repository. Öffne ein Terminal im Projektordner. Bewahre persönliche Dateien außerhalb dieses Ordners auf.
2. Ersetze den Beispielpfad durch den Pfad zu deiner Spielkopie. Der erste Befehl prüft die Dateistruktur ohne Docker.

```sh
./alola check "/Pfad/zu/deinem/Spiel.3ds"
```

3. Bereite die Werkzeuge einmalig vor. Dafür werden öffentliche Abhängigkeiten heruntergeladen und kompiliert. Das kann einige Minuten dauern. Der zweite Befehl prüft die Werkzeuge offline mit einem kleinen Rechenprogramm. Beide Befehle funktionieren ohne Spielkopie.

```sh
./alola prepare
./alola test
```

4. Erstelle deine eigene App. Erst hier bekommt ein lokaler Container ohne Netzwerkzugriff die Spielkopie.

```sh
./alola build "/Pfad/zu/deinem/Spiel.3ds"
```

Der Befehl zeigt einen neuen privaten Ordner unter `~/Zakuro-Alola-builds/` an. Falls dein ZIP-Programm das Ausführungsrecht entfernt hat, nutze `python3 alola` anstelle von `./alola`. Für die erste Einrichtung sind 12 GB Arbeitsspeicher für Docker und etwa 30 GB freier Speicher ein sinnvoller Ausgangspunkt. Die Anforderungen hängen von der Spielkopie und dem Docker-Cache ab. [Weitere technische Hinweise auf Englisch](docs/BUILD.md).

### Erster Start auf der PS5

- **Optionaler Funktionstest** — `./alola demo` baut eine Diagnose-App. R1, L2 und R3 aktivieren die Anzeigen. Kreuz spielt einen Testton. Touchpad gedrückt halten und Options drücken beendet den Test.
- **Vorhandene App sichern.** Beide Varianten verwenden `PPSA97861`. Schließe die App und sichere bei einem Wechsel den ganzen bisherigen Ordner samt `zakuro-data`. Vermische keine Dateien verschiedener Versionen.
- Übertrage nur den vollständigen neuen Ordner `PPSA97861` mit deiner gewohnten Homebrew-Methode. Bei einer Einrichtung unter `/data/homebrew` muss die Startdatei anschließend unter `/data/homebrew/PPSA97861/eboot.bin` liegen. Fehlt die Kachel, lies die Bibliothek neu ein. Das Bauprogramm greift nicht auf deine Konsole zu.
- Lass Kreuz nach dem Öffnen der Kachel los. Drücke es im ersten Startbild erneut. Kreis bricht ab. Nach einer Minute ohne Eingabe kehrt die App zurück. Bei weiteren Starts entfällt die Abfrage normalerweise.

## DualSense

| Eingabe | Funktion |
| --- | --- |
| Kreuz / Kreis | A / B · bestätigen / zurück |
| Quadrat / Dreieck | X / Y |
| Linker / rechter Stick | Schiebepad / C-Stick |
| Options / Create | Start / Select |
| Touchpad berühren / klicken | Zeiger auf dem unteren Bildschirm bewegen / antippen oder gedrückt halten |
| Touchpad-Klick halten + Options | Pausenmenü öffnen oder schließen |
| Touchpad-Klick halten + R1 / L1 | Bildschirmaufteilung wechseln / Bildschirme tauschen |
| R1 halten | Bis zu doppeltes Tempo, die 3DS-Taste R bleibt aktiv |
| L1 / L2 / R2 | 3DS-Tasten L / ZL / ZR |

Im Pausenmenü steuerst du mit dem Steuerkreuz und bestätigst mit Kreuz. Kreis setzt das Spiel fort. **Zur PS5 zurück** musst du zweimal bestätigen. Bildschirmaufteilung und Vertex-Einstellung werden gespeichert. Die Vertex-Änderung greift beim nächsten Start. Zwischenbilder und Leistungsanzeige kannst du für die laufende Sitzung ausprobieren.

Das erreichbare Tempo beim Vorspulen hängt von der Szene ab. Sobald ein eigener Cheat aktiviert ist, deaktiviert die App den zusätzlichen Geschwindigkeitsfaktor. So verdoppelt sie das Tempo eines eigenen Codes nicht noch einmal. R1 und L1 erreichen weiterhin das Spiel und eigene Codes. Ein Cheat gegen wilde Begegnungen ist nicht enthalten.

## Spielstand mitnehmen

Mit den optionalen Schaltern kannst du den normalen Spielstand `main` und eine eigene Cheat-Datei in die neue Ausgabe kopieren. Du kannst jeden Schalter einzeln weglassen.

```sh
./alola build "/Pfad/zu/deinem/Spiel.3ds" \
  --save "/Pfad/zu/deinem/main" \
  --cheats "/Pfad/zu/deinen/Codes.txt"
```

Die Prüfung erkennt Dateigröße und Textformat. Sie erkennt weder deinen Spielfortschritt noch die Wirkung eines Codes. Bewahre die Originale auf und kontrolliere zuerst **Fortsetzen**. Wenn unerwartet **Neues Spiel** oder **Spielstand löschen** erscheint, beende die App ohne zu speichern.

| Datei im App-Ordner | Inhalt |
| --- | --- |
| `zakuro-data/user/savedata/00040000001B5000/main` | Normaler Spielstand mit 445.440 Bytes |
| `zakuro-data/cheats/00040000001B5000.txt` | Eigene Citra-Codes als UTF-8-Text |
| `zakuro-data/ps5-settings.txt` | Gespeicherte Einstellungen |

Emulator-Schnellspeicherstände und Zusatzdaten anderer Installationen werden nicht importiert. Bei einer microSD-Warnung zuerst das komplette Profil sichern. Prüfe, ob es um Zusatzdaten oder den Spielstand geht. Lösche den Spielstand nicht. Bei Grafikfehlern an Figuren stelle **Vertex-Shader** auf **CPU** und starte die App neu.

## Teststand

Eine frühere private 0.4-Fassung lief auf einer normalen PS5 mit kompatibler Homebrew-Umgebung. Diese Quellfassung verwendet einen neuen Container-Bauprozess, eigene Menügrafiken und eine R1-Funktion ohne Cheat. Die automatisierten Prüfungen nutzen künstliche Daten. **Ein Spieltest genau dieser Fassung auf der PS5 steht noch aus.** Die Bilder oben zeigen Vorschauen der Oberfläche.

[Prüfungen](docs/BUILD.md#verification) · [Mitmachen](CONTRIBUTING.md) · [Sicherheit](SECURITY.md) · [Lizenz GPL-3.0-or-later](LICENSE) · [Lizenzen anderer Projekte](NOTICE.md)

Unabhängiges Fanprojekt ohne offizielle Verbindung zu Nintendo, Game Freak, The Pokémon Company oder Sony Interactive Entertainment.
