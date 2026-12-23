# Hodiny Bitcoin cyklu pre Braiins Deck

Tento repozitár každý deň automaticky:

1. stiahne včerajšiu uzatváraciu cenu BTC/USD (Coinbase, pri výpadku Kraken alebo CoinGecko),
2. vykreslí obrázok 1280 × 480 px so špirálou ceny, ciferníkom 48 mesiacov štvorročného cyklu a ručičkou na aktuálnom mesiaci,
3. zverejní ho na GitHub Pages, odkiaľ si ho Braiins Deck načíta cez widget **Image**.

Všetko beží zadarmo na GitHube, doma netreba žiadny server.

## Obsah

| Súbor | Na čo slúži |
|---|---|
| `generate.py` | stiahne ceny a vykreslí `site/hodiny.png` |
| `data/btc_daily.csv` | denná história cien od 18. 7. 2010 (každý deň sa doplní) |
| `.github/workflows/denne.yml` | plánovaná úloha, ktorá sa spúšťa každý deň o 01:17 UTC |
| `requirements.txt` | potrebné Python knižnice |

## Nastavenie (asi 10 minút)

### 1. Vytvor repozitár

1. Na [github.com/new](https://github.com/new) zadaj názov `btc-hodiny-cyklu`.
2. Zvoľ **Public**. GitHub Pages je v bezplatnom účte dostupné len pre verejné repozitáre. Repozitár neobsahuje nič citlivé, len ceny a skript.
3. Klikni **Create repository**.

### 2. Nahraj súbory

1. V novom repozitári klikni **uploading an existing file**, prípadne **Add file → Upload files**.
2. Pretiahni do okna všetky súbory a priečinky z rozbaleného balíka.
3. Klikni **Commit changes**.

Priečinok `.github` je na Macu aj v Linuxe skrytý. Ak sa nenahrá, vytvor súbor workflowu ručne:

1. Klikni **Add file → Create new file**.
2. Ako názov zadaj `.github/workflows/denne.yml`.
3. Vlož doň obsah súboru `denne.yml` z balíka a klikni **Commit changes**.

### 3. Zapni GitHub Pages

1. Otvor **Settings → Pages**.
2. V časti **Build and deployment** nastav **Source** na **GitHub Actions**.

### 4. Prvé spustenie

1. Otvor kartu **Actions**. Ak sa zobrazí výzva na povolenie workflowov, potvrď ju.
2. Vľavo vyber **Denná aktualizácia hodín cyklu** a klikni **Run workflow**.
3. Po približne 2 minútach by mali byť oba kroky (build aj deploy) zelené.
4. Skontroluj výsledok v prehliadači:
   - stránka: `https://TVOJE-MENO.github.io/btc-hodiny-cyklu/`
   - obrázok: `https://TVOJE-MENO.github.io/btc-hodiny-cyklu/hodiny.png`
   - stav: `https://TVOJE-MENO.github.io/btc-hodiny-cyklu/status.json`

`TVOJE-MENO` nahraď svojím používateľským menom na GitHube.

### 5. Nastav Braiins Deck

1. Otvor webové rozhranie Decku (adresa Decku v domácej sieti) a v ňom **Display Widgets**.
2. Pridaj novú scénu na celú obrazovku (veľkosť **Full**, 1280 × 480).
3. Vyber widget **Image** a nastav:
   - **Image URL:** `https://TVOJE-MENO.github.io/btc-hodiny-cyklu/hodiny.png`
   - **Refresh interval (seconds):** `3600`
   - **Sizing:** `Fit`
4. Ulož. Obrázok sa načíta hneď. Ak chceš okamžitú obnovu, ťukni naň a zvoľ **Reload**.

Obrázok má presne 1280 × 480 px, takže sa nebude orezávať ani zmenšovať.

## Ako čítať obrázok

- **Špirála:** 1. 1. 2009 je na 12. hodine. Krivka sa točí v smere hodinových ručičiek a jedna otáčka trvá 4 kalendárne roky. Každý krúžok znamená 10-násobnú cenu.
- **Ciferník:** 48 dielikov, jeden dielik je jeden mesiac. Zelený štvrťkruh je býčí rok ('13, '17, '21, '25, '29). Červený je medvedí rok ('14, '18, '22, '26). Žltá polovica sú dva roky zotavenia.
- **Ručička a modrý dielik:** aktuálny mesiac. Posunie sa prvý deň v mesiaci.
- **Body:**
  - zelené: historické maximá (veľké body sú vrcholy cyklov),
  - červené: dná cyklov (prázdny krúžok znamená zatiaľ najnižšiu cenu aktuálneho cyklu),
  - biele: halvingy,
  - modrý: posledná cena.
- **Dlaždice:**
  - pokles od historického maxima,
  - mesiac cyklu a fáza,
  - odchýlka od 155-dňového priemeru ceny (zjednodušená náhrada nákladovej bázy krátkodobých držiteľov),
  - najnižšia cena aktuálneho cyklu.

## Údržba

- **5. halving** (odhad: jar 2028): po jeho uskutočnení doplň dátum do zoznamu `HALVINGS` v `generate.py`.
- **Ručné vykreslenie bez sťahovania:** `python generate.py --no-update`
- **Náhľad iného mesiaca:** `python generate.py --no-update --now 2027-06-15`
- **Ak workflow zlyhá:** GitHub ti pošle e-mail. Najčastejšie pomôže znova ho spustiť. Ak padá krok s `git push`, nastav **Settings → Actions → General → Workflow permissions** na **Read and write permissions**.
- **Výpadok cenových zdrojov:** keď nefunguje ani jeden zdroj, obrázok sa aj tak vykreslí z uložených dát. Ručička sa teda posúva ďalej, len cena ostane z posledného úspešného dňa.

## Poznámky

- Graf je inšpirovaný špirálovým grafom analytika Rational Root (Bitcoin Strategy). Vykresľuje ho tento skript z verejných cenových dát, nie je to kópia jeho grafu.
- Historické ceny do 24. 5. 2026 pochádzajú z komunitných dát Coin Metrics, od 20. 5. do 8. 12. 2026 z Yahoo Finance a ďalej z verejného API Coinbase (záložne Kraken a CoinGecko).
- Nejde o investičné odporúčanie.
