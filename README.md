# Karttajutut

Karttoja ja avoimen paikkatiedon analyyseja maankäytöstä, kiinteistöistä ja liikkumisesta. Jokainen juttu on
toistettava: luvut ja kuvat syntyvät tämän repon koodista julkisista aineistoista.
Sivusto: **https://markusvalo.github.io/karttajutut**

Repo käyttää [paikkatieto-pohjan](https://github.com/markusvalo/paikkatieto-pohja) kirjastoa `paikka` tagilla `v0.3.3`.
Rakenne ja perustelut: [ADR 0001](docs/adr/0001-rakenne.md). Analyysi-CRS: ETRS-TM35FIN (EPSG:3067), ellei jutussa
toisin kerrota.

## Jutut

| Päivä | Juttu | Analyysi | Tila |
|---|---|---|---|
| 2026-12-26 | [Kahviosuuskunnasta pikaruokalaan: 12 756 kilometriä maapallon läpi](posts/2026-12-26-antipodit/index.qmd) | [`analyysit/antipodit`](analyysit/antipodit) | luonnos |
| 2026-12-24 | [Vantaanjoki virtasi ennen Mätäjoen laaksossa](posts/2026-12-24-vantaanjoki-vanha-uoma/index.qmd) | [`analyysit/vantaanjoki`](analyysit/vantaanjoki) | luonnos |
| 2026-12-21 | [7 vai 3 prosenttia? Tuulivoiman uusi etäisyyssääntö ja kysymys mökeistä](posts/2026-12-21-tuulivoima-1250m/index.qmd) | [`analyysit/tuulivoima_1250m`](analyysit/tuulivoima_1250m) | julkaistu |

## Haluan…

| Haluan… | Näin |
|---|---|
| toistaa jutun luvut | `pixi install` ja jutun tehtävät, esim. `pixi run tuulivoima-hae`, `-laske`, `-kuvat` |
| kirjoittaa juttua selaimessa | *Code → Codespaces → Create codespace on main*; avautuu VS Code, jossa pixi ja Quarto. Esikatselu: `pixi run esikatselu-luonnos` (portti 4200 aukeaa automaattisesti, luonnokset näkyvät) |
| korjata julkaistua tekstiä | ohjeen osa F. Pelkkä muokkaus GitHubissa tai github.devissä ei riitä: sivusto näyttää `_freeze/`-kansion tekstin, kunnes juttu renderöidään |
| esikatsella sivustoa | `pixi run esikatselu` (kuten julkaistuna) tai `pixi run esikatselu-luonnos` (myös luonnokset) |
| tarkistaa somekortin | näkyy LinkedIn-postauksen luonnoksessa; tarvittaessa [LinkedIn Post Inspector](https://www.linkedin.com/post-inspector/) ja [Facebook Sharing Debugger](https://developers.facebook.com/tools/debug/) |
| aloittaa uuden jutun tai julkaista sen | [ohje](https://markusvalo.github.io/karttajutut/ohje.html) ([lähde](ohje.qmd)): jutun elinkaari taulukkona issuesta LinkedIniin |
| lisätä lähteen | `config/lahteet.yaml` lisensseineen, tarkistus `pixi run python -m paikka kokoelmat <lähde>` |
| katsoa kävijämäärät | https://karttajutut.goatcounter.com (GoatCounter, [ADR 0002](docs/adr/0002-kavijaanalytiikka.md)) |
| tietää, mistä luku on peräisin | jutun *Miten laskin* ja *Lähteet* sekä `tulokset.json` jutun kansiossa |

## Rakenne

```
posts/<päivä>-<aihe>/   index.qmd, kuvat/, tulokset.json     jutun teksti (Quarto-blogi)
analyysit/<aihe>/       asetukset.yaml, hae.py, laske.py, kuvat.py
src/karttajutut/        yhteinen koodi (virtahaku, rasteri, kartta)
config/lahteet.yaml     yhteinen lähderekisteri (paikka.lahteet)
data/raw|interim|processed/<aihe>/   aineistot, ei Gitissä (Cookiecutter Data Science)
_freeze/                juttujen jäädytetyt tulosteet, Gitissä
```

Raskas laskenta ajetaan pixi-tehtävinä, ei renderöinnin aikana. Jutun koodisolut lukevat vain `tulokset.json`:n, ja
`freeze` tallentaa niiden tulosteet, joten julkaisutyönkulku ei aja Pythonia.

## Ajot

| Työnkulku | Käynnistyy | Tekee |
|---|---|---|
| *CI* | push ja PR | linttaus ja testit (ei verkkoa) |
| *Handover* | PR | tarkistaa, että `docs/handover.md` on päivitetty |
| *Julkaisu* | push mainiin, käsin | `quarto render` ja GitHub Pages |

## Lisenssit ja attribuutio

Teksti ja kuvat: CC BY 4.0. Koodi: [MIT](LICENSE). Aineistot: lähteiden lisenssit
`config/lahteet.yaml`:ssa ja jokaisen jutun *Lähteet*-osiossa; jokaisessa kuvassa on lähde- ja lisenssiattribuutio.
