# Handover: repon tilannekuva

> **Ehdoton sääntö (ks. `CLAUDE.md`, *Handover*):** jokainen agentti lukee tämän tiedoston muiden ohjeiden jälkeen
> ennen kuin tekee mitään, ja päivittää sen heti jokaisen muutoksen jälkeen ennen mitään muuta. Pysyvät säännöt ovat
> `CLAUDE.md`:ssä, historia Gitissä, issueissa ja PR:issä.

**Päivitetty:** 24.12.2026, vantaanjoki: profiilikuva selkeämmäksi (#24, PR #25) · **main:** CI ja Julkaisu vihreät

## Tila yhdellä silmäyksellä

- Repo `markusvalo/karttajutut` on julkinen GitHubissa, ja main on pushattu 21.12.2026. Sivusto on GitHub Pagesissa (*Julkaisu* onnistui 21.12.2026).
- Rakenne päätetty 21.12.2026 (ADR 0001): Quarto-blogi, Cookiecutter Data Science -datakäytäntö, paikka v0.3.3.
- Ensimmäinen juttu `posts/2026-12-21-tuulivoima-1250m` julkaistu 21.12.2026 (PR #15).
- Jutun vaiheet alusta julkaisuun: `ohje.qmd`, sivustolla `/ohje.html` (#22).

## Jutut

| Juttu | Tila | Seuraava askel |
|---|---|---|
| vantaanjoki-vanha-uoma | Luonnos valmis (`draft: true`), haara `juttu/vantaanjoki` (#24) | Ylläpitäjä tarkistaa tekstin ja päättää julkaisusta. |
| tuulivoima-1250m | Julkaistu sivustolla 21.12.2026 (PR #15, #16) | LinkedIn-postaus julkaistu ilman kampanjatunnistetta (ylläpitäjä vahvisti 22.12.2026). |

## Keskeneräinen työ

| Asia | Tila | Seuraava askel |
|---|---|---|
| #24 Juttu: Vantaanjoen vanha uoma | PR #25 haarasta `juttu/vantaanjoki` | Ylläpitäjän tarkistus ja yhdistäminen; julkaisu ohjeen osan D mukaan. |

## Odottaa ylläpitäjää

- Juttu vantaanjoki (#24): tekstin ja lähdeviitteiden tarkistus. Vahvistettavana merenpinnan tasot, joista kolme on
  omia arvioita.
- `ohje.qmd`: painikkeiden nimet tarkistamatta käytännössä; ylläpitäjä kertoo, jos jokin on eri.
- Sivuston tarkistus selaimessa julkaisun jälkeen: juttu etusivulla ja kuvat näkyvät (agentti ei pääse github.io:hon).

## Ympäristö

- Kirjasto `paikka` tagilla v0.3.3 (paikkatieto-pohja), yhteinen koodi `src/karttajutut`.
- CI: linttaus ja testit (`ci.yml`), *Handover* (`handover.yml`), *Julkaisu* (`julkaisu.yml`, GitHub Pages).
- Claude Code: SessionStart-hook tuo tämän tiedoston kontekstiin.

## Viimeisimmät muutokset (uusin ensin, enintään 10)

- 24.12.2026: ylläpitäjän päätös: vantaanjoki-jutun nosto- ja jakokuvassa molemmat uomat pehmeällä sinisellä, vanha läpikuultavampana.
  Profiilikuvassa samat värit, pehmennetyt viivat ja nimet *Nykyinen uoma* ja *Vanha uoma (Mätäjoki)*.
- 24.12.2026: vantaanjoki-juttuun `lahti.png` ylläpitäjän pyynnöstä: meri +18 m (4 500 v sitten) ilmakuvan 2021 päällä.
- 24.12.2026: ylläpitäjän päätös: vantaanjoki-jutun analyysi on EPSG:3067:ssä (korkeusmallin oma järjestelmä), ei GK25FIN:ssä.
- 24.12.2026: ylläpitäjän päätös: vantaanjoki-jutun nosto- ja jakokuva on ilmakuva 2021, jonka päällä ovat uomat (lähde
  `hel_ortoilmakuva_2021`, haku `vantaanjoki-hae`). Juttuun lisätty joen vanhan pinnan arvio Hämeenlinnanväylään verrattuna.
- 24.12.2026: juttu vantaanjoki luonnoksena (#24): `analyysit/vantaanjoki`, testit, lähde `mml_korkeusmalli_2m` (ladataan
  käsin lehdittäin, ei API-avainta) ja pixi-tehtävät `vantaanjoki-hae`, `-laske` ja `-kuvat`.
- 22.12.2026: PR #23 yhdistetty ylläpitäjän pyynnöstä, #22 suljettu.
- 22.12.2026: `tests/test_freeze.py` kaataa CI:n, jos julkaistun jutun `_freeze/` ei vastaa `index.qmd`:tä (ylläpitäjän päätös, #22). Luonnokset ohitetaan.
- 22.12.2026: `ohje.qmd` (sivustolla `/ohje.html`, ei valikossa, haussa eikä hakukoneissa) korvaa `docs/julkaisuohje.md`:n (ylläpitäjän päätökset, #22). Elinkaari on taulukko, jossa on sarake Codespacesille, GitHubille, kehityskoneelle, Claudelle ja muulle selaimelle.
- 22.12.2026: havainto (testattu): `pixi run renderoi` ilman polkua ei päivitä muutettua tekstiä, kun `_freeze/` on olemassa. Oikea komento on `pixi run renderoi posts/<kansio>/index.qmd`. CLAUDE.md, README ja ohje korjattu.
- 22.12.2026: PR #20 yhdistetty, *Julkaisu* vihreä: GoatCounter-laskuri julkaistulla sivustolla, tunnus `karttajutut` luotu. Laskenta ja kampanjatunniste toimivat oikealla käynnillä (ylläpitäjä testasi). Tuulivoimajutun LinkedIn-postaus julkaistu ennen laskuria, joten tunniste otetaan käyttöön seuraavasta jutusta.

## Tiedossa olevat riskit ja huomiot

- Repo on julkinen: ei henkilötietoja, salaisuuksia eikä API-avaimia vaativia lähteitä.
- Luonnokset (`draft: true`) ovat julkisia GitHubissa, ja niiden `kuvat/` ja `tulokset.json` ovat sivustolla suorilla osoitteilla (sivu itse on tyhjä, `draft-mode: gone`). Hyväksytty 21.12.2026; vaihtoehto myöhemmin yksityinen luonnosrepo.
- Mainissa ei ole haarasuojausta eikä rulesettejä. Issue-pohjien labelit (esim. `tehtävä`) ja milestonet puuttuvat repolta.
- Ryhdin rakennusdata päivittyy jatkuvasti: uusinta-ajo voi muuttaa lukuja hieman. Jutun luvut ovat `tulokset.json`:ssa.
- Idea paikkatieto-pohjaan: `karttajutut.virtahaku` (suurten OGC API -pistelähteiden virtahaku) kirjastoon.
