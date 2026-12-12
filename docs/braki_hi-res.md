# Co zostało w niskiej jakości (stan 0.33.2) i co z tym zrobić

Tryb Średnia/Wysoka podmienia piksele na hi-res tam, gdzie jest atlas: teren (2×) oraz obiekty z `assets/hr_obj.webp` (3×). Reszta nadal 1×.

## 1. Zrobione w hi-res
Teren ulicy · 7 wraków aut (4 widoki z kamery, ustawione wzdłuż ulicy) · beczki, skrzynie, opony, worki, latarnia (z `mag/elementy_map`) · ~12 znaków/słupów wzdłuż ulicy.

## 2. Mam już materiał, robię sam (nic od Ciebie)
- Dodatkowe pojazdy z `mag/pojazdy2` i `mag/pojazdy` (kombi z bagażnikiem, minibus/van z bluszczem, sedan z mchem, motocykle, hulajnogi) — część na szarym tle, wymaga innego klucza koloru.
- Stos desek, skrzynka narzędzi, kartony jako nowe obiekty (przeszukiwane).
- Budynki i wnętrza: tekstury ścian/dachów (`mag/budynki_tekstury`) i wyposażenie (`mag/wyposazenie`, 60 arkuszy) — to etap 2 silnika (nakładanie tekstur na ściany budynków i meble 3×).
- Postacie: modele 3D są (gracz, Ruda, złomiarze, cyborg, pająk, zombie, szkielet, Kreska, Zawias, strażnik), Blender (bpy) działa w tym środowisku → przerenderuję w 3×. Prototyp gracza jest w `assets/gracz_hr` (48 klatek: idle/celuje/chód ×8 kierunków), jeszcze niepodłączony do gry. Wymaga etapu 4 silnika (dynamiczne sprite'y hi-res). Zostaje otwarta sprawa animacji chodu (plan E w `plan-grafika-weekend.md`).

## 3. Trzeba wygenerować NOWE grafiki (stare są pikselartowe, ze starego arkusza `rekwizyty_pustkowie.png` albo narysowane pod 1×)
Format jak dotąd: **tło magenta #FF00FF, kamera izometryczna ~35°, bez cienia pod spodem, styl fotorealistyczny, zniszczony, postapokaliptyczny**. Obiekty okrągłe/symetryczne (drzewa, krzaki, głazy) wystarczy jeden widok na komórkę; obiekty długie (bariery, zasieki, płyty, wraki) — arkusz 2×2 = 4 obroty kamery o 90°.

Kolejność wg tego, co najbardziej rzuca się w oczy:

| # | Element (w grze) | Ile | Arkusz | Prompt (po angielsku, doklej styl) |
|---|---|---|---|---|
| 1 | Sosna (34 szt.) | 4 warianty | 2×2 pojedyncze widoki | „Four different tall Scots pine trees, some with dead brown lower branches, one leaning, isometric 35° view, each in its own cell" |
| 2 | Brzoza (15) | 4 | 2×2 | „Four different silver birch trees, white peeling bark with black marks, sparse yellow autumn leaves, one half-dead" |
| 3 | Martwe drzewo (10) | 4 | 2×2 | „Four dead leafless trees, grey cracked bark, twisted bare branches, exposed roots" |
| 4 | Krzak (15) + Suchy krzak (14) | 4 + 4 | 2×4 | „Four green wild shrubs overgrown with ivy" / „Four dry thorny dead bushes with grey branches" |
| 5 | Trawa (29) | 6 kęp | 2×3 | „Six clumps of tall dry wasteland grass and weeds, yellow-green, isometric" |
| 6 | Głazy (13) | 4 | 2×2 | „Four piles of grey granite boulders with moss and scattered smaller rocks" |
| 7 | Płyta betonowa (6) + Gruz (1) | 2 + 2 | 2×2 (4 obroty) | „A broken concrete slab with bent rebar sticking out, cracked, weeds in the cracks" / „A pile of brick and concrete rubble" |
| 8 | Bariera betonowa (3) | 1 | 2×2 (4 obroty) | „A Jersey concrete road barrier, chipped, rusty rebar, graffiti smudges" |
| 9 | Zasieki (5) | 1–2 | 2×2 (4 obroty) | „A section of barbed-wire barricade on wooden and steel posts, rusty, tangled coils" |
| 10 | Beczka z ogniskiem + Beczka z paliwem | 2 | 2×2 | „A rusty burn barrel with holes and glowing embers/flames" (płomień osobno, bez płomienia także) / „Rusty fuel drum with a faded hazard label" |
| 11 | Szyld STONKA, kontener na śmieci, kosz, sejf | po 1 | każdy 2×2 (4 obroty) | „A rusty dumpster / street litter bin / floor safe, dented" — szyld: „A worn store sign reading STONKA" (tekst ustalimy po wycięciu, żeby nie był krzywy) |
| 12 | Wrak drona bojowego, wrak robota | 2 | każdy 2×2 (4 obroty) | „A crashed combat drone wreck on the ground, bent rotors, scorched metal" / „A wrecked bipedal walker robot lying on its side, exposed cables" |

## 4. Co zrobię, gdy to dostanę
Wytnę komponenty (jak przy `elementy_map`), podmienię stare obiekty w tych samych miejscach, zachowam kolizje i przeszukiwanie, dodam do atlasu hi-res. Dla 1–12 to jedna sesja bez Magnifica (kredyty nie są potrzebne).
