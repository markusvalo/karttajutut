# Julkaisuohje: juttu alusta julkaisuun

Tämä ohje kulkee jutun ideasta julkaisuun ja LinkedIn-postaukseen asti. Säännöt, joihin ohje nojaa, ovat [CLAUDE.md](../CLAUDE.md):ssä
(*Juttu*, *Ehdottomat säännöt*), ja rakenteen perustelut ovat [ADR 0001](adr/0001-rakenne.md):ssä.

## Luonnosten näkyvyys (päätös 21.12.2026)

Luonnokset tehdään tähän julkiseen repoon `draft: true` -merkinnällä. Näkyvyys on hyväksytty:

| Missä | Mitä näkyy |
|---|---|
| GitHub (repo ja historia) | kaikki: teksti, kuvat, `tulokset.json` ja analyysin koodi, myös keskeneräisinä |
| Sivusto (Quarton `draft-mode: gone`) | luonnoksen osoite on olemassa, mutta sivu on tyhjä, eikä se näy listauksessa, haussa, RSS:ssä eikä sivukartassa |
| Sivusto, suorat osoitteet | luonnoksen `kuvat/` ja `tulokset.json` kopioituvat sivustolle, ja ne löytää suoralla osoitteella |

Älä siis kirjoita luonnokseen mitään, mikä ei saa olla julkista ennen julkaisua. Jos keskeneräisen jutun on myöhemmin
pysyttävä piilossa, vaihtoehto on yksityinen luonnosrepo, josta valmis juttu tuodaan tänne yhtenä PR:nä. Siitä tehdään
erillinen päätös.

## 1. Aloita

1. Tee issue (*Tehtävä*): mitä juttu selvittää, alue, aineistot ja koordinaattijärjestelmä.
2. Tee haara `juttu/<aihe>` mainista (Codespaces: *Code → Codespaces → Create codespace on main*, sitten haara VS Coden
   vasemmasta alakulmasta).
3. Kansiot ja nimet:

   ```
   posts/<vvvv-kk-pp>-<aihe>/index.qmd    teksti (päivä on suunniteltu julkaisupäivä, voi vaihtua)
   posts/<vvvv-kk-pp>-<aihe>/kuvat/
   analyysit/<aihe_alaviivoin>/            __init__.py, asetukset.yaml, hae.py, laske.py, kuvat.py
   tests/test_<aihe_alaviivoin>.py
   ```

   Mallina toimii `analyysit/tuulivoima_1250m/`. `asetukset.yaml`:n `julkaisu:` osoittaa jutun kansioon ja `data:`
   datakansioon (`data/raw|interim|processed/<data>/`), ja `epsg:` kertoo analyysin CRS:n (TM35FIN EPSG:3067 maakunnat
   ja koko Suomi, GK25FIN EPSG:3879 pääkaupunkiseutu ja tonttitaso).

## 2. Lähteet

1. Lisää jokainen uusi lähde `config/lahteet.yaml`:iin lisenssin, attribuution ja ajankohdan kanssa ennen käyttöä.
2. Tarkista kokoelma, CRS-tuki ja kentät: `pixi run python -m paikka kokoelmat <lähde>`.
3. Ei API-avaimia vaativia lähteitä ilman erillistä päätöstä (lukija ei voi toistaa analyysia), ei henkilötietoja.
   OpenStreetMap (ODbL) mainitaan aina.

## 3. Analyysi

1. Lisää `pixi.toml`:iin tehtävät `<aihe>-hae`, `<aihe>-laske` ja `<aihe>-kuvat`
   (`python -m analyysit.<aihe>.<vaihe>`).
2. `hae` lataa raakadatan `data/raw/`:iin (ei muokata), `laske` tuottaa välitulokset ja kirjoittaa jutun kansioon
   pienen `tulokset.json`:n, ja `kuvat` piirtää kuvat `kuvat/`-kansioon.
3. Kuvat: `nostokuva.png` 1920×1080 (jutun alku ja etusivun listaus, isot luvut), `jakokuva.png` 1200×630 (linkkikortti), muut
   1600 px leveitä. Jokaisessa kartassa lähde, lisenssi, aineiston ajankohta, CRS, mittakaava ja tarvittaessa
   pohjoisnuoli. Paletit `karttajutut.kartta`:sta, tekstit suomeksi, desimaalipilkku ja tuhaterotin välilyönti.
4. Testi ilman verkkoa `tests/`:iin. Tarkista `pixi run test` ja `pixi run lint`.
5. Raskaat haut kannattaa ajaa kehityskoneella, Codespaces riittää kirjoittamiseen ja esikatseluun.

## 4. Kirjoita

1. Aloita front matterilla (kopioi tuulivoima-jutusta ja muokkaa):

   ```yaml
   ---
   title: "..."                      # pääotsikko
   description: "..."                # ≤ 160 merkkiä, näkyy listauksessa ja hakukoneissa
   date: vvvv-kk-pp
   categories: [...]
   image: kuvat/nostokuva.png        # listaus
   open-graph:
     title: "..."                    # ≤ 70 merkkiä ilman sivuston nimeä
     image: kuvat/jakokuva.png
     image-alt: "..."
   twitter-card:
     title: "..."
     image: kuvat/jakokuva.png
   draft: true
   jupyter: python3
   ---
   ```

2. Osiot: aihe ja tulokset omalla äänellä, sitten aina *Mitä tämä ei kerro*, *Miten laskin* (menetelmä, koodi ja
   toistokomennot) ja *Lähteet*. Erottele viralliset päätökset ja omat tulkinnat.
3. Luvut tekstiin vain `tulokset.json`:sta. Koodisolut lukevat sen, eivätkä ne aja analyysia.
4. Jokaisella kuvalla `fig-alt`.
5. Esikatselu: `pixi run esikatselu-luonnos` (portti 4200). Luonnos näkyy etusivulla ja omassa osoitteessaan.
   Tavallinen `pixi run esikatselu` näyttää sivuston kuten julkaistuna, eli ilman luonnoksia.
6. Visuaalinen editori: hiiren oikea `index.qmd`:n päällä → *Edit in Visual Mode* (Ctrl+Shift+F4), takaisin
   *Edit in Source Mode*. Toimii Chromessa ja Edgessä. Oikoluku on pois päältä, koska suomen sanakirjaa ei ole (#12).

## 5. Luonnos mainiin (valinnainen)

Keskeneräisen jutun voi yhdistää mainiin, jotta haara ei vanhene: PR, jossa `Closes #N` vasta julkaisussa
(välissä `Refs #N`), handover päivitettynä. CI:n on oltava vihreä. Luonnos näkyy GitHubissa (ks. yllä).

## 6. Julkaise

1. Tarkista ennen julkaisua: luvut täsmäävät `tulokset.json`:iin, linkit toimivat, lähteet ja lisenssit ovat mukana,
   `description` ja otsikot mahtuvat rajoihin, ja jutussa ei ole henkilötietoja.
2. Poista `draft: true` ja päivitä `date` julkaisupäiväksi. Jos kansion nimen päivä muuttuu, nimeä kansio ja korjaa
   `asetukset.yaml`:n `julkaisu:`.
3. Renderöi paikallisesti: `pixi run renderoi`. Tämä päivittää `_freeze/`-kansion, joten commitoi se juttua mukana.
   Julkaisutyönkulku ei aja Pythonia, joten ilman `_freeze/`:a koodisolujen tulosteet puuttuvat sivulta.
4. Päivitä README:n *Jutut*-taulukko (tila: julkaistu) ja `docs/handover.md`.
5. PR, jossa `Closes #N`. Kun CI on vihreä, yhdistä. *Julkaisu* rakentaa sivuston ja vie sen GitHub Pagesiin muutamassa
   minuutissa (*Actions → Julkaisu*).

## 7. Julkaisun jälkeen

1. Avaa juttu osoitteessa `https://markusvalo.github.io/karttajutut/posts/<kansio>/` ja tarkista kuvat ja taulukot.
2. LinkedIn-postaus: liitä jutun osoite tunnisteella
   `https://markusvalo.github.io/karttajutut/posts/<kansio>/?utm_campaign=<aihe>&utm_source=linkedin`, jotta postauksen
   lukijat näkyvät GoatCounterissa kohdassa *Campaigns* (LinkedInin sovellus ei aina välitä viittaajaa). Tällöin linkkikortti (otsikko ja `jakokuva.png`) tulee metatiedoista. Kortti
   säilyy, vaikka osoitteen poistaa tekstistä, joten tilalle voi kirjoittaa saatteen. LinkedIn-artikkelia ei tehdä:
   teksti on vain sivustolla (ylläpitäjän päätös 21.12.2026).
3. Jos kortti näyttää väärältä tai vanhalta: [LinkedIn Post Inspector](https://www.linkedin.com/post-inspector/) ja
   [Facebook Sharing Debugger](https://developers.facebook.com/tools/debug/), uusi haku (*Scrape Again*).
4. Omat käynnit pois luvuista: avaa sivusto kerran jokaisella selaimellasi osoitteessa
   `https://markusvalo.github.io/karttajutut/#toggle-goatcounter`.
5. Kirjaa handoveriin julkaisu (sivusto ja LinkedIn) omana committinaan.

## Jutun päivittäminen

Korjaukset tehdään omassa haarassaan ja PR:ssään. Jos luvut muuttuvat, aja `-laske` ja `-kuvat` uudelleen, renderöi ja
commitoi `_freeze/`. Lisää jutun loppuun päivitysmerkintä (päivä ja mitä muuttui), älä muuta lukuja huomaamatta.
