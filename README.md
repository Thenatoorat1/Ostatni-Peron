# Ostatni Peron

Izometryczne RPG w przeglądarce w klimacie starego Fallouta: powojenna Europa, metro, pustkowia i lasy.

Zagraj: https://thenatoorat1.github.io/Ostatni-Peron/

## Co jest w repo

- `index.html` – aktualne demo (prerenderowana grafika, realna skala, niszczenie i odstrzeliwanie kończyn).
- `assets/` – sprite'y: świat (`world_*`, `ground.png`) i postacie (`chars_*`). Pliki `*_geo.png` to mapy głębokości i wysokości.
- `demos/` – wcześniejsze wersje: `woksele.html` (świat z wokseli) i `sprite-proceduralne.html` (sprite'y generowane kodem).
- `tools/` – skrypty: `render_char.py` (render postaci w Blenderze, bpy), `pack_chars.py` (atlas postaci), `build_world.py` (wycinanie i mapy głębokości dla obrazów świata), `worldkit.py` (edycja zbudowanego świata bez źródeł), `expand_street.py` (ulica 48 m: pustkowie, jaskinia, obóz złomiarzy, wrak drona), `edit_base.py` (układ bazy: sypialnia, generator, podest i pole bramy).
- `mag/` – obrazy z Magnific użyte w wersji 48 m (jaskinia, zasieki, rekwizyty pustkowia, tekstura ziemi, wraki drona i robota, wybuch, portret Kreski).
- `assets/ulica30/`, `assets/baza/zrodlo/` – stan przed rozbudową, z niego startują skrypty.

## Sterowanie

WASD ruch, mysz celowanie i strzał (działko: przytrzymaj), 1–9 broń, F użyj/rozmawiaj, Q/E obrót kamery (także w bazie), kółko myszy lub +/− zoom, strzałki lub przeciąganie prawym (środkowym) przyciskiem myszy — rozglądanie się po mapie bez ruszania postacią (V lub ⌖ wraca do postaci), Esc pauza i głośność (ogólna, muzyka, efekty, głosy), M dźwięk, Spacja zwolnione tempo, R od nowa.

## Licencje grafiki

- Postacie i pies: modele Quaternius (Ultimate Modular Men, Ultimate Animated Animals), CC0.
- Budynki, rekwizyty, drzewa i tekstury: wygenerowane w Magnific.
- Efekty dźwiękowe i muzyka (`assets/snd/`): wygenerowane w Magnific.

## Skażona strefa (wrak drona bojowego)
Nad wrakiem drona bojowego i robota (lewa strona mapy) wisi kwasowa chmura. Bez maski gazowej z działającym filtrem kaszlesz i tracisz zdrowie (tułów i głowa). Maska leży w skrzyni wojskowej w południowo-wschodnim rogu mapy, zapasowy filtr jest m.in. we wraku robota (dwuklik w plecaku wkręca nowy filtr). Stan filtra widać w lewym górnym rogu. We wraku drona: rdzeń zasilający (montuje się go w generatorze w bazie: brama rozpala się szybciej i dłużej trzyma pole, lampy świecą jaśniej), serwomotory, płyta pancerna, moduł celowniczy i ogniwa energetyczne. Kreska opowiada o mgle w rozmowie.

Postać: nogi idą w kierunku ruchu, tułów obraca się za kursorem (przy cofaniu się krok idzie do tyłu). Latarka na szelce świeci z wysokości ramienia.

## Mechaniczny kleszcz
Za wrakiem drona bojowego w skażonej strefie czai się sześcionożny robot i pilnuje łupu z okrągłą tarczą (model: `tools/render_tick.py` w Blenderze, pakowanie do atlasu: `tools/pack_tick.py`, atlas bez kleszcza zostaje w `assets/chars_base/`). Siedzi schowany za wrakiem; gdy podejdziesz albo zaczniesz przeszukiwać wrak, wskakuje na drona z piskiem, skacze na ciebie i bije odnóżami. Pancerz przyjmuje tylko 30% obrażeń od zwykłych kul — ogień, wybuchy, broń biała i karabin zębaty działają w pełni. Po śmierci zostawia serwomotory i ogniwa.

## Ekran startowy
Logo i tło ekranu tytułowego wygenerowane w Magnificu (źródła w `mag/tytul/`, w grze `assets/tytul/`). Ekran ma napis DEMO, numer wersji (`GAME_VERSION` w `index.html`), przycisk „Rozpocznij przygodę” (lub Enter) i „Ustawienia” (głośność — te same co w pauzie pod Esc).

## Wytwarzanie, baza, radio
- **Pochodnia:** H rzuca zapaloną pochodnią tam, gdzie celujesz; płonie na ziemi, oświetla teren i podpala to, w co trafi. F przy niej — podnieś.
- **Rozkładanie i wytwarzanie:** w plecaku przyciski „⚒ Wytwarzanie” i „Rozłóż” (ubrania tniesz na szmaty w terenie). Przy warsztacie w bazie (F) wszystkie receptury i rozkładanie każdej rzeczy na części. Receptury: `RECIPES`, części: `DISM` w `index.html`.
- **Baza:** generator zużywa paliwo (zatankuj F z kanistrem; zapas w składziku obok generatora, Kwatermistrz sam dolewa), beczka na deszczówkę przy słupie z rynną (wkład filtra robisz przy warsztacie), warsztat stoi przy terminalu, skrzynie przy stole Kwatermistrza. W bazie broń jest schowana.
- **Terminal radiowy:** „Wyszukaj sygnał” — pierwszy namiar daje zadanie „Skrytka Szczura” na Kolejowej.

## Historia wersji
- **0.14.0** — jaskinia „Głębia” w skali monumentalnej (666×666 jednostek, 2,6× większa): wysokie skały i ściany bunkra (znacznie wyższe od postaci), duże szafy serwerowe i szafki dające osłonę, głazy i rumowisko, wyższe kryształy. Nowe tekstury z Magnifica w wyższej rozdzielczości (skała, żwir, beton, płytki, metal — `mag/jaskinia_tex/`, w grze `assets/jaskinia/tex_*.jpg`), jaśniejsze oświetlenie i mniej ciemnych plam.
- **0.15.0** — nowe stwory jaskini z grafikami z Magnifica (koncepty → modele 3D Tripo → render 8 kierunków w Blenderze, `tools/render_mon.py`, `tools/pack_mon.py`): Zombie-droid, Cyber-pies, Strażnik „Głębi” (teraz tylko wręcz), Pająk-cyborg, Mutant-szczur, Żuk kwasowy. Animacje (idle/chód/bieg/atak/śmierć) proceduralne. Nowe przedmioty z ikonami: Cybernetyczne ramię, Pancerz żuka, Woreczek kwasu, Cyber-oko, Rdzeń strażnika — wypadają ze stworów.
- **0.15.1** — pauza spacją przepuszcza teraz ekwipunek (I/Tab), zmianę broni (1–9) i kamerę (strzałki, prawy przycisk myszy, V, zoom, Q/E). Kamerę jaskini można obracać o 90° (Q/E): cały teren, pudła, światła i stwory są obracane i rysowane od nowa (ok. 1–3 s). Naprawiony kierunek patrzenia nowych stworów (zombie szedł bokiem — kolejność 8 kierunków w atlasie była odwrócona; `tools/render_mon.py` też poprawiony).
- **0.15.16** — nowy NPC: **Rdzeń**, szkielet z atomowym sercem (model, animacje chodu/bezczynności/ataku/śmierci z Mixamo, atlas `chars_mx_s`). Mieszka w kwaśnej mgle wokół wraku drona (nie robi mu krzywdy). Dialogi z historią (Strażnik-7 Instytutu Energii Atomowej), dwa zadania: „Zimny rdzeń” (3 ogniwa → filtry do maski i odtrutka) i „Części zamienne” (serwo + płyta pancerna → moduł celowniczy i amunicja). Ma temperaturę rdzenia: obelgi i trafienia ją podnoszą (60+ ostrzeżenie, 85+ atakuje wręcz, 100+ lub krytyczny tułów — Protokół Zero: odliczanie i wybuch). Ogniwo energetyczne w dialogu go studzi, a po ucieczce sam się uspokaja. Martwy, rozgrzany rdzeń też potrafi wybuchnąć.
- **0.15.15** — nowe animacje gracza (Mixamo, części ciała, 8 kierunków): leżenie, czołganie, strzał leżąc, celowanie z kucania, wspinaczka po drabinie, śmierć na plecach (atlas `chars_mx_x`). Ubrania (peleryna/kurtka/płaszcz) w tych pozach na razie pokazują bazowe ciało.
- **0.15.14** — jaskinia domyślnie w jakości wysokiej (nowe tło, kryształy, mgła) bez przełączania w ustawieniach; po obrocie kamery w jaskini dodatkowe zabezpieczenie zdejmujące czarną zasłonę.
- **0.15.13** — nowy model gracza (części ciała, animacje Mixamo) jest teraz domyślny zamiast starej postaci; przełącznik w ustawieniach „Nowy model gracza” zostaje na wypadek problemów.
- **0.15.12** — nowy przedmiot „Ręka androida” (broń biała, ikona `przedmioty/android_arm.png`): ciężka pałka (30 obr.). Klawisz **T** przy wybranej broni „Wręcz” (6) — chwyt oburącz za dłoń; wtedy LPM strzela niebieskim promieniem (85 obr., 4 ładunki), **Y** — wymiana zasilania (zużywa ogniwo energetyczne). Po rozładowaniu dalej bije jak pałka albo ją wyrzucasz. Licznik ładunków na przycisku „Wręcz”. Na start gracz dostaje jedną rękę (do testów). Animacja chwytu w modelu — później.
- **0.15.11** — nowy przedmiot: „Cybernetyczne rękawice MMA” (slot Ręce, ikona `przedmioty/cyber_mma_gloves.png`). Bez broni białej w ręku dają ciosy pięścią (30 obr., zasięg 5.5). Przedmiot cyborga — do zdobycia od niej (zadanie lub łup), gdy dodamy jej NPC. Cyborg: arkusze sprite (`mag/cyborg/sheets`, `tools/make_sheet.py`).
- **0.15.10** — tymczasowy „Glosariusz” w menu głównym (przycisk pod Ustawieniami): lista wszystkich postaci i stworów z opisem, grafiką koncepcyjną i podglądem animacji w grze (chód, bieg, atak, śmierć, kierunek 0–7, obracanie, warianty ubrań nowego modelu). Do usunięcia po skończeniu gry: blok HTML `#glos`, przycisk `#tGlos` i blok JS „GLOSARIUSZ”; grafiki w `assets/glosariusz`.
- **0.15.9** — nowy model gracza: stroje w nowym modelu. Kurtka, peleryna i płaszcz myśliwego mają własne warianty ciała (kaptur, kamuflaż) we wszystkich pozach nowego modelu; wybór wg tego, co gracz ma założone (na wierzch przed kurtką). Skrypt `tools/render_mx_outfit.py`. Szkielet wyrenderowany osobno, w grze jeszcze niepodpięty.
- **0.15.8** — nowy model gracza (opcja „Nowy model”): odpadanie kończyn z kikutami (nasadki na tułowiu i na oderwanej kończynie) oraz nowe pozy: bieg, skradanie/kucanie, strzał, przeładowanie, śmierć, postawa spoczynkowa. Brak jeszcze: leżenie/czołganie, wspinaczka, bronie jednoręczne, ubrania (peleryna, kurtka, płaszcz) — te pozy nadal używają starego modelu.
- **0.15.7** — jaskinia: w trybie „Jakość jaskini: wysoka” nowe kryształy (modele 3D z Blendera, 8 wariantów, własna poświata i pulsowanie, `assets/jaskinia/krysztaly`, `tools/render_crystal.py`) i mgła unosząca się nad wodą i kwasem. Szczegóły skał zachowują światło i cień z klatki. Dźwięki podpięte: szelest peleryny, kurtki i płaszcza (zakładanie i chód), wyciągnięcie broni przy zmianie, przeładowanie karabinu, włączenie lasera (zmiana broni z laserem i montaż), szelest plecaka przy otwarciu i zapięcie przy zamknięciu ekwipunku.
- **0.15.6** — „Jakość jaskini: wysoka” (Esc/Ustawienia, domyślnie wyłączona): skały, podłoga, woda i kwas w jaskini liczone w 2× większej rozdzielczości, z prawdziwymi teksturami (`tools/proto_hires/tex_*.jpg`) i gładkimi brzegami cieczy. Światło, cienie, postacie i efekty zostają w zwykłej rozdzielczości i są nakładane na szczegółowe tło. Tło buduje się w kilka sekund po wejściu do jaskini, po obrocie kamery (Q/E) i po otwarciu drzwi. Zużywa ok. 100 MB pamięci więcej.
- **0.15.5** — poprawka testowego chodu: kierunki nowego gracza były odbite lustrzanie (postać szła tyłem), dodana poza stania z karabinem w nowym modelu. Nowy model jest na razie tylko w chodzie i staniu z karabinem; reszta póz (bieg, kucanie, strzał, śmierć, odpadanie głowy) nadal używa starego modelu, więc postać się zmienia przy przełączaniu póz.
- **0.15.4** — materiały na przyszły tryb wysokiej jakości (`mag/ekwipunek`, bez zmian w grze): koncepty i modele 3D (GLB) trzech strojów gracza w A-pozie (peleryna deszczowa, kurtka ciepła, płaszcz myśliwego), trzech broni (karabin, strzelba, pistolet) i szkieletu z atomowym sercem i cyber-mózgiem; do riggowania w Mixamo i renderu w Blenderze.
- **0.15.4** — test: nowy chód gracza z animacji Mixamo (karabin opuszczony), złożony z osobnych części ciała, więc kończyny nadal mogą odpadać. Włączany w Ustawieniach/Pauzie ("Nowy chód (test)"), domyślnie wyłączony. Działa tylko przy chodzie z karabinem; stroje na razie nie są widoczne w tym chodzie. Narzędzia: `tools/retarget_mixamo.py`, `tools/render_mx_all.py`, `tools/pack_mx.py`, `tools/pack_mx_atlas.py`, atlas `assets/chars_mx.*`.
- **0.15.3** — jaskinia w wysokiej jakości (podgląd `__op.hiRender`, `tools/proto_hires/render_cave_hr.py`): koniec piłowatej krawędzi skały przy kwasie (nachylenie liczone per piksel, miękki zanik cieczy przy stromym brzegu). Nowe dźwięki (Magnific): kroki zależne od podłoża w jaskini (skała, płytki, krata, woda, po 2 warianty), szelest płaszcza myśliwego przy chodzie, a do późniejszego użycia: szelest peleryny i kurtki, plecak (zapięcie, szelest), wyciągnięcie broni, przeładowanie karabinu, włączenie lasera. Narzędzia prototypu: render rigowanego gracza (`tools/render_rig.py`), plecaki i kieszenie MOLLE (`tools/render_prop.py`, `assets/plecaki_hr`), referencja animacji postaci (`mag/ruda_ref`).
- **0.15.2** — kryształy w jaskini wydają niski, cichy bucząco-dźwięk (`snd/krysztal_buczenie.mp3`), głośniejszy im bliżej gracza. Narzędzia prototypu wysokiej jakości: `tools/render_crystal.py` (proceduralne kryształy w Blenderze, bez AI), `tools/proto_hires/compose_crystals.py` (podgląd: poświata kryształów + kwasowa mgiełka).
- **0.13.2** — jaskinia „Głębia” powiększona 1,65× (korytarze i sale proporcjonalne do postaci i stworów, ok. 422×422 jednostek), więcej kryształów i grzybów, światła i pozycje wrogów przeskalowane.
- **0.13.1** — poprawka: wejście do jaskini „Głębia” działa z większej odległości (F przy otworze skał, ok. 25 jednostek od wlotu) i łatwiej je znaleźć.
- **0.13.0** — nowa mapa: jaskinia „Głębia” (wejście z Ulicy Kolejowej przy obozie). Kompleks korytarzy i sal na różnych wysokościach, schodzący w dół: grota z grzybnią, obóz górników, wielka grota z jeziorem kwasu i kładką, komnata Burego, tunel serwisowy, zamknięty bunkier (karta „Głębia”), serwerownia i hala reaktora. Stwory: pająk-cyborg, zombie-droid, cyber-pies i Strażnik reaktora. Własne dźwięki (tło jaskini, jęki droidów, szczekanie psów, drzwi bunkra, terminal, brzęczenie reaktora, alarm), ok. 55 świateł, zadanie Kreski „Nieśmiertelniki Burego”. Kamera w jaskini jest stała (bez obrotu). Teren renderowany w locie z mapy wysokości (`tools/build_cave.py`).
- **0.12.0** — płaszcz myśliwego: maskowanie (-32% zasięgu wzroku wrogów, w bezruchu -52%), kroki o 40% cichsze, pająki mijają cię z mniejszej odległości; psy wyczuwają zapach (słabsze maskowanie).
- **0.11.3** — płaszcz myśliwego ma własną grafikę postaci w ekwipunku, a w grze maskujące kolory (zamiast żółtej peleryny).
- **0.11.2** — poprawka: ściany bazy po obróceniu kamery nie są już odbite lustrzanie (napisy „Ostatni Peron” czytelne, wylot tunelu przy torach).
- **0.11.1** — poprawka: drabina przy sklepie sięga od ziemi do dachu we wszystkich obrotach (zły format koloru pikseli drabiny powodował znikanie jej górnej części).
- **0.11.0** — myśliwy Sęk w lesie (poluje na pająki, rozmowa z głosem, zadanie „Mapa myśliwego”, nagroda: płaszcz maskujący; zaatakowany walczy sprytnie i robi uniki), pauza pod Spacją (zwolnienie czasu pod B), stół z radiem ma widok od tyłu po obróceniu kamery, poprawka: Kreska i Zawias nie wędrują już na drugą stronę mapy po obrocie kamery.
- **0.10.2** — poprawka: na piętrze kamienicy widać otwór klatki schodowej ze schodami i barierką (wcześniej było tam łóżko).
- **0.10.1** — poprawka: klucz do sejfu w pawilonie ma zawsze jeden z wrogich złomiarzy (wcześniej mógł trafić do Kreski albo Zawiasa).
- **0.10.0** — wytwarzanie i rozkładanie przy warsztacie, paliwo generatora i składzik kanistrów, beczka na deszczówkę z filtrem, terminal radiowy (Skrytka Szczura), rzut pochodnią, baza bez broni, tory obniżone i portal tunelu, mechaniczny kleszcz przy wraku drona bojowego, zadania w okienkach zleceniodawców, znacznik zwłok, ikony stanu postaci i krwawienie.
- **0.9.0** — ekran startowy z logo, DEMO i ustawieniami.
