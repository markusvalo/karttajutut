# Handover: repon tilannekuva

> **Ehdoton sääntö (ks. `CLAUDE.md`, *Handover*):** jokainen agentti lukee tämän tiedoston muiden ohjeiden jälkeen
> ennen kuin tekee mitään, ja päivittää sen heti jokaisen muutoksen jälkeen ennen mitään muuta. Pysyvät säännöt ovat
> `CLAUDE.md`:ssä, historia Gitissä, issueissa ja PR:issä.

**Päivitetty:** 22.12.2026, rautalankaohje (#22) · **main:** CI ja Julkaisu vihreät

## Tila yhdellä silmäyksellä

- Repo `markusvalo/karttajutut` on julkinen GitHubissa, ja main on pushattu 21.12.2026. Sivusto on GitHub Pagesissa (*Julkaisu* onnistui 21.12.2026).
- Rakenne päätetty 21.12.2026 (ADR 0001): Quarto-blogi, Cookiecutter Data Science -datakäytäntö, paikka v0.3.3.
- Ensimmäinen juttu `posts/2026-12-21-tuulivoima-1250m` julkaistu 21.12.2026 (PR #15).
- Jutun vaiheet alusta julkaisuun: `ohje.qmd`, sivustolla `/ohje.html` (#22).

## Jutut

| Juttu | Tila | Seuraava askel |
|---|---|---|
| tuulivoima-1250m | Julkaistu sivustolla 21.12.2026 (PR #15, #16) | LinkedIn-postaus julkaistu ilman kampanjatunnistetta (ylläpitäjä vahvisti 22.12.2026). |

## Keskeneräinen työ

| Asia | Tila | Seuraava askel |
|---|---|---|
| Rautalankaohje `ohje.qmd` (#22) | PR avattu | Ylläpitäjä lukee ja yhdistää. |

## Odottaa ylläpitäjää

- Sivuston tarkistus selaimessa julkaisun jälkeen: juttu etusivulla ja kuvat näkyvät (agentti ei pääse github.io:hon).

## Ympäristö

- Kirjasto `paikka` tagilla v0.3.3 (paikkatieto-pohja), yhteinen koodi `src/karttajutut`.
- CI: linttaus ja testit (`ci.yml`), *Handover* (`handover.yml`), *Julkaisu* (`julkaisu.yml`, GitHub Pages).
- Claude Code: SessionStart-hook tuo tämän tiedoston kontekstiin.

## Viimeisimmät muutokset (uusin ensin, enintään 10)

- 22.12.2026: `ohje.qmd` (sivustolla `/ohje.html`, ei valikossa, haussa eikä hakukoneissa) korvaa `docs/julkaisuohje.md`:n (ylläpitäjän päätökset, #22). Elinkaari on taulukko, jossa on sarake Codespacesille, GitHubille, kehityskoneelle, Claudelle ja muulle selaimelle.
- 22.12.2026: havainto (testattu): `pixi run renderoi` ilman polkua ei päivitä muutettua tekstiä, kun `_freeze/` on olemassa. Oikea komento on `pixi run renderoi posts/<kansio>/index.qmd`. CLAUDE.md, README ja ohje korjattu.
- 22.12.2026: PR #21 yhdistetty.
- 22.12.2026: PR #20 yhdistetty, *Julkaisu* vihreä: GoatCounter-laskuri julkaistulla sivustolla, tunnus `karttajutut` luotu. Laskenta ja kampanjatunniste toimivat oikealla käynnillä (ylläpitäjä testasi). Tuulivoimajutun LinkedIn-postaus julkaistu ennen laskuria, joten tunniste otetaan käyttöön seuraavasta jutusta.
- 22.12.2026: ylläpitäjän päätös: kävijäanalytiikka GoatCounterilla (`analytiikka.html`, ADR 0002, *Tietoa*, julkaisuohje) (#19); README:n tuulivoima-jutun tila korjattu julkaistuksi.
- 21.12.2026: PR #18 yhdistetty, #17 suljettu.
- 21.12.2026: ylläpitäjän päätös: LinkedIn-artikkelia ei tehdä, vaan LinkedIn-postaus linkillä sivustolle; CLAUDE.md, julkaisuohje ja README päivitetty (#17).
- 21.12.2026: ylläpitäjän päätökset (#17): Pirkanmaan vaihemaakuntakaavan tila jätetään jutussa nykyiselleen, eikä sen lainvoimaisuuteen oteta kantaa; EV 247/2026 vp mainitaan tekstinä ilman linkkiä. Lakiviittausten koodimuotoilu on tarkoituksellinen.
- 21.12.2026: PR #15 yhdistetty, #16 suljettu: tuulivoima-1250m julkaistu, *Julkaisu* vihreä. Commitoitu `_freeze/` oli vanhentunut (renderöitävä aina tekstimuutoksen jälkeen).
- 21.12.2026: tuulivoima-1250m: ylläpitäjä kirjoitti tekstin ja poisti `draft`-rivin (PR #15, #16); otsikko *Mitä tämä ei kerro* palautettu (pakollinen osio, testi).

## Tiedossa olevat riskit ja huomiot

- Vanhentunut `_freeze/` ei kaada CI:tä: sivusto julkaisee silloin vanhan tekstin. Testi puuttuu (idea).
- Repo on julkinen: ei henkilötietoja, salaisuuksia eikä API-avaimia vaativia lähteitä.
- Luonnokset (`draft: true`) ovat julkisia GitHubissa, ja niiden `kuvat/` ja `tulokset.json` ovat sivustolla suorilla osoitteilla (sivu itse on tyhjä, `draft-mode: gone`). Hyväksytty 21.12.2026; vaihtoehto myöhemmin yksityinen luonnosrepo.
- Mainissa ei ole haarasuojausta eikä rulesettejä. Issue-pohjien labelit (esim. `tehtävä`) ja milestonet puuttuvat repolta.
- Ryhdin rakennusdata päivittyy jatkuvasti: uusinta-ajo voi muuttaa lukuja hieman. Jutun luvut ovat `tulokset.json`:ssa.
- Idea paikkatieto-pohjaan: `karttajutut.virtahaku` (suurten OGC API -pistelähteiden virtahaku) kirjastoon.
