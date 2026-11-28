# Bosch Universalschalter II – ZHA

Version 1.0.0 – manueller ZHA-Quirk für Home Assistant, ohne Bosch Smart Home Controller.

[English documentation](README.md)

## Getestete Umgebung und Funktionen

Bosch `RBSH-US4BTN-ZB-EU` (BHI-US), HA Core 2026.10.4, ZHA und Home Assistant Connect ZBT-1. Vier Tasten mit je vier Ereignissen (kurz, lang, Wiederholung, Loslassen). Klassische Geräteauslöser und `zha_event` funktionieren. Neustart und Ruhephase von über 30 Minuten erfolgreich getestet. Der Standard-Batteriecluster bleibt erhalten; Batteriewerte hängen von den Gerätemeldungen ab. Andere Umgebungen sind noch nicht verifiziert. Keine eigenen `event.*`-Entitäten, keine HACS-Integration.

## Installation

1. HA-Konfiguration sichern; Ordner `/config/custom_zha_quirks/` erstellen, falls noch nicht vorhanden.
2. `bosch_universalschalter_ii.py` hineinkopieren. Frühere passende Quirks außerhalb dieses Ordners sichern.
3. Folgende Einstellungen in `configuration.yaml` ergänzen; vorhandene Abschnitte `zha:` und `logger:` zusammenführen, nicht doppelt anlegen:

```yaml
zha:
  custom_quirks_path: /config/custom_zha_quirks
logger:
  logs:
    bosch_switch_ii: info
```

4. HA neu starten. Bei angewendetem Quirk im Protokoll nach `BOSCH v1.0.0 ACTIVE` suchen.
5. Bereits funktionierende Schalter nicht löschen, zurücksetzen oder neu konfigurieren. Bestehende Automationen testen.

## Neuen Schalter anlernen

Quirk zuerst installieren. Den eigenen Installations-QR-Code des Schalters lokal auslesen und dessen Text in Entwicklerwerkzeuge → Aktionen einsetzen:

```yaml
action: zha.permit
data:
  duration: 254
  qr_code: "HIER_EIGENEN_QR_CODE_TEXT_EINSETZEN"
```

Während des offenen Anmeldefensters den Schalter gemäß Herstelleranleitung in den Anlernmodus bringen (Werksreset nur falls notwendig). In der Nähe des Coordinators halten und während der Konfiguration wach halten. Der Quirk liest Bosch-spezifische Attribute und sendet `pairingCompleted` (Befehl `0x12`), danach versucht er Bindings und Batteriereporting zu konfigurieren. Abschluss abwarten; bei Problemen zunächst das Protokoll prüfen. QR-Code und Installationscode niemals veröffentlichen. Die QR-Anmeldung hängt von der Unterstützung des Coordinators ab.

## Automationen

Im Editor den klassischen Auslöser **Gerät** wählen und den Bosch-Schalter auswählen. Die neuere entitätsbasierte Auswahl „Taste gedrückt“ kann 0 Entitäten anzeigen.

| Aktion | Typ des Geräteauslösers | Ereignis für Taste 1 |
|---|---|---|
| Kurz | `remote_button_short_press` | `button_1_short` |
| Lang | `remote_button_long_press` | `button_1_long` |
| Wiederholung | `remote_button_long_repeat` | `button_1_repeat` |
| Loslassen | `remote_button_long_release` | `button_1_release` |

Subtypen: `button_1` bis `button_4`. Wiederholungen kamen im Test etwa alle 0,8 Sekunden. Alternativ unter Entwicklerwerkzeuge → Ereignisse `zha_event` beobachten. Ein YAML-Beispiel steht in der [englischen Anleitung](README.md#automations). Geräte-ID durch die eigene HA-Geräte-ID ersetzen.

## Fehlerdiagnose

Vorübergehend `bosch_switch_ii: debug` unter `logger.logs` einstellen. Danach wieder `info`. Bei fehlenden Ereignis-Entitäten klassische Geräteauslöser verwenden. Bei Upgrade-Problemen alte Python-Datei wiederherstellen und HA neu starten. Für Fehlermeldungen HA-Version, Coordinator, Gerätefirmware, bereinigte Signatur und kurze relevante Logs angeben. Keine QR-Codes, Netzwerkschlüssel oder privaten Gerätekennungen veröffentlichen.

Protokollreferenz: [zigbee-herdsman-converters / Bosch](https://github.com/Koenkk/zigbee-herdsman-converters/blob/master/src/devices/bosch.ts), MIT-Lizenz, siehe THIRD_PARTY_NOTICES.md. Community-Projekt von guwo65, mit Unterstützung von ChatGPT entwickelt. Keine offizielle Bosch- oder ZHA-Veröffentlichung. Vorgeschlagene MIT-Lizenz siehe LICENSE.
