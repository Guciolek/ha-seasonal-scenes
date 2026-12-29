<p align="center"><img src="custom_components/seasonal_scenes/brand/icon@2x.png" width="140" alt="Ikona Seasonal Scenes"></p>

# Seasonal Scenes

[English](README.md) · **Polski**

[![buycoffee.to](https://img.shields.io/badge/buycoffee.to-guciolek-ffbf00?logo=buymeacoffee&logoColor=black)](https://buycoffee.to/guciolek)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-guciolek-ffdd00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/guciolek)
[![GitHub Sponsors](https://img.shields.io/badge/GitHub%20Sponsors-Guciolek-ea4aaa?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/Guciolek)
![Licencja: MIT](https://img.shields.io/badge/licencja-MIT-blue)

**Tło w Home Assistancie, które zmienia się z porą dnia, porą roku i świętami.**

Śnieg zimą, kwitnące drzewa wiosną, choinka na Boże Narodzenie, pisanki na Wielkanoc. Każda z 30 scenerii ma dobrane
kolory kart, menu i okien, a zmienia się sama według wschodu i zachodu słońca w Twojej okolicy.
Bez YAML-a, bez automatyzacji i bez dodatkowych kart.

![Panel z kartą Seasonal Scenes](docs/img/dashboard.jpg)

## Co potrafi

- **30 scenerii**: zima, wiosna, lato, jesień, Boże Narodzenie i Wielkanoc, każda o świcie, rano, w dzień, wieczorem
  i w nocy.
- **Zmienia się sama**: według słońca albo o godzinach, które ustawisz.
- **Karta z miniaturami**: jedno dotknięcie zmienia tło, a przełącznik włącza tryb automatyczny.
- **Telefon ma własny obraz**, ułożony pod pionowy ekran, a nie przycięty z szerokiego. Tło nie rusza się przy
  przewijaniu.
- **Wygląd ciemny, jasny albo taki jak w urządzeniu.**
- Działa bez internetu. Obrazy są częścią integracji (około 9 MB).
- Po polsku i po angielsku.

![Wszystkie 30 scenerii](docs/img/scenes.jpg)

## Instalacja

Wymaga Home Assistanta 2025.4 lub nowszego.

**Home Assistant 2026.11 lub nowszy** (wbudowany Marketplace): **Ustawienia → Marketplace**, wyszukaj **Seasonal Scenes**
i wybierz instalację.

**Starszy Home Assistant** z [HACS](https://hacs.xyz): wyszukaj **Seasonal Scenes**, pobierz i uruchom ponownie Home
Assistanta.

Jeśli nie ma go w wyszukiwarce, dodaj adres ręcznie: w Marketplace przez dodawanie z linku, w HACS przez ⋮ →
**Niestandardowe repozytoria**. Adres: `https://github.com/Guciolek/ha-seasonal-scenes` (w HACS typ **Integracja**).

**Bez HACS**: skopiuj `custom_components/seasonal_scenes` do folderu `custom_components` w konfiguracji i uruchom ponownie
Home Assistanta.

## Pierwsze uruchomienie

1. **Ustawienia → Urządzenia i usługi → Dodaj integrację → Seasonal Scenes.**
2. Wybierz pory roku, święta, sposób zmiany pory dnia i wygląd. Na początek wystarczą ustawienia domyślne.
3. Gotowe. Tło zmieni się na każdym urządzeniu, które używa domyślnego motywu.

### Dodaj kartę

1. Otwórz panel i wybierz ołówek → **Dodaj kartę**.
2. Wyszukaj **Seasonal Scenes** i dodaj. Nie trzeba nic wpisywać.

Dotknij obrazka, aby włączyć scenerię. Zostanie, dopóki nie włączysz znowu **Automatycznie**. **Wyłącz scenerie** przywraca
poprzedni motyw.

<p>
  <img src="docs/img/phone-card-pl.jpg" width="260" alt="Karta na telefonie">
  <img src="docs/img/phone-background.jpg" width="260" alt="Tło przygotowane dla telefonu">
</p>

## Ustawienia

**Ustawienia → Urządzenia i usługi → Seasonal Scenes → ⚙** albo **Ustawienia** na dole karty.

| Menu | Co można zmienić |
|---|---|
| Sceneria na ekranie | tryb automatyczny albo jedna sceneria wybrana ręcznie |
| Pory roku i święta | których używać, od kiedy do kiedy Boże Narodzenie, ile dni przed Wielkanocą, Wielkanoc zachodnia lub prawosławna |
| Pora dnia | według słońca albo o pięciu własnych godzinach |
| Ciemny czy jasny | ciemny (najczytelniejszy), jasny albo taki jak w telefonie lub komputerze |

### Kiedy się zmienia?

| Sceneria | Według słońca |
|---|---|
| świt | 40 minut przed wschodem |
| ranek | 20 minut po wschodzie |
| dzień | po 30 % czasu między wschodem a zachodem |
| wieczór | 45 minut przed zachodem, w długie dni wcześniej |
| noc | 45 minut po zachodzie |

- Pory roku zaczynają się 1 marca, 1 czerwca, 1 września i 1 grudnia. Na południe od równika są zamieniane same.
- Boże Narodzenie trwa od 1 grudnia do 6 stycznia, Wielkanoc od Niedzieli Palmowej do Poniedziałku Wielkanocnego. Oba
  okresy można zmienić lub wyłączyć.
- Wyłączoną porę roku zastępuje poprzednia.

## Automatyzacje

Integracja dodaje dwie encje, więc scenerię można zmieniać też z automatyzacji, skryptu albo głosem:

| Encja | Co robi |
|---|---|
| `select` Sceneria | bieżąca sceneria; wybranie jednej wyłącza tryb automatyczny. Atrybuty: `automatic_scene`, `next_change` |
| `switch` Automatycznie | tryb automatyczny |

Przykład jest w [angielskiej wersji](README.md#use-in-automations).

## Gdy coś nie działa

**Jedno urządzenie nie pokazuje scenerii.** Ma ustawiony własny motyw. Otwórz profil (Twoje imię w lewym dolnym rogu)
i wybierz motyw domyślny albo **Seasonal Scenes**. Karta też o tym ostrzega.

**Jeden panel nie pokazuje scenerii.** Ten widok ma własne tło lub motyw. Edytuj widok i usuń je.

**Karty nie ma na liście.** Odśwież stronę. W aplikacji na telefonie wyczyść pamięć podręczną interfejsu w ustawieniach
aplikacji towarzyszącej (Rozwiązywanie problemów).

**Chcę wrócić do starego motywu.** Wybierz w karcie **Wyłącz scenerie** albo usuń integrację. Poprzedni motyw domyślny
wróci sam.

## Znane ograniczenia

Home Assistant nie ma publicznego sposobu na dodanie motywu przez integrację. Seasonal Scenes wpisuje więc swój motyw
bezpośrednio do wewnętrznej listy motywów interfejsu (`hass.data["frontend_themes"]`) i wysyła zdarzenie `themes_updated`.
To wewnętrzny element Home Assistanta, a nie oficjalny interfejs, więc przyszła aktualizacja Home Assistanta może
zepsuć scenerie (tło przestanie się zmieniać albo motyw zniknie z listy). Jeśli tak się stanie, zgłoś problem; reszta
Home Assistanta działa dalej, a usunięcie integracji przywraca poprzedni motyw.

## Skąd są obrazy

Każda sceneria to render 3D wykonany skryptami z [tools/render](tools/render). Bez cudzych zdjęć i modeli.

## Wsparcie

Seasonal Scenes jest za darmo. Jeśli rozjaśnia Twój dom, możesz postawić mi kawę:

- [buycoffee.to/guciolek](https://buycoffee.to/guciolek)
- [buymeacoffee.com/guciolek](https://buymeacoffee.com/guciolek)
- [GitHub Sponsors](https://github.com/sponsors/Guciolek)

Błędy i pomysły: [GitHub issues](https://github.com/Guciolek/ha-seasonal-scenes/issues).

## Licencja

[MIT](LICENSE)
