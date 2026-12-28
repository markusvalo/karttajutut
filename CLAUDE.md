# Ohjeet tekoälyagentille

Tämä repo on julkinen Quarto-sivusto (https://markusvalo.github.io/karttajutut), jossa jokainen juttu on toistettava
paikkatietoanalyysi. Ylläpitäjä on maanmittari. Jutut ovat suomeksi, ja niistä kerrotaan LinkedIn-postauksella, joka linkittää sivustolle (ei LinkedIn-artikkelia, ylläpitäjän
päätös 21.12.2026).
Rakenne on kuvattu ADR:ssä [0001](docs/adr/0001-rakenne.md).

## Handover: tilannekuva `docs/handover.md` (ehdoton sääntö, ei poikkeuksia)

1. **Lue ensin.** Kun olet lukenut nämä ohjeet, lue `docs/handover.md` kokonaan ennen mitään muuta toimea. Jos sen tieto
   on ristiriidassa repon, issueiden tai PR:ien kanssa, todellinen tila voittaa, ja korjaat tiedoston ensimmäisenä.
2. **Päivitä heti.** Kun teet muutoksen (alla), päivitä `docs/handover.md` heti sen jälkeen ennen seuraavaa toimea.
   Repon muutoksissa päivitys on samassa commitissa. Repon ulkopuoliset muutokset (PR yhdistetty, sivusto julkaistu,
   juttu julkaistu LinkedInissä) kirjataan omana committinaan.
3. **Mitä päivitetään:** *Päivitetty*-rivi, juttujen tila, keskeneräinen työ, ylläpitäjää odottavat asiat ja
   *Viimeisimmät muutokset* (uusin ensin, enintään 10). Lyhyesti ja tosiasioina. Ei salaisuuksia eikä henkilötietoja.
4. **Tekninen varmistus:** SessionStart-hook `.claude/hooks/handover.sh` ja työnkulku *Handover* (`handover.yml`),
   joka kaataa PR:n, joka ei muuta `docs/handover.md`:tä.
5. **Muutokset, joiden jälkeen päivitetään:** juttu aloitettu, luonnos valmis, julkaistu tai päivitetty;
   analyysin, yhteisen moduulin (`src/karttajutut`), `config/`-tiedoston, testien, CI:n, `pixi.toml`:n tai sivuston
   asetusten muutos; ADR:n tai agenttiohjeiden muutos; issue tai PR avattu, yhdistetty tai suljettu; ylläpitäjän päätös;
   ylläpitäjältä tarvitaan toimenpide; havaittu vika, este tai riski; työ jää kesken.

## Rakenne

| Polku | Sisältö | Gitissä |
|---|---|---|
| `posts/<vvvv-kk-pp>-<aihe>/index.qmd` | jutun teksti, `kuvat/`, `tulokset.json` | kyllä |
| `analyysit/<aihe>/` | jutun analyysi moduuleina (`hae`, `laske`, `kuvat`) ja `asetukset.yaml` | kyllä |
| `src/karttajutut/` | useamman jutun yhteinen koodi | kyllä |
| `config/lahteet.yaml` | kaikkien juttujen yhteinen lähderekisteri (`paikka.lahteet`) | kyllä |
| `data/raw → interim → processed/<aihe>/` | aineistot (Cookiecutter Data Science -käytäntö) | ei |
| `_freeze/` | juttujen koodisolujen tulosteet (Quarto freeze) | kyllä |

## Ehdottomat säännöt

1. **Koordinaattijärjestelmä on aina tiedossa.** Älä arvaa tai aseta CRS:ää ilman lähteen dokumentaatiota. Muunna vain
   `paikka.crs.muunna()`-funktiolla. Analyysi metrisessä järjestelmässä: TM35FIN (EPSG:3067) koko Suomi ja maakunnat,
   GK25FIN (EPSG:3879) pääkaupunkiseutu ja tonttitaso. Pinta-alat ja etäisyydet ei koskaan WGS84:ssä.
2. **Akselijärjestys** koodissa aina x=itä, y=pohjoinen.
3. **Merkistö** UTF-8 ja NFC, tekstitiedostot `encoding="utf-8"`. Mojibakea ei korjata hiljaa.
4. **Lähteet ja lisenssit:** jokainen lähde on `config/lahteet.yaml`:ssa lisenssin ja attribuution kanssa ennen käyttöä.
   Jokaisessa kuvassa on lähde, lisenssi, aineiston ajankohta ja koordinaattijärjestelmä. OpenStreetMap (ODbL): ilmoita aina.
5. **Henkilötiedot:** ei omistajatietoja, henkilöiden osoitteita eikä tarkkoja sijaintihistorioita. Repo on julkinen.
6. **Salaisuudet** vain ympäristömuuttujista. Ei API-avaimia vaativia lähteitä ilman ylläpitäjän päätöstä (lukija ei
   pysty toistamaan analyysia).
7. **Raakadataa ei muokata**, eikä data kuulu Gitiin. Juttuun commitoidaan vain kuvat ja pieni `tulokset.json`.

## Juttu

Vaiheet alusta julkaisuun: [ohje.qmd](ohje.qmd) (sivustolla `/ohje.html`, ei valikossa).

- Jokaisessa jutussa on osiot *Mitä tämä ei kerro* (varaukset) ja *Miten laskin* (menetelmä, koodi, toistokomennot)
  sekä *Lähteet*. Viralliset päätökset ja mielipiteet erotellaan.
- Raskas laskenta ajetaan pixi-tehtävinä (`pixi run <aihe>-hae`, `-laske`, `-kuvat`), ei renderöinnin aikana. Jutun
  koodisolut lukevat vain `tulokset.json`:n. `freeze: true` (posts/_metadata.yml), joten julkaisu ei aja Pythonia.
- Keskeneräinen juttu: `draft: true`. Luonnos on julkinen GitHubissa, ja sen kuvat ja `tulokset.json` ovat sivustolla
  suorilla osoitteilla (ylläpitäjän päätös 21.12.2026, ks. ohje.qmd). Luonnokseen ei kirjoiteta mitään, mikä ei saa
  olla julkista ennen julkaisua. Julkaisu: poista `draft`, renderöi (`pixi run renderoi posts/<kansio>/index.qmd`;
  pelkkä `renderoi` ei päivitä jäädytettyä tekstiä) ja commitoi myös `_freeze/`.
- Kuvat: `nostokuva.png` 1920×1080 (jutun alku ja listaus, isot luvut, vähän tekstiä), `jakokuva.png` 1200×630
  (linkkikortti LinkedInissä ja Facebookissa), muut leveys 1600 px. Jokaisella kuvalla `fig-alt`.
- Somekortti jutun alkuun: `image` (nostokuva, listaus), `open-graph` ja `twitter-card` (title ≤ 70 merkkiä ilman
  sivuston nimeä, image: jakokuva, image-alt) sekä `description` (≤ 160 merkkiä). Sivustotasolla `canonical-url` ja
  `og:locale fi_FI` (`_quarto.yml`). Kortti näkyy LinkedIn-postauksen luonnoksessa; jos se on väärä, tarkistus
  LinkedInin Post Inspectorilla ja Facebookin Sharing Debuggerilla.
- Skriptit ajetaan repon juuresta moduuleina (`python -m analyysit.<aihe>.<vaihe>`).
- Jokainen uusi analyysi saa testin. Testit eivät käytä verkkoa.
- Yhteinen koodi `src/karttajutut`:iin vasta, kun toinen juttu tarvitsee sitä. Yleishyödyllinen ratkaisu viedään
  paikkatieto-pohjaan issuena ja otetaan käyttöön tagin vaihdolla.

## Mobiili ensin (ylläpitäjän päätös 28.12.2026)

Yli 80 % kävijöistä lukee puhelimella, joten puhelin on ensisijainen näyttö jutuissa, kuvissa ja sivuston ulkoasussa.

- Suunnittele ja tarkista ensin 390 px:n leveydellä, vasta sitten leveällä näytöllä. Kerro PR:ssä, millä leveyksillä
  tarkistit.
- Sivu ei vieri sivusuunnassa, ja kaikki olennainen sisältö näkyy myös ilman sivupalkkia.
- Uusien juttujen kuvien olennaiset tekstit ovat luettavissa puhelimella ilman zoomausta (mitoitus: ohje.qmd, *Kuvat*).
  Ennen 28.12.2026 julkaistujen juttujen kuvia ei muuteta (ylläpitäjän päätös).

## Kartografia

- Värisokeille sopivat paletit (`karttajutut.kartta`), ei punainen–vihreä-vastakkainasettelua.
- Jokaisessa kartassa lähde- ja lisenssiattribuutio, mittakaava ja tarvittaessa pohjoisnuoli.
- Luokittelu perustellaan. Teemakartoissa normalisoi (osuus, per km², per asukas).
- Tekstit suomeksi, desimaalierotin pilkku, tuhaterotin välilyönti (1 234,5).

## Työnkulku

- Ympäristö `pixi install`, testit `pixi run test`, linttaus `pixi run lint`, esikatselu `pixi run esikatselu` (luonnokset: `esikatselu-luonnos`)
  (portti 4200).
- Editori: GitHub Codespaces (`.devcontainer/`: pixi ja Quarto-laajennus) kirjoittamiseen ja jutun korjauksiin
  (github.dev ei riitä, koska juttu on renderöitävä), raskaat haut ylläpitäjän kehityskoneella.
- Jokainen muutos omaan haaraansa ja PR:ään, jossa `Closes #N`. Commitit Conventional Commits -muodossa
  (`feat(tuulivoima): …`), rungossa *miksi*.
- Sivusto julkaistaan GitHub Pagesiin työnkululla *Julkaisu* (`julkaisu.yml`) mainiin yhdistämisen jälkeen.

## Kun et ole varma

Kysy ennen kuin valitset koordinaattijärjestelmää, yhdistät eri lisenssien aineistoja, julkaiset jutun tai lisäät
mitään, mikä saattaa sisältää henkilötietoja.
