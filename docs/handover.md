# Handover: repon tilannekuva

> **Ehdoton sääntö (ks. `CLAUDE.md`, *Handover*):** jokainen agentti lukee tämän tiedoston muiden ohjeiden jälkeen
> ennen kuin tekee mitään, ja päivittää sen heti jokaisen muutoksen jälkeen ennen mitään muuta. Pysyvät säännöt ovat
> `CLAUDE.md`:ssä, historia Gitissä, issueissa ja PR:issä.

**Päivitetty:** 21.12.2026, lisenssi MIT ja repon luonti GitHubiin · **main:** ei vielä GitHubissa (push odottaa)

## Tila yhdellä silmäyksellä

- Repo `markusvalo/karttajutut` on luotu julkisena GitHubiin 21.12.2026, mutta se on tyhjä: commitit odottavat pushia.
- Rakenne päätetty 21.12.2026 (ADR 0001): Quarto-blogi, Cookiecutter Data Science -datakäytäntö, paikka v0.3.3.
- Ensimmäinen juttu: `posts/2026-12-21-tuulivoima-1250m` (luonnos, `draft: true`).

## Jutut

| Juttu | Tila | Seuraava askel |
|---|---|---|
| tuulivoima-1250m | Analyysi, kuvat ja tulokset valmiit; teksti on runko | Ylläpitäjä kirjoittaa tekstin, poistaa `draft: true`, renderöi ja commitoi `_freeze/`. |

## Keskeneräinen työ

| Asia | Tila | Seuraava askel |
|---|---|---|
| `pixi.lock` | Puuttuu | `pixi install` ja lukon commit. |
| GitHub Pages | Ei käytössä | Repon luonnin jälkeen: *Settings → Pages → Source: GitHub Actions*. |
| Codespaces | `.devcontainer/` valmis, ei testattu GitHubissa | Repon luonnin jälkeen: avaa codespace, aja `pixi run esikatselu`. |
| Actions-versiot `julkaisu.yml` | quarto-actions/setup@v2, upload-pages-artifact@v3, deploy-pages@v4 | Tarkista uusimmat; Dependabot päivittää kuukausittain. |

## Odottaa ylläpitäjää

- Ensimmäinen push (`git push -u origin main`). Ajastetun ajon git-välityspalvelin ei saanut tunnuksia uudelle repolle.
- GitHub Pages päälle: *Settings → Pages → Source: GitHub Actions*, sitten *Actions → Julkaisu → Run workflow*.
- Pirkanmaan vaihemaakuntakaava *Elonkirjo ja energia*: lainvoimaisuus tarkistettava (valitettu; voimaan 16.6.2025).
- EV 247/2026 vp -linkin toimivuus jutun lähteissä.
- Julkaisun jälkeen somekortin tarkistus: LinkedIn Post Inspector ja Facebook Sharing Debugger.

## Ympäristö

- Kirjasto `paikka` tagilla v0.3.3 (paikkatieto-pohja), yhteinen koodi `src/karttajutut`.
- CI: linttaus ja testit (`ci.yml`), *Handover* (`handover.yml`), *Julkaisu* (`julkaisu.yml`, GitHub Pages).
- Claude Code: SessionStart-hook tuo tämän tiedoston kontekstiin.

## Viimeisimmät muutokset (uusin ensin, enintään 10)

- 21.12.2026: repo luotu julkisena GitHubiin (tyhjä, push odottaa); koodin lisenssi MIT (ylläpitäjän päätös), tekstit ja kuvat CC BY 4.0.
- 21.12.2026: somekortit (jakokuva 1200×630, open-graph/twitter-card, canonical-url, og:locale fi_FI) ja Codespaces-asetukset; ylläpitäjän päätös: kirjoitus selaimessa Codespacesissa.
- 21.12.2026: luonnos luotu; tuulivoima-analyysi siirretty `analyysit/tuulivoima_1250m`:iin ja ajettu kokonaan.

## Tiedossa olevat riskit ja huomiot

- Repo on julkinen: ei henkilötietoja, salaisuuksia eikä API-avaimia vaativia lähteitä.
- Ryhdin rakennusdata päivittyy jatkuvasti: uusinta-ajo voi muuttaa lukuja hieman. Jutun luvut ovat `tulokset.json`:ssa.
- Idea paikkatieto-pohjaan: `karttajutut.virtahaku` (suurten OGC API -pistelähteiden virtahaku) kirjastoon.
