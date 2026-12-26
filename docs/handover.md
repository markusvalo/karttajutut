# Handover: repon tilannekuva

> **Ehdoton sääntö (ks. `CLAUDE.md`, *Handover*):** jokainen agentti lukee tämän tiedoston muiden ohjeiden jälkeen
> ennen kuin tekee mitään, ja päivittää sen heti jokaisen muutoksen jälkeen ennen mitään muuta. Pysyvät säännöt ovat
> `CLAUDE.md`:ssä, historia Gitissä, issueissa ja PR:issä.

**Päivitetty:** 26.12.2026, vantaanjoki: Strömberginkoski kuviin (#24, PR #29) · **main:** CI ja Julkaisu vihreät

## Tila yhdellä silmäyksellä

- Repo `markusvalo/karttajutut` on julkinen GitHubissa, ja main on pushattu 21.12.2026. Sivusto on GitHub Pagesissa (*Julkaisu* onnistui 21.12.2026).
- Rakenne päätetty 21.12.2026 (ADR 0001): Quarto-blogi, Cookiecutter Data Science -datakäytäntö, paikka v0.3.3.
- Ensimmäinen juttu `posts/2026-12-21-tuulivoima-1250m` julkaistu 21.12.2026 (PR #15).
- Jutun vaiheet alusta julkaisuun: `ohje.qmd`, sivustolla `/ohje.html` (#22).

## Jutut

| Juttu | Tila | Seuraava askel |
|---|---|---|
| vantaanjoki-vanha-uoma | Julkaisuversio 26.12.2026, haara `juttu/vantaanjoki-julkaisu` (#24) | PR #29:n yhdistäminen mainiin julkaisee jutun. Sitten LinkedIn-postaus. |
| antipodit | Luonnos haarassa `juttu/antipodit` (#28), ei PR:ää | Julkaistaan seuraavaksi (ylläpitäjän päätös 26.12.2026). |
| tuulivoima-1250m | Julkaistu sivustolla 21.12.2026 (PR #15, #16) | LinkedIn-postaus julkaistu ilman kampanjatunnistetta (ylläpitäjä vahvisti 22.12.2026). |

## Keskeneräinen työ

| Asia | Tila | Seuraava askel |
|---|---|---|
| #24 Juttu: Vantaanjoen vanha uoma | Julkaisuversio haarassa `juttu/vantaanjoki-julkaisu`. Sisältää PR #27:n | Ylläpitäjä yhdistää PR #29:n. PR #27 suljetaan sen jälkeen tarpeettomana. |

## Odottaa ylläpitäjää

- Juttu vantaanjoki (#24): tekstin editointi ja lähdeviitteiden tarkistus. Vahvistettavana merenpinnan tasot, joista
  kolme on omia arvioita.
- `ohje.qmd`: painikkeiden nimet tarkistamatta käytännössä; ylläpitäjä kertoo, jos jokin on eri.
- Sivuston tarkistus selaimessa julkaisun jälkeen: juttu etusivulla ja kuvat näkyvät (agentti ei pääse github.io:hon).

## Ympäristö

- Kirjasto `paikka` tagilla v0.3.3 (paikkatieto-pohja), yhteinen koodi `src/karttajutut`.
- Blender (bpy 5.3.1, Python 3.13) pixi-ympäristössä `blender`: asentuu (noin 430 Mt) vasta `vantaanjoki-kuvat`-ajossa.
- CI: linttaus ja testit (`ci.yml`), *Handover* (`handover.yml`), *Julkaisu* (`julkaisu.yml`, GitHub Pages).
- Claude Code: SessionStart-hook tuo tämän tiedoston kontekstiin.

## Viimeisimmät muutokset (uusin ensin, enintään 10)

- 26.12.2026: ylläpitäjän pyyntö: Strömberginkoski merkitty vantaanjoki-jutun karttasarjaan, lahden kuvaan (jatkettu etelään)
  ja profiiliin, valokuva Wikimedia Commonsista (CC BY 4.0). Puiston nimi korjattu: *Strömbergin puisto*. Kaksi uutta lähdettä.
  Maininta sijainnin tarkistuksesta poistettu tekstistä ylläpitäjän pyynnöstä.
- 26.12.2026: ylläpitäjän päätös: vantaanjoki-jutun *Miten laskin* -osion alkuun harmaa laatikko Claude Coden käytöstä
  (luokka `.apuvalineet`, `styles.css`).
- 26.12.2026: PR #29 (vantaanjoki-jutun julkaisu) avattu.
- 26.12.2026: ylläpitäjän päätös: vantaanjoki-juttu julkaistaan 26.12.2026, antipodit jää luonnokseksi ja julkaistaan
  seuraavaksi. `draft` poistettu, kansion päivä vaihdettu ja PR #27 (aloituslause) otettu mukaan.
- 24.12.2026: PR #25 (vantaanjoki-luonnos) yhdistetty mainiin, #24 sulkeutui.
- 24.12.2026: ylläpitäjän päätös: vantaanjoki-jutun aloitukseen lause Helsingin perustamisesta Strömberginpuistoon (#24).
- 24.12.2026: PR #26 (Blender-kuvat ja *Miten laskin*) yhdistetty haaraan `juttu/vantaanjoki` ylläpitäjän pyynnöstä.
- 24.12.2026: ylläpitäjän päätös: vantaanjoki-jutun mutka ja karttasarja piirretään Blenderillä (`pinnat`, `maasto`, oma
  pixi-ympäristö `blender`). Kuvat ovat WebP-muodossa. Ilmakuviin perustuvat kuvat ennallaan.
- 24.12.2026: ylläpitäjä julkaisi korkeusmallilehdet releasessa `data-vantaanjoki` (zip, 218 Mt). Laskenta antaa niillä
  saman `tulokset.json`:n.
- 24.12.2026: ylläpitäjän päätös: vantaanjoki-juttu julkaistaan vasta joulun jälkeen.

## Tiedossa olevat riskit ja huomiot

- Repo on julkinen: ei henkilötietoja, salaisuuksia eikä API-avaimia vaativia lähteitä.
- Luonnokset (`draft: true`) ovat julkisia GitHubissa, ja niiden `kuvat/` ja `tulokset.json` ovat sivustolla suorilla osoitteilla (sivu itse on tyhjä, `draft-mode: gone`). Hyväksytty 21.12.2026; vaihtoehto myöhemmin yksityinen luonnosrepo.
- Mainissa ei ole haarasuojausta eikä rulesettejä. Issue-pohjien labelit (esim. `tehtävä`) ja milestonet puuttuvat repolta.
- Ryhdin rakennusdata päivittyy jatkuvasti: uusinta-ajo voi muuttaa lukuja hieman. Jutun luvut ovat `tulokset.json`:ssa.
- Idea paikkatieto-pohjaan: `karttajutut.virtahaku` (suurten OGC API -pistelähteiden virtahaku) kirjastoon.
