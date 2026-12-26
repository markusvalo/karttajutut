# Handover: repon tilannekuva

> **Ehdoton sääntö (ks. `CLAUDE.md`, *Handover*):** jokainen agentti lukee tämän tiedoston muiden ohjeiden jälkeen
> ennen kuin tekee mitään, ja päivittää sen heti jokaisen muutoksen jälkeen ennen mitään muuta. Pysyvät säännöt ovat
> `CLAUDE.md`:ssä, historia Gitissä, issueissa ja PR:issä.

**Päivitetty:** 26.12.2026, antipodit-jutun luonnos (#28) · **main:** CI ja Julkaisu vihreät

## Tila yhdellä silmäyksellä

- Repo `markusvalo/karttajutut` on julkinen GitHubissa, ja main on pushattu 21.12.2026. Sivusto on GitHub Pagesissa (*Julkaisu* onnistui 21.12.2026).
- Rakenne päätetty 21.12.2026 (ADR 0001): Quarto-blogi, Cookiecutter Data Science -datakäytäntö, paikka v0.3.3.
- Ensimmäinen juttu `posts/2026-12-21-tuulivoima-1250m` julkaistu 21.12.2026 (PR #15).
- Jutun vaiheet alusta julkaisuun: `ohje.qmd`, sivustolla `/ohje.html` (#22).

## Jutut

| Juttu | Tila | Seuraava askel |
|---|---|---|
| antipodit | Luonnos valmis (`draft: true`), haara `juttu/antipodit` (#28), ei PR:ää | Ylläpitäjän tekstit kolmeen kommenttikohtaan ja kuvien korjaukset (alla), sitten julkaisu ohjeen osan D mukaan. |
| vantaanjoki-vanha-uoma | Luonnos mainissa (`draft: true`), PR #25 yhdistetty 24.12.2026 | Julkaisu joulun jälkeen (ylläpitäjän päätös 24.12.2026). Päivitä julkaisupäivä: `date`, kansion nimi, `asetukset.yaml`:n `julkaisu` ja README:n linkki. |
| tuulivoima-1250m | Julkaistu sivustolla 21.12.2026 (PR #15, #16) | LinkedIn-postaus julkaistu ilman kampanjatunnistetta (ylläpitäjä vahvisti 22.12.2026). |

## Keskeneräinen työ

| Asia | Tila | Seuraava askel |
|---|---|---|
| #28 Juttu: antipodit | Haara `juttu/antipodit` | Ylläpitäjän viimeistely, sitten PR. |
| Vantaanjoen vanha uoma | PR #27 auki (aloituslause Helsingin perustamisesta). #24 sulkeutui PR #25:n mukana, vaikka juttua ei ole julkaistu. | PR #27:n yhdistäminen, sitten julkaisu ohjeen osan D mukaan. |

## Odottaa ylläpitäjää

- Juttu antipodit (#28), ennen julkaisua:
  - kolme `[KIRJOITTAJAN KOMMENTTI / OMA NÄKÖKULMA]` -kohtaa täytettävä tai poistettava
  - infografiikat ovat 2000 px leveitä (WebP-liitteistä muunnettuja). 2400 px:n alkuperäiset voi vaihtaa samoilla nimillä
  - infografiikkojen rakennusskriptit puuttuvat reposta, joten niitä ei voi vielä toistaa
  - pääkuvan kaari kulkee päiväntasaajan suuntaan, mutta sen luku 20 004 km on navan kautta kulkeva lyhin reitti
    (kaarta pitkin noin 20 037 km)
  - pääkuvan kuvateksti puhuu keskusta-alueista, mutta Neivan keskustan antipodi on noin 8 km Palembangin keskustasta
  - pääkuvan teksti "maapallon mantereisin puolisko" on epätarkka
  - väite suurimmasta kaupunkiparista ja asukastilastot ovat tehtäväksiannosta, niitä ei ole tarkistettu lähteistä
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

- 26.12.2026: juttu antipodit luonnoksena (#28): `analyysit/antipodit`, testit, viisi lähdettä ja pixi-tehtävät
  `antipodit-hae`, `-laske` ja `-kuvat`. Laskenta antaa samat luvut kuin valmiit infografiikat.
- 24.12.2026: PR #25 (vantaanjoki-luonnos) yhdistetty mainiin, #24 sulkeutui. PR #27 avattu.
- 24.12.2026: PR #26 (Blender-kuvat ja *Miten laskin*) yhdistetty haaraan `juttu/vantaanjoki` ylläpitäjän pyynnöstä.
- 24.12.2026: ylläpitäjän päätös: vantaanjoki-jutun mutka ja karttasarja piirretään Blenderillä (`pinnat`, `maasto`, oma
  pixi-ympäristö `blender`). Kuvat ovat WebP-muodossa. Ilmakuviin perustuvat kuvat ennallaan.
- 24.12.2026: ylläpitäjä julkaisi korkeusmallilehdet releasessa `data-vantaanjoki` (zip, 218 Mt). Laskenta antaa niillä
  saman `tulokset.json`:n.
- 24.12.2026: ylläpitäjän päätös: vantaanjoki-juttu julkaistaan vasta joulun jälkeen.
- 24.12.2026: ylläpitäjän päätös: vantaanjoki-jutun nosto- ja jakokuvassa molemmat uomat pehmeällä sinisellä, vanha läpikuultavampana.
  Mutkan kartassa ja karttasarjassa sama logiikka. Profiilikuvassa samat värit, pehmennetyt viivat ja nimet *Nykyinen uoma* ja *Vanha uoma (Mätäjoki)*.
- 24.12.2026: vantaanjoki-juttuun `lahti.png` ylläpitäjän pyynnöstä: meri +18 m (4 500 v sitten) ilmakuvan 2021 päällä.
- 24.12.2026: ylläpitäjän päätös: vantaanjoki-jutun analyysi on EPSG:3067:ssä (korkeusmallin oma järjestelmä), ei GK25FIN:ssä.
- 24.12.2026: ylläpitäjän päätös: vantaanjoki-jutun nosto- ja jakokuva on ilmakuva 2021, jonka päällä ovat uomat (lähde
  `hel_ortoilmakuva_2021`, haku `vantaanjoki-hae`). Juttuun lisätty joen vanhan pinnan arvio Hämeenlinnanväylään verrattuna.

## Tiedossa olevat riskit ja huomiot

- Repo on julkinen: ei henkilötietoja, salaisuuksia eikä API-avaimia vaativia lähteitä.
- Luonnokset (`draft: true`) ovat julkisia GitHubissa, ja niiden `kuvat/` ja `tulokset.json` ovat sivustolla suorilla osoitteilla (sivu itse on tyhjä, `draft-mode: gone`). Hyväksytty 21.12.2026; vaihtoehto myöhemmin yksityinen luonnosrepo.
- Mainissa ei ole haarasuojausta eikä rulesettejä. Issue-pohjien labelit (esim. `tehtävä`) ja milestonet puuttuvat repolta.
- Ryhdin rakennusdata päivittyy jatkuvasti: uusinta-ajo voi muuttaa lukuja hieman. Jutun luvut ovat `tulokset.json`:ssa.
- Idea paikkatieto-pohjaan: `karttajutut.virtahaku` (suurten OGC API -pistelähteiden virtahaku) kirjastoon.
