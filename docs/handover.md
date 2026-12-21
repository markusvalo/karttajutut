# Handover: repon tilannekuva

> **Ehdoton sääntö (ks. `CLAUDE.md`, *Handover*):** jokainen agentti lukee tämän tiedoston muiden ohjeiden jälkeen
> ennen kuin tekee mitään, ja päivittää sen heti jokaisen muutoksen jälkeen ennen mitään muuta. Pysyvät säännöt ovat
> `CLAUDE.md`:ssä, historia Gitissä, issueissa ja PR:issä.

**Päivitetty:** 21.12.2026, tuulivoima-1250m julkaistaan (#16, PR #15) · **main:** CI ja Julkaisu vihreät

## Tila yhdellä silmäyksellä

- Repo `markusvalo/karttajutut` on julkinen GitHubissa, ja main on pushattu 21.12.2026. Sivusto on GitHub Pagesissa (*Julkaisu* onnistui 21.12.2026).
- Rakenne päätetty 21.12.2026 (ADR 0001): Quarto-blogi, Cookiecutter Data Science -datakäytäntö, paikka v0.3.3.
- Ensimmäinen juttu: `posts/2026-12-21-tuulivoima-1250m`, teksti valmis ja `draft` poistettu (PR #15); julkaistaan, kun PR yhdistetään.
- Jutun vaiheet alusta julkaisuun: `docs/julkaisuohje.md` (#3).

## Jutut

| Juttu | Tila | Seuraava askel |
|---|---|---|
| tuulivoima-1250m | Teksti valmis, `draft` poistettu, `_freeze/` päivitetty (PR #15, #16) | PR #15 yhdistetään, *Julkaisu* ajaa sivuston; sitten somekortin tarkistus ja LinkedIn-artikkeli. |

## Keskeneräinen työ

| Asia | Tila | Seuraava askel |
|---|---|---|

## Odottaa ylläpitäjää

- Sivuston tarkistus selaimessa julkaisun jälkeen: juttu etusivulla ja kuvat näkyvät (agentti ei pääse github.io:hon).
- Pirkanmaan vaihemaakuntakaava *Elonkirjo ja energia*: lainvoimaisuus tarkistettava (valitettu; voimaan 16.6.2025).
- EV 247/2026 vp -linkin toimivuus jutun lähteissä.
- Julkaisun jälkeen somekortin tarkistus: LinkedIn Post Inspector ja Facebook Sharing Debugger.

## Ympäristö

- Kirjasto `paikka` tagilla v0.3.3 (paikkatieto-pohja), yhteinen koodi `src/karttajutut`.
- CI: linttaus ja testit (`ci.yml`), *Handover* (`handover.yml`), *Julkaisu* (`julkaisu.yml`, GitHub Pages).
- Claude Code: SessionStart-hook tuo tämän tiedoston kontekstiin.

## Viimeisimmät muutokset (uusin ensin, enintään 10)

- 21.12.2026: tuulivoima-1250m: ylläpitäjä kirjoitti tekstin ja poisti `draft`-rivin (PR #15, #16); otsikko *Mitä tämä ei kerro* palautettu (pakollinen osio, testi).
- 21.12.2026: PR #14 yhdistetty, #13 suljettu.
- 21.12.2026: `pixi run esikatselu` ei näyttänyt luonnosta (Quarton oletus `draft-mode: gone` koskee myös esikatselua). Lisätty profiili `_quarto-luonnos.yml` ja tehtävä `esikatselu-luonnos`; julkaisuohje, README ja CLAUDE.md korjattu (#13). Testattu: luonnoksen sivu tyhjä ilman profiilia, sisältö profiililla.
- 21.12.2026: PR #11 yhdistetty, #12 suljettu.
- 21.12.2026: Quarto-editorin oikoluku pois devcontainerissa (`quarto.visualEditor.spelling: false`), koska sanakirjoissa ei ole suomea; ylläpitäjän päätös (#12, PR #11). Visuaalinen editori toimii myös Edgessä.
- 21.12.2026: PR #10 yhdistetty, #9 suljettu: visuaalinen editori toimii Codespacesissa.
- 21.12.2026: Codespaces: Quarto-laajennus ei löytänyt pixin Quartoa (vaatii aktivoinnin), korjaus: `QUARTO_*`-muuttujat devcontainerin `remoteEnv`:iin (#9; `.bashrc`-hook ja käynnistysskripti eivät riittäneet, koska laajennus ajaa ympäristön `bin/quarto`:a suoraan); julkaisuohjeeseen visuaalinen editori. Testattu: editori aukeaa Rebuild Containerin jälkeen; Pythonin kielipalvelimen aikakatkaisuvaroitus jää (ei estä kirjoittamista).
- 21.12.2026: `pixi.lock` lisätty (#8), luotu Codespacesin `pixi install` -ajossa (linux-64, win-64, osx-arm64).
- 21.12.2026: Codespaces testattu: `pixi install` valmistui (ensimmäinen asennus useita minuutteja) ja esikatselu (`pixi run esikatselu`, portti 4200) aukesi.
- 21.12.2026: Dependabotin PR #1 (deploy-pages 4→5) yhdistetty; `julkaisu.yml`:n Actions-versiot ajan tasalla.

## Tiedossa olevat riskit ja huomiot

- Repo on julkinen: ei henkilötietoja, salaisuuksia eikä API-avaimia vaativia lähteitä.
- Luonnokset (`draft: true`) ovat julkisia GitHubissa, ja niiden `kuvat/` ja `tulokset.json` ovat sivustolla suorilla osoitteilla (sivu itse on tyhjä, `draft-mode: gone`). Hyväksytty 21.12.2026; vaihtoehto myöhemmin yksityinen luonnosrepo.
- Mainissa ei ole haarasuojausta eikä rulesettejä. Issue-pohjien labelit (esim. `tehtävä`) ja milestonet puuttuvat repolta.
- Ryhdin rakennusdata päivittyy jatkuvasti: uusinta-ajo voi muuttaa lukuja hieman. Jutun luvut ovat `tulokset.json`:ssa.
- Idea paikkatieto-pohjaan: `karttajutut.virtahaku` (suurten OGC API -pistelähteiden virtahaku) kirjastoon.
