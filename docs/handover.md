# Handover: repon tilannekuva

> **Ehdoton sääntö (ks. `CLAUDE.md`, *Handover*):** jokainen agentti lukee tämän tiedoston muiden ohjeiden jälkeen
> ennen kuin tekee mitään, ja päivittää sen heti jokaisen muutoksen jälkeen ennen mitään muuta. Pysyvät säännöt ovat
> `CLAUDE.md`:ssä, historia Gitissä, issueissa ja PR:issä.

**Päivitetty:** 22.12.2026, kävijäanalytiikka (#19) · **main:** CI ja Julkaisu vihreät

## Tila yhdellä silmäyksellä

- Repo `markusvalo/karttajutut` on julkinen GitHubissa, ja main on pushattu 21.12.2026. Sivusto on GitHub Pagesissa (*Julkaisu* onnistui 21.12.2026).
- Rakenne päätetty 21.12.2026 (ADR 0001): Quarto-blogi, Cookiecutter Data Science -datakäytäntö, paikka v0.3.3.
- Ensimmäinen juttu `posts/2026-12-21-tuulivoima-1250m` julkaistu 21.12.2026 (PR #15).
- Jutun vaiheet alusta julkaisuun: `docs/julkaisuohje.md` (#3).

## Jutut

| Juttu | Tila | Seuraava askel |
|---|---|---|
| tuulivoima-1250m | Julkaistu sivustolla 21.12.2026 (PR #15, #16) | Ylläpitäjä: LinkedIn-postaus (linkkikortti toimii, tarkistettu postauksen luonnoksessa). |

## Keskeneräinen työ

| Asia | Tila | Seuraava askel |
|---|---|---|
| Kävijäanalytiikka (#19) | GoatCounter toteutettu PR:ssä #20, ADR 0002 hyväksytty, tunnus luotu | Yhdistäminen, sitten tarkistus oikealla käynnillä |

## Odottaa ylläpitäjää

- Lupa yhdistää PR #20 (kävijäanalytiikka, #19). GoatCounter-tunnus `karttajutut` luotu 22.12.2026. Yhdistämisen jälkeen: avaa sivusto ja tarkista, että käynti näkyy osoitteessa https://karttajutut.goatcounter.com.
- Sivuston tarkistus selaimessa julkaisun jälkeen: juttu etusivulla ja kuvat näkyvät (agentti ei pääse github.io:hon).

## Ympäristö

- Kirjasto `paikka` tagilla v0.3.3 (paikkatieto-pohja), yhteinen koodi `src/karttajutut`.
- CI: linttaus ja testit (`ci.yml`), *Handover* (`handover.yml`), *Julkaisu* (`julkaisu.yml`, GitHub Pages).
- Claude Code: SessionStart-hook tuo tämän tiedoston kontekstiin.

## Viimeisimmät muutokset (uusin ensin, enintään 10)

- 22.12.2026: ylläpitäjän päätös: kävijäanalytiikka GoatCounterilla (`analytiikka.html`, ADR 0002, *Tietoa*, julkaisuohje) (#19); README:n tuulivoima-jutun tila korjattu julkaistuksi.
- 21.12.2026: PR #18 yhdistetty, #17 suljettu.
- 21.12.2026: ylläpitäjän päätös: LinkedIn-artikkelia ei tehdä, vaan LinkedIn-postaus linkillä sivustolle; CLAUDE.md, julkaisuohje ja README päivitetty (#17).
- 21.12.2026: ylläpitäjän päätökset (#17): Pirkanmaan vaihemaakuntakaavan tila jätetään jutussa nykyiselleen, eikä sen lainvoimaisuuteen oteta kantaa; EV 247/2026 vp mainitaan tekstinä ilman linkkiä. Lakiviittausten koodimuotoilu on tarkoituksellinen.
- 21.12.2026: PR #15 yhdistetty, #16 suljettu: tuulivoima-1250m julkaistu, *Julkaisu* vihreä. Commitoitu `_freeze/` oli vanhentunut (renderöitävä aina tekstimuutoksen jälkeen).
- 21.12.2026: tuulivoima-1250m: ylläpitäjä kirjoitti tekstin ja poisti `draft`-rivin (PR #15, #16); otsikko *Mitä tämä ei kerro* palautettu (pakollinen osio, testi).
- 21.12.2026: PR #14 yhdistetty, #13 suljettu.
- 21.12.2026: `pixi run esikatselu` ei näyttänyt luonnosta (Quarton oletus `draft-mode: gone` koskee myös esikatselua). Lisätty profiili `_quarto-luonnos.yml` ja tehtävä `esikatselu-luonnos`; julkaisuohje, README ja CLAUDE.md korjattu (#13). Testattu: luonnoksen sivu tyhjä ilman profiilia, sisältö profiililla.
- 21.12.2026: PR #11 yhdistetty, #12 suljettu.
- 21.12.2026: Quarto-editorin oikoluku pois devcontainerissa (`quarto.visualEditor.spelling: false`), koska sanakirjoissa ei ole suomea; ylläpitäjän päätös (#12, PR #11). Visuaalinen editori toimii myös Edgessä.

## Tiedossa olevat riskit ja huomiot

- Repo on julkinen: ei henkilötietoja, salaisuuksia eikä API-avaimia vaativia lähteitä.
- Luonnokset (`draft: true`) ovat julkisia GitHubissa, ja niiden `kuvat/` ja `tulokset.json` ovat sivustolla suorilla osoitteilla (sivu itse on tyhjä, `draft-mode: gone`). Hyväksytty 21.12.2026; vaihtoehto myöhemmin yksityinen luonnosrepo.
- Mainissa ei ole haarasuojausta eikä rulesettejä. Issue-pohjien labelit (esim. `tehtävä`) ja milestonet puuttuvat repolta.
- Ryhdin rakennusdata päivittyy jatkuvasti: uusinta-ajo voi muuttaa lukuja hieman. Jutun luvut ovat `tulokset.json`:ssa.
- Idea paikkatieto-pohjaan: `karttajutut.virtahaku` (suurten OGC API -pistelähteiden virtahaku) kirjastoon.
