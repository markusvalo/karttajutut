# Handover: repon tilannekuva

> **Ehdoton sääntö (ks. `CLAUDE.md`, *Handover*):** jokainen agentti lukee tämän tiedoston muiden ohjeiden jälkeen
> ennen kuin tekee mitään, ja päivittää sen heti jokaisen muutoksen jälkeen ennen mitään muuta. Pysyvät säännöt ovat
> `CLAUDE.md`:ssä, historia Gitissä, issueissa ja PR:issä.

**Päivitetty:** 21.12.2026, Codespacesin Quarto-laajennuksen korjaus (#9) · **main:** CI ja Julkaisu vihreät

## Tila yhdellä silmäyksellä

- Repo `markusvalo/karttajutut` on julkinen GitHubissa, ja main on pushattu 21.12.2026. Sivusto on GitHub Pagesissa (*Julkaisu* onnistui 21.12.2026).
- Rakenne päätetty 21.12.2026 (ADR 0001): Quarto-blogi, Cookiecutter Data Science -datakäytäntö, paikka v0.3.3.
- Ensimmäinen juttu: `posts/2026-12-21-tuulivoima-1250m` (luonnos, `draft: true`).
- Jutun vaiheet alusta julkaisuun: `docs/julkaisuohje.md` (#3).

## Jutut

| Juttu | Tila | Seuraava askel |
|---|---|---|
| tuulivoima-1250m | Analyysi, kuvat ja tulokset valmiit; teksti on runko | Ylläpitäjä kirjoittaa tekstin, poistaa `draft: true`, renderöi ja commitoi `_freeze/`. |

## Keskeneräinen työ

| Asia | Tila | Seuraava askel |
|---|---|---|
| Codespaces ja Quarto-laajennus (#9) | Korjaus PR #10:ssä, testattu codespacessa 21.12.2026: visuaalinen editori aukeaa | Ylläpitäjä: PR #10:n yhdistäminen. |

## Odottaa ylläpitäjää

- Sivuston tarkistus selaimessa: etusivu ilman luonnosta ja luonnoksen osoite tyhjänä (agentti ei pääse github.io:hon).
- Pirkanmaan vaihemaakuntakaava *Elonkirjo ja energia*: lainvoimaisuus tarkistettava (valitettu; voimaan 16.6.2025).
- EV 247/2026 vp -linkin toimivuus jutun lähteissä.
- Julkaisun jälkeen somekortin tarkistus: LinkedIn Post Inspector ja Facebook Sharing Debugger.

## Ympäristö

- Kirjasto `paikka` tagilla v0.3.3 (paikkatieto-pohja), yhteinen koodi `src/karttajutut`.
- CI: linttaus ja testit (`ci.yml`), *Handover* (`handover.yml`), *Julkaisu* (`julkaisu.yml`, GitHub Pages).
- Claude Code: SessionStart-hook tuo tämän tiedoston kontekstiin.

## Viimeisimmät muutokset (uusin ensin, enintään 10)

- 21.12.2026: Codespaces: Quarto-laajennus ei löytänyt pixin Quartoa (vaatii aktivoinnin), korjaus: `QUARTO_*`-muuttujat devcontainerin `remoteEnv`:iin (#9; `.bashrc`-hook ja käynnistysskripti eivät riittäneet, koska laajennus ajaa ympäristön `bin/quarto`:a suoraan); julkaisuohjeeseen visuaalinen editori. Testattu: editori aukeaa Rebuild Containerin jälkeen; Pythonin kielipalvelimen aikakatkaisuvaroitus jää (ei estä kirjoittamista).
- 21.12.2026: `pixi.lock` lisätty (#8), luotu Codespacesin `pixi install` -ajossa (linux-64, win-64, osx-arm64).
- 21.12.2026: Codespaces testattu: `pixi install` valmistui (ensimmäinen asennus useita minuutteja) ja esikatselu (`pixi run esikatselu`, portti 4200) aukesi.
- 21.12.2026: Dependabotin PR #1 (deploy-pages 4→5) yhdistetty; `julkaisu.yml`:n Actions-versiot ajan tasalla.
- 21.12.2026: Dependabotin PR #2 (upload-pages-artifact 3→5) yhdistetty; #1:n CI vihreä uusintaajossa. Korjattu aiempi kirjaus, jossa #1:n ja #2:n CI-tulokset olivat väärin päin.
- 21.12.2026: PR #4 (julkaisuohje) yhdistetty, #3 suljettu; GitHub Pages päällä ja *Julkaisu* vihreä ensimmäistä kertaa.
- 21.12.2026: julkaisuohje `docs/julkaisuohje.md` (#3). Ylläpitäjän päätös: luonnokset pysyvät tässä julkisessa repossa, näkyvyys hyväksytty; yksityistä luonnosrepoa ei tehdä nyt.
- 21.12.2026: ensimmäinen push GitHubiin (main `1c5b729`, kolme committia). Actionsissa CI vihreä; Julkaisu: rakennus onnistui, julkaisu kaatui odotetusti (Pages ei päällä, 404); Handover ajetaan vain PR:issä. Dependabot avasi PR:t #1 ja #2.
- 21.12.2026: repo luotu julkisena GitHubiin (tyhjä, push odottaa); koodin lisenssi MIT (ylläpitäjän päätös), tekstit ja kuvat CC BY 4.0.
- 21.12.2026: somekortit (jakokuva 1200×630, open-graph/twitter-card, canonical-url, og:locale fi_FI) ja Codespaces-asetukset; ylläpitäjän päätös: kirjoitus selaimessa Codespacesissa.
- 21.12.2026: luonnos luotu; tuulivoima-analyysi siirretty `analyysit/tuulivoima_1250m`:iin ja ajettu kokonaan.

## Tiedossa olevat riskit ja huomiot

- Repo on julkinen: ei henkilötietoja, salaisuuksia eikä API-avaimia vaativia lähteitä.
- Luonnokset (`draft: true`) ovat julkisia GitHubissa, ja niiden `kuvat/` ja `tulokset.json` ovat sivustolla suorilla osoitteilla (sivu itse on tyhjä, `draft-mode: gone`). Hyväksytty 21.12.2026; vaihtoehto myöhemmin yksityinen luonnosrepo.
- Mainissa ei ole haarasuojausta eikä rulesettejä. Issue-pohjien labelit (esim. `tehtävä`) ja milestonet puuttuvat repolta.
- Ryhdin rakennusdata päivittyy jatkuvasti: uusinta-ajo voi muuttaa lukuja hieman. Jutun luvut ovat `tulokset.json`:ssa.
- Idea paikkatieto-pohjaan: `karttajutut.virtahaku` (suurten OGC API -pistelähteiden virtahaku) kirjastoon.
