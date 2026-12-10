# Zgłoszenia z gry → GitHub Issues

Przycisk „✉ Zgłoś" w grze wysyła JSON do Cloudflare Workera, a ten zakłada Issue w repo.
Token GitHuba jest tylko w Workerze (nie w grze).

## Ustawienie (jednorazowo, ~10 min, robi właściciel)
1. GitHub → Settings → Developer settings → Fine-grained tokens → nowy token: tylko repo `Ostatni-Peron`, uprawnienie **Issues: Read and write**. Skopiuj go.
2. Konto na cloudflare.com (darmowe) → Workers & Pages → Create → Worker → wklej `tools/zgloszenia-worker.js` → Deploy.
3. Worker → Settings → Variables: `GH_REPO` = `Thenatoorat1/Ostatni-Peron`, `ALLOW_ORIGIN` = `https://thenatoorat1.github.io`, `GH_TOKEN` = token (Encrypt / sekret).
4. Skopiuj adres Workera (`https://....workers.dev`) i wklej do `REPORT_URL` w `index.html` (albo podaj go Claude).
