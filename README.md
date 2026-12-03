# Report mikroklímy

Workflow publikuje súbor `vyhodnotenie_mikroklimy.html` na GitHub Pages ako
`index.html` po pushnutí zmien do vetvy `main`. Možno ho spustiť aj manuálne
v záložke Actions. Publikuje sa iba HTML report, nie CSV ani ostatné súbory.

V nastaveniach repozitára v časti **Settings → Pages → Build and deployment**
vyberte ako zdroj **GitHub Actions**, nie **Deploy from a branch**. Pri
publikovaní z vetvy sa namiesto reportu môže zobraziť tento README. Po zmene
nastavenia spustite workflow v záložke Actions alebo pushnite zmeny do `main`.
Dostupnosť GitHub Pages pre súkromný repozitár závisí od plánu GitHub; pred
publikovaním overte viditeľnosť stránky.

Workflow report negeneruje: pred pushnutím nových údajov ho aktualizujte
lokálne príkazom:

```sh
python3 analyzuj_mikroklimu.py
```

Potom do commitu zahrňte aktualizovaný HTML report. Ak v posledných siedmich
kalendárnych dňoch nie sú dáta, skript skončí s chybou a nevytvorí nový report.
