# ADR 0001: Yksi julkinen Quarto-repo kaikille jutuille

**Tila:** hyväksytty · **Päivämäärä:** 2026-12-21 · **Päättäjä:** ylläpitäjä

## Konteksti
Somejulkaisuja (LinkedIn-artikkelit) varten tehdään paikkatietoanalyyseja, joiden luvut halutaan toistettaviksi ja
menetelmä avoimeksi. Paikkatieto-pohja on tehty jatkuvasti päivittyville aineistotuotteille (pilvijulkaisu, jäädytys,
QGIS-katalogi, releaset), mikä on raskas yksittäisille jutuille. Oma repo jokaiselle jutulle (LA Timesin
[datadesk](https://github.com/datadesk/notebooks)-malli) hajauttaisi koodin ja nimet.

## Päätös
- **Yksi julkinen repo `markusvalo/karttajutut`**, sivusto GitHub Pagesissa (markusvalo.github.io/karttajutut).
  Julkisuus on ylläpitäjän erillinen päätös (oletus on yksityinen); repoon ei tule henkilötietoja eikä salaisuuksia.
- **Runko: Quarton blogi** (`posts/<päivä>-<aihe>/index.qmd`, listaus ja RSS, `freeze`). Sivusto on juttujen pysyvä
  koti, johon LinkedIn ja Medium viittaavat.
- **Datakäytäntö: Cookiecutter Data Science v2** (`data/raw → interim → processed`, data ei Gitiin).
- **Paikkatieto-pohjasta:** kirjasto `paikka` tagilla (CRS, lähderekisteri, merkistö, tarkistukset), pixi, CLAUDE.md ja
  handover, testit ilman verkkoa, CI. Ei pilvijulkaisua, jäädytystä, QGIS-katalogia eikä releaseja.
- **Koodi:** jutun analyysi `analyysit/<aihe>/` (moduulit `hae`, `laske`, `kuvat`), yhteinen koodi `src/karttajutut/`.

## Hylätyt vaihtoehdot
- **Paikkatieto-pohja sellaisenaan:** paljon käyttämätöntä rakennetta, joka hämmentää julkisen repon lukijaa.
- **Repo jokaiselle jutulle:** hajauttaa yhteisen koodin ja lähderekisterin.
- **showyourwork:** LaTeX-tiedeartikkeleille, liian raskas.

## Seuraukset
- Uusi juttu = uusi `posts/`-kansio ja `analyysit/`-alipaketti sekä pixi-tehtävät.
- Juttujen tulosteet (`_freeze/`) ja kuvat ovat Gitissä; julkaisutyönkulku ei aja analyysia.
- Jos rakenne vakiintuu, siitä voidaan tehdä toinen template (idea paikkatieto-pohjaan).
