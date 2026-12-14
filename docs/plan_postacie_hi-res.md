# Plan: postacie hi-res (gracz + Ruda najpierw)

Decyzja użytkownika (2026-12-12): zakres „Gracz + Ruda”, potem reszta.

## Pomiary (assets/chars.json)
- 14 831 klatek części ciała w 1× = 2,55 Mpx. Sam gracz (`ty`, zestawy rifle/oneR/oneL): 10 959 klatek, 0,88 Mpx.
- Warstwy ubrań/broni `chars_mx_*` (20 atlasów po ok. 2048×350 = 0,7 Mpx): razem ok. 14 Mpx w 1×.
- W 3× pikseli jest 9× więcej: samo ciało gracza ≈ 8 Mpx, ubrania ≈ 126 Mpx → nie do wczytania naraz. W 2× (4×): ciało 3,5 Mpx, ubrania 56 Mpx.

## Architektura (ta sama co obiekty hi-res 0.33.1+)
1. Każda część postaci (`im` w `drawChar`) dostaje hi-res odpowiednik (te same ox/oy/w/h × S) w atlasie; `fPick` już wskazuje część (`-(refs.length+2)`).
2. W `gfxPresent` maska dla `fPick<0` → id dynamiczne (od 2048), tekstura danych 4096×2 uzupełniana co klatkę: (rect atlasu, ax+im.ox, ay+im.oy, S, lustro).
3. Atlas postaci ładowany leniwie: per typ/zestaw/kierunek (1/8 danych), LRU w pamięci GPU.
4. Części bez hi-res zostają w 1× (nie mieszamy na jednej postaci: dopóki warstwy ubrań nie mają hi-res, postać zostaje w 1×).

## Render
- Skrypt: `tools/render_char3.py` (Blender Cycles CPU, 24 próbek, SS=2 → trzeba SS=3 bez zmniejszania). Cały render w chmurze CPU: godziny; plan z 03.12 zakładał render na komputerze użytkownika (GPU) — komputer jest teraz **niepodłączony**.
- Najtańszy wariant na start: tylko ciało gracza, zestaw rifle, stan bazowy + 1 domyślny strój, 3 pozy (stój, chód, celowanie) × 8 kierunków, bez rozczłonkowania (przy ranach/odcięciu fallback do 1×).

## Kolejność
A) render ciała gracza 3× (rifle) i ubrań domyślnych → B) atlas + lazy loader → C) dynamiczne id w shaderze → D) Ruda → E) pozostałe pozy/zestawy → F) złomiarze, Kreska, Zawias, strażnik → G) potwory.

## Stan 2026-12-14
- Gotowe atlasy: mx, mx_k, mx_p, mx_c (błąd ≈0.001), mx_g (pistolet), mx_x (tylko climb i dback; pcrawl/pidle/pfire/caim ODRZUCONE – błąd 0.03–0.15, receptura renderu nie odtwarza kafli 1×; do zbadania: kadr/offset póz leżących).
- Proces w tle ginie przy bezczynnej sesji – wznawiać (`setsid nohup python3 tools/hr_all.py`), jest wznawialny.
