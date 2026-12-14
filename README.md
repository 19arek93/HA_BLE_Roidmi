# Roidmi X20 Lite — integracja Home Assistant

Natywna (lokalna, po Bluetooth LE) integracja Home Assistant dla odkurzacza
**Roidmi X20 Lite**, znanego w reklamie BLE jako **ROIDMI NEX Vacuum**.
Nie wymaga aplikacji producenta, konta Xiaomi ani chmury.

## Co robi

- Łączy się bezpośrednio z odkurzaczem przez Bluetooth LE (usługa `0xFFD0`).
- Odczytuje baterię, napięcie, stan pracy, ładowanie, stan filtra HEPA, błędy,
  liczniki pracy i wersje oprogramowania.
- Pozwala **wyzerować licznik filtra HEPA** przyciskiem w Home Assistant.
- Pokazuje wszystko jako standardowe encje HA — wystarczy zwykła karta Lovelace.

## Założenia

- Home Assistant z działającym Bluetooth albo ESPHome Bluetooth proxy
  (wymagane połączenie GATT, nie tylko nasłuch reklam).
- Odkurzacz musi być w zasięgu adaptera/proxy — najlepiej w miejscu ładowania.
- W danym momencie odkurzacz obsługuje jedno połączenie BLE. Gdy HA jest
  połączone, aplikacja producenta nie połączy się równocześnie.
- Odkurzacz sam rozłącza bezczynne połączenie po około 4 sekundach. Integracja
  łączy się więc cyklicznie (domyślnie co 60 s), odczytuje dane i rozłącza.

## Jak to działa

Protokół został ustalony na podstawie publicznego kodu rodziny Roidmi cleaner
(`devbis/ble2mqtt`, licencja MIT), wtyczki Xiaomi Home `roidmi.cleaner.v382`
(używanej wyłącznie jako dokumentacja) oraz własnych nagrań z odkurzacza X20 Lite
(firmware V0.0.6, MCU V0.1.3).

| Charakterystyka | Zawartość |
|---|---|
| `FFD1` | napięcie pakietu (centywolty), bajt „procentu” (w X20 Lite zawsze 0), czas podświetlenia |
| `FFD2` | stan pracy (`0x51` praca, `0x53` czuwanie, `0x54/0x55` ładowanie), tryb, moc niskiego biegu; tu wysyła się reset filtra (`A2 52`) |
| `FFD3` | liczniki: całkowity czas, czas sprzątania, czas użycia filtra HEPA |
| `FFD4` | wersja MCU / BLE / UI |
| `FFD6` | kody błędów (szczotka, pojemnik, temperatura, filtr) |

**Procent baterii** jest szacowany z napięcia pakietu 8S Li-ion, ponieważ
X20 Lite nie podaje użytecznego procentu w BLE (bajt w `FFD1` jest stale `0`).
Surowa wartość jest dostępna jako encja diagnostyczna. Pełne naładowanie
obserwowano przy około 32,6–33,6 V.

## Uruchomienie

### HACS (zalecane)

1. HACS → Integracje → menu → **Custom repositories**.
2. Dodaj adres `https://github.com/19arek93/HA_BLE_Roidmi` jako kategorię **Integration**.
3. Zainstaluj **Roidmi X20 Lite** i uruchom ponownie Home Assistant.
4. Położyć odkurzacz w zasięgu Bluetooth HA (np. na ładowarce).
5. Ustawienia → Urządzenia i usługi → **Dodaj integrację** → „Roidmi X20 Lite”.
   Urządzenie powinno zostać wykryte automatycznie; wystarczy potwierdzić.

### Ręcznie

Skopiuj katalog `custom_components/roidmi_x20lite` do
`config/custom_components/` w Home Assistant i uruchom ponownie HA.

## Encje

- `sensor.*_battery` — bateria % (szacowana z napięcia; atrybuty: surowy procent, napięcie)
- `sensor.*_battery_voltage` — napięcie pakietu (V)
- `sensor.*_state` — stan: `working`, `standby`, `charging`, `closed`
- `binary_sensor.*_charging` — ładowanie
- `sensor.*_filter_remaining` — pozostały filtr HEPA (%)
- `sensor.*_filter_used` — czas użycia filtra (h)
- `sensor.*_error` — aktywny błąd lub `OK`
- `binary_sensor.*_problem` — problem (device class `problem`)
- `button.*_reset_filter` — reset licznika filtra HEPA
- encje diagnostyczne: napięcie, surowy procent, liczniki, wersje, moc niskiego biegu

## Karta w Home Assistant

Przykład: [`examples/dashboard.yaml`](examples/dashboard.yaml).
Wystarczy wkleić do edytora karty Lovelace i poprawić nazwy encji, jeśli Twoje
urządzenie ma inną nazwę.

## Ograniczenia

- Bateria jest **szacowana**, nie mierzona; pod obciążeniem napięcie spada,
  więc wynik może się różnić od wskazania diod.
- Reset filtra został potwierdzony na X20 Lite (po resecie `hepa_used_seconds`
  = 0, filtr = 100%).
- Zmiana mocy niskiego biegu (`A2 51`) jest znana z protokołu, ale nie jest
  jeszcze wystawiona w tej wersji.
- Brak odkurzacza w zasięgu = encje niedostępne; to normalne dla BLE.
- Jeśli HA stoi daleko od ładowarki, dodaj ESPHome Bluetooth proxy w pobliżu.

## Wersjonowanie

- `0.1.0` — pierwsza wersja: odczyt danych, reset filtra HEPA, karta Lovelace.

## Narzędzia diagnostyczne

Katalog `tools/` zawiera skrypty użyte do zbadania protokołu (skan BLE, odczyt
GATT, dekoder ramek, logowanie ładowania, test resetu filtra). Wymagają
Pythona i biblioteki `bleak`; nie są potrzebne do działania integracji.

## Źródła i podziękowania

- [`devbis/ble2mqtt`](https://github.com/devbis/ble2mqtt) — open-source (MIT)
  implementacja protokołu Roidmi cleaner; issue #82 „Support for Roidmi NEX2 Pro”.
- Wtyczka Xiaomi Home `roidmi.cleaner.v382` — wykorzystana jako dokumentacja
  protokołu, bez kopiowania kodu.
- [Gadgetbridge PR #6674](https://codeberg.org/Freeyourgadget/Gadgetbridge/pulls/6674)
  — obsługa starszego Roidmi F8; stamtąd pochodzi podejście „procent z napięcia”.
- Własne nagrania BLE z odkurzacza X20 Lite (usługa 0xFFD0, FFD1–FFD6).
