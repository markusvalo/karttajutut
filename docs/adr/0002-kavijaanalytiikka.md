# ADR 0002: Kävijäanalytiikka GoatCounterilla

**Tila:** hyväksytty · **Päivämäärä:** 2026-12-22 · **Päättäjä:** ylläpitäjä · **Issue:** #19

## Konteksti
GitHub Pages ei tarjoa ylläpitäjälle kävijätilastoja. Tarvitaan juttujen lukijamäärät ja tieto siitä, tuleeko lukija
LinkedIn-postauksesta. Rajoitteet: ilmainen taso, ei evästebanneria, ei omaa palvelinta.

## Päätös
- **GoatCounter** (goatcounter.com, ilmainen kohtuulliseen käyttöön). Ei evästeitä, IP-osoitetta ei tallenneta, data
  Hetznerin palvelimilla Suomessa ja Saksassa.
- Laskuri on tiedostossa `analytiikka.html` (`include-in-header`, `_quarto.yml`). Skriptin versio on kiinnitetty ja
  tarkistetaan tiivisteellä (SRI). Laskuri latautuu vain osoitteessa markusvalo.github.io.
- LinkedIn-postauksen linkkiin lisätään `utm_campaign` ja `utm_source` (ohje.qmd).
- Mittauksesta kerrotaan *Tietoa*-sivulla.

## Hylätyt vaihtoehdot
- **Cloudflare Web Analytics:** ei tue UTM-tunnisteita, historia 6 kk, luvut voivat perustua otantaan.
- **Google Analytics 4:** vaatii suostumusbannerin, ja kieltäytyneet puuttuvat luvuista.
- **Oma palvelin (Umami, Plausible, GoatCounter):** ylläpitoa pienelle sivustolle.

## Seuraukset
- **Tulkinnanvaraista:** [Traficomin ohje](https://www.traficom.fi/sites/default/files/media/file/Evästeohjeistus_palveluntarjoajille.pdf)
  ei vapauta analytiikkaa yleisesti suostumuksesta, ja se koskee myös evästeiden kaltaisia tekniikoita. Laskuri lukee
  näytön leveyden ja oman ohitusmerkintänsä (localStorage). Riski arvioidaan pieneksi, mutta se ei ole nolla.
- Mainostenestot voivat estää laskurin, joten luvut ovat alarajoja.
- Uusi skriptiversio otetaan käyttöön vaihtamalla osoite ja tiiviste yhdessä.

## Täydennys 28.12.2026: sivuston sisäiset siirtymät (#32)
- Juttusivun reunan listan (*Muut jutut*) linkeissä on `utm_campaign=juttulista`, joten GoatCounter näyttää listasta
  tulleet kohdassa *Campaigns*. `utm_source` jätetään pois, jotta viittaajana säilyy juttu, josta lukija tuli.
- Tunniste poistetaan osoiteriviltä laskennan jälkeen (`analytiikka.html`), jotta kopioitu linkki ei näytä sisäiseltä.
