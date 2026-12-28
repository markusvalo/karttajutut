# Handover: repon tilannekuva

> **Ehdoton sääntö (ks. `CLAUDE.md`, *Handover*):** jokainen agentti lukee tämän tiedoston muiden ohjeiden jälkeen
> ennen kuin tekee mitään, ja päivittää sen heti jokaisen muutoksen jälkeen ennen mitään muuta. Pysyvät säännöt ovat
> `CLAUDE.md`:ssä, historia Gitissä, issueissa ja PR:issä.

**Päivitetty:** 28.12.2026, lista muista jutuista juttusivun reunaan (#32) · **main:** CI ja Julkaisu vihreät

## Tila yhdellä silmäyksellä

- Repo `markusvalo/karttajutut` on julkinen GitHubissa, ja main on pushattu 21.12.2026. Sivusto on GitHub Pagesissa (*Julkaisu* onnistui 21.12.2026).
- Rakenne päätetty 21.12.2026 (ADR 0001): Quarto-blogi, Cookiecutter Data Science -datakäytäntö, paikka v0.3.3.
- Ensimmäinen juttu `posts/2026-12-21-tuulivoima-1250m` julkaistu 21.12.2026 (PR #15).
- Jutun vaiheet alusta julkaisuun: `ohje.qmd`, sivustolla `/ohje.html` (#22).

## Jutut

| Juttu | Tila | Seuraava askel |
|---|---|---|
| vantaanjoki-vanha-uoma | Julkaistu 26.12.2026 (PR #29) | Postaus julkaistu LinkedInissä ja Facebookissa (ylläpitäjä vahvisti 27.12.2026). |
| antipodit | Luonnos haarassa `juttu/antipodit` (#28), ei PR:ää | Julkaistaan seuraavaksi (ylläpitäjän päätös 26.12.2026). |
| tuulivoima-1250m | Julkaistu sivustolla 21.12.2026 (PR #15, #16) | LinkedIn-postaus julkaistu ilman kampanjatunnistetta (ylläpitäjä vahvisti 22.12.2026). |

## Keskeneräinen työ

| Asia | Tila | Seuraava askel |
|---|---|---|
| #32 Muut jutut -lista | Valmis, PR #33 yhdistetty 28.12.2026 (ylläpitäjän pyynnöstä) | Tarkista sivu puhelimella ja `juttulista`-kampanja GoatCounterissa. |
| #28 Juttu: antipodit | Luonnos haarassa `juttu/antipodit` | Ylläpitäjän kommenttikohdat, kuvien tekstit puhelimelle (`ohje.qmd`, *Kuvat*), sitten julkaisu ohjeen osan D mukaan. |

## Odottaa ylläpitäjää

- `ohje.qmd`: painikkeiden nimet tarkistamatta käytännössä; ylläpitäjä kertoo, jos jokin on eri.
- Sivuston tarkistus selaimessa julkaisun jälkeen: juttu etusivulla ja kuvat näkyvät (agentti ei pääse github.io:hon).

## Ympäristö

- Kirjasto `paikka` tagilla v0.3.3 (paikkatieto-pohja), yhteinen koodi `src/karttajutut`.
- Blender (bpy 5.3.1, Python 3.13) pixi-ympäristössä `blender`: asentuu (noin 430 Mt) vasta `vantaanjoki-kuvat`-ajossa.
- CI: linttaus ja testit (`ci.yml`), *Handover* (`handover.yml`), *Julkaisu* (`julkaisu.yml`, GitHub Pages).
- Claude Code: SessionStart-hook tuo tämän tiedoston kontekstiin.

## Viimeisimmät muutokset (uusin ensin, enintään 10)

- 28.12.2026: ylläpitäjän päätös: mobiili on etusijalla, koska yli 80 % kävijöistä tulee puhelimella (`CLAUDE.md`, *Mobiili
  ensin*). Kuvien tekstit suurennetaan uusissa ja julkaistuissa jutuissa
  (PR #33): vantaanjoen `mutka`, `sarja` ja `profiili` sekä tuulivoiman `maakunnittain` on piirretty uudelleen, luvut ennallaan.
- 28.12.2026: ylläpitäjän pyyntö: juttusivun reunaan *Muut jutut* -lista kuukausittain (#32; `posts/_juttulista.ejs.md`,
  `posts/_metadata.yml`). Linkeissä `utm_campaign=juttulista` (ADR 0002, täydennys). Kapealla näytöllä lista
  on jutun lopussa, ja pitkät komennot rivittyvät, joten vantaanjoki-juttu ei enää leviä kännykässä (`styles.css`).
- 26.12.2026: julkaistun vantaanjoki-jutun aloituslauseessa *nousta* → *syntyä* ja
  *Pitäjänmäelle* → *Pitäjänmäkeen* (ylläpitäjän pyyntö; Pitäjänmäki taipuu sisäpaikallissijoissa).
- 26.12.2026: vantaanjoki-juttu julkaistu (PR #29). Ylläpitäjä vahvisti merenpinnan tasot ja lähdeviitteet. PR #27 suljettu
  tarpeettomana, sen sisältö on mukana.
- 26.12.2026: ylläpitäjän pyyntö: Strömberginkoski merkitty vantaanjoki-jutun karttasarjaan, lahden kuvaan (jatkettu etelään)
  ja profiiliin, valokuva Wikimedia Commonsista (CC BY 4.0). Puiston nimi korjattu: *Strömbergin puisto*. Kaksi uutta lähdettä.
  Maininta sijainnin tarkistuksesta poistettu tekstistä ylläpitäjän pyynnöstä.
- 26.12.2026: ylläpitäjän päätös: vantaanjoki-jutun *Miten laskin* -osion alkuun harmaa laatikko Claude Coden käytöstä
  (luokka `.apuvalineet`, `styles.css`).
- 26.12.2026: ylläpitäjän päätös: vantaanjoki-juttu julkaistaan 26.12.2026, antipodit jää luonnokseksi ja julkaistaan
  seuraavaksi. `draft` poistettu, kansion päivä vaihdettu ja PR #27 (aloituslause) otettu mukaan.
- 24.12.2026: PR #25 (vantaanjoki-luonnos) yhdistetty mainiin, #24 sulkeutui.
- 24.12.2026: ylläpitäjän päätös: vantaanjoki-jutun aloitukseen lause Helsingin perustamisesta Strömberginpuistoon (#24).
- 24.12.2026: PR #26 (Blender-kuvat ja *Miten laskin*) yhdistetty haaraan `juttu/vantaanjoki` ylläpitäjän pyynnöstä.

## Tiedossa olevat riskit ja huomiot

- Repo on julkinen: ei henkilötietoja, salaisuuksia eikä API-avaimia vaativia lähteitä.
- Luonnokset (`draft: true`) ovat julkisia GitHubissa, ja niiden `kuvat/` ja `tulokset.json` ovat sivustolla suorilla osoitteilla (sivu itse on tyhjä, `draft-mode: gone`). Hyväksytty 21.12.2026; vaihtoehto myöhemmin yksityinen luonnosrepo.
- Julkaistujen juttujen kuvien tekstit ovat puhelimella liian pieniä: 1600 px:n kuvassa 14–17 pt on noin 4–5 px ja
  lähderivi (10 pt) noin 3 px (mitattu 28.12.2026). Jätetään ennalleen (ylläpitäjän päätös): vantaanjoen `nostokuva` ja `lahti` sekä
  tuulivoiman `nostokuva`, `kartta` ja `ita-uusimaa`, koska pilvikone ei pääse lähteisiin (kartta.hel.fi, geo.stat.fi ym.).
- Mainissa ei ole haarasuojausta eikä rulesettejä. Issue-pohjien labelit (esim. `tehtävä`) ja milestonet puuttuvat repolta.
- Ryhdin rakennusdata päivittyy jatkuvasti: uusinta-ajo voi muuttaa lukuja hieman. Jutun luvut ovat `tulokset.json`:ssa.
- Idea paikkatieto-pohjaan: `karttajutut.virtahaku` (suurten OGC API -pistelähteiden virtahaku) kirjastoon.
