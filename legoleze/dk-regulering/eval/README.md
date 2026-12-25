# Evalueringssæt for kæderne

Genereret af `pipeline/corpus/eval.py maal`. Facit står i `facit.jsonl`: ét dokument pr. linje med de led, en annotator har læst i dokumentets egen tekst, hvert med et ordret citat.

## Udtag

302 gældende danske dokumenter med hentet tekst, trukket tilfældigt pr. domæne: hovedbekendtgørelser med og uden registry-node og vejledninger.
Runde 1 er brugt til at finde og rette fejl i udtrækkene, så dens tal er til den pæne side. Runde 2 er trukket bagefter; dens første måling, før noget blev rettet efter den, står i `kontrol-2.json` og i tabellen nedenfor.
Runde 3 er trukket, efter at læseren af klage- og tilsynsbestemmelser var skrevet, og har love og lovbekendtgørelser med i stedet for vejledninger; dens første måling står i `kontrol-3.json`.
Runde 4 har samme grupper som runde 3 og er trukket, efter at læseren var rettet efter runde 1-3 ("påser", "kontrollerer", "er tilsynsmyndighed", "styrelsens kontrol med"); dens første måling står i `kontrol-4.json`. Læseren er siden rettet efter runde 4 og stikprøven nedenfor (2026-11-21 og, for to af stikprøvens fejlklasser, 2026-11-27), så runde 4 er nu også data, læseren er rettet efter.

| Domæne | Runde 1 | Runde 2 | Runde 3 | Runde 4 |
|---|---:|---:|---:|---:|
| arbejdsmiljø | 15 | 10 | 9 | 9 |
| bolig | 15 | 10 | 7 | 7 |
| brand | 14 | 3 | 3 | 0 |
| byggeri | 15 | 10 | 9 | 7 |
| el/gas/VVS | 14 | 8 | 9 | 0 |
| energi | 15 | 10 | 9 | 9 |
| miljø | 15 | 10 | 9 | 9 |
| plan | 15 | 10 | 9 | 8 |

Led i facit: hjemmel 371, eu 199, klage 117, tilsyn 152, henviser 118. Frafaldet i kontrollen: 8 led eller paragraffer. Rettet efter gennemsyn: 7 dokumenter. Rettet, fordi opgaven først viste en klippet tekst: 15 dokumenter.

## Måling

### Runde 1 (udvikling)

| Mål | Rigtige | Forkerte | Mangler | Præcision | Genfinding |
|---|---:|---:|---:|---:|---:|
| hjemmel_for | 140 | 2 | 0 | 99 % | 100 % |
| hjemmel_for, kun Retsinformations felt | 119 | 2 | 31 | 98 % | 79 % |
| bestemmelser (paragrafnummer) | 427 | 0 | 0 | 100 % | 100 % |
| implementerer_EU | 36 | 0 | 0 | 100 % | 100 % |
| EU-retsakter i XML-metadata (ikke brugt til kanter) | 36 | 28 | 1 | 56 % | 97 % |
| klageinstans pr. forskrift | 18 | 0 | 2 | 100 % | 90 % |
| afgørende myndighed på klagekanten | 7 | 0 | 7 | 100 % | 50 % |
| tilsynsmyndighed pr. forskrift | 15 | 0 | 7 | 100 % | 68 % |
| tilsynsmyndighed er en node | 30 | 0 | 3 | 100 % | 91 % |
| klageinstans er en node | 25 | 0 | 1 | 100 % | 96 % |
| klagekant mellem de to noder | 14 | 0 | 4 | 100 % | 78 % |
| vejledning → retsakt | 81 | – | 0 | – | 100 % |

### Runde 2 (kontrol, nuværende stand)

| Mål | Rigtige | Forkerte | Mangler | Præcision | Genfinding |
|---|---:|---:|---:|---:|---:|
| hjemmel_for | 94 | 0 | 0 | 100 % | 100 % |
| hjemmel_for, kun Retsinformations felt | 85 | 1 | 15 | 99 % | 85 % |
| bestemmelser (paragrafnummer) | 267 | 0 | 0 | 100 % | 100 % |
| implementerer_EU | 26 | 0 | 0 | 100 % | 100 % |
| EU-retsakter i XML-metadata (ikke brugt til kanter) | 27 | 5 | 1 | 84 % | 96 % |
| klageinstans pr. forskrift | 15 | 0 | 0 | 100 % | 100 % |
| afgørende myndighed på klagekanten | 7 | 0 | 3 | 100 % | 70 % |
| tilsynsmyndighed pr. forskrift | 9 | 0 | 0 | 100 % | 100 % |
| tilsynsmyndighed er en node | 12 | 0 | 0 | 100 % | 100 % |
| klageinstans er en node | 17 | 0 | 0 | 100 % | 100 % |
| klagekant mellem de to noder | 7 | 0 | 4 | 100 % | 64 % |
| vejledning → retsakt | 45 | – | 0 | – | 100 % |

### Runde 2 (kontrol, første måling før rettelser efter runden)

| Mål | Rigtige | Forkerte | Mangler | Præcision | Genfinding |
|---|---:|---:|---:|---:|---:|
| hjemmel_for | 99 | 4 | 0 | 96 % | 100 % |
| hjemmel_for, kun Retsinformations felt | 83 | 3 | 16 | 97 % | 84 % |
| bestemmelser (paragrafnummer) | 274 | 1 | 0 | 100 % | 100 % |
| implementerer_EU | 27 | 3 | 1 | 90 % | 96 % |
| EU-retsakter i XML-metadata (ikke brugt til kanter) | 27 | 5 | 1 | 84 % | 96 % |
| tilsynsmyndighed er en node | 11 | 0 | 1 | 100 % | 92 % |
| klageinstans er en node | 15 | 0 | 2 | 100 % | 88 % |
| klagekant mellem de to noder | 6 | 0 | 4 | 100 % | 60 % |
| vejledning → retsakt | 45 | – | 0 | – | 100 % |

### Runde 3 (kontrol, nuværende stand)

| Mål | Rigtige | Forkerte | Mangler | Præcision | Genfinding |
|---|---:|---:|---:|---:|---:|
| hjemmel_for | 46 | 2 | 1 | 96 % | 98 % |
| hjemmel_for, kun Retsinformations felt | 42 | 4 | 12 | 91 % | 78 % |
| implementerer_EU | 52 | 0 | 0 | 100 % | 100 % |
| EU-retsakter i XML-metadata (ikke brugt til kanter) | 58 | 1 | 8 | 98 % | 88 % |
| klageinstans pr. forskrift | 20 | 0 | 2 | 100 % | 91 % |
| afgørende myndighed på klagekanten | 14 | 0 | 5 | 100 % | 74 % |
| tilsynsmyndighed pr. forskrift | 24 | 2 | 4 | 92 % | 86 % |
| bestemmelser (paragrafnummer) | 129 | 0 | 3 | 100 % | 98 % |
| tilsynsmyndighed er en node | 54 | 0 | 6 | 100 % | 90 % |
| klageinstans er en node | 36 | 0 | 1 | 100 % | 97 % |
| klagekant mellem de to noder | 15 | 0 | 6 | 100 % | 71 % |

### Runde 3 (kontrol, første måling før rettelser efter runden)

| Mål | Rigtige | Forkerte | Mangler | Præcision | Genfinding |
|---|---:|---:|---:|---:|---:|
| hjemmel_for | 53 | 2 | 1 | 96 % | 98 % |
| hjemmel_for, kun Retsinformations felt | 44 | 2 | 10 | 96 % | 81 % |
| implementerer_EU | 62 | 3 | 1 | 95 % | 98 % |
| EU-retsakter i XML-metadata (ikke brugt til kanter) | 55 | 4 | 8 | 93 % | 87 % |
| klageinstans pr. forskrift | 23 | 1 | 0 | 96 % | 100 % |
| afgørende myndighed på klagekanten | 12 | 1 | 2 | 92 % | 86 % |
| tilsynsmyndighed pr. forskrift | 15 | 0 | 11 | 100 % | 58 % |
| bestemmelser (paragrafnummer) | 173 | 0 | 4 | 100 % | 98 % |
| tilsynsmyndighed er en node | 44 | 0 | 14 | 100 % | 76 % |
| klageinstans er en node | 32 | 0 | 3 | 100 % | 91 % |
| klagekant mellem de to noder | 10 | 0 | 5 | 100 % | 67 % |

### Runde 4 (kontrol, nuværende stand)

| Mål | Rigtige | Forkerte | Mangler | Præcision | Genfinding |
|---|---:|---:|---:|---:|---:|
| hjemmel_for | 65 | 1 | 0 | 98 % | 100 % |
| hjemmel_for, kun Retsinformations felt | 59 | 1 | 8 | 98 % | 88 % |
| implementerer_EU | 66 | 0 | 2 | 100 % | 97 % |
| EU-retsakter i XML-metadata (ikke brugt til kanter) | 67 | 6 | 1 | 92 % | 99 % |
| klageinstans pr. forskrift | 19 | 2 | 2 | 90 % | 90 % |
| afgørende myndighed på klagekanten | 14 | 0 | 7 | 100 % | 67 % |
| tilsynsmyndighed pr. forskrift | 20 | 1 | 6 | 95 % | 77 % |
| tilsynsmyndighed er en node | 42 | 0 | 5 | 100 % | 89 % |
| klageinstans er en node | 34 | 0 | 3 | 100 % | 92 % |
| bestemmelser (paragrafnummer) | 149 | 0 | 0 | 100 % | 100 % |
| klagekant mellem de to noder | 24 | 0 | 4 | 100 % | 86 % |

### Runde 4 (kontrol, første måling før rettelser efter runden)

| Mål | Rigtige | Forkerte | Mangler | Præcision | Genfinding |
|---|---:|---:|---:|---:|---:|
| hjemmel_for | 67 | 1 | 0 | 99 % | 100 % |
| hjemmel_for, kun Retsinformations felt | 59 | 1 | 8 | 98 % | 88 % |
| implementerer_EU | 50 | 15 | 3 | 77 % | 94 % |
| EU-retsakter i XML-metadata (ikke brugt til kanter) | 52 | 21 | 1 | 71 % | 98 % |
| klageinstans pr. forskrift | 16 | 4 | 2 | 80 % | 89 % |
| afgørende myndighed på klagekanten | 11 | 1 | 7 | 92 % | 61 % |
| tilsynsmyndighed pr. forskrift | 20 | 1 | 6 | 95 % | 77 % |
| tilsynsmyndighed er en node | 45 | 0 | 6 | 100 % | 88 % |
| klageinstans er en node | 24 | 0 | 4 | 100 % | 86 % |
| bestemmelser (paragrafnummer) | 157 | 0 | 0 | 100 % | 100 % |
| klagekant mellem de to noder | 14 | 0 | 6 | 100 % | 70 % |

Rigtige og forkerte tæller katalogets eller registry'ets led, mangler tæller facit-led uden modstykke. Præcision er rigtige af rigtige plus forkerte, genfinding er andelen af facit-leddene, der har et modstykke. For vejledninger er kun genfinding målt.

Facit er teksten, som den er udstedt, så 34 af de 302 dokumenter er holdt ude af de mål, hvor kataloget læser kanterne af en senere ændringsforskrift (feltet `affattet_ved`: hjemmel_for med paragrafnumre og implementerer_EU, det sidste også på katalogpostens `titelfodnote_affattet_ved`, når den nye titelfodnote ikke giver nogen kant; feltet `omdoebt_ved`: klageinstans pr. forskrift med afgørende myndighed og tilsynsmyndighed pr. forskrift; de to mål også på katalogpostens `foraeldede_kanter`, når en kant er fjernet efter listen over forældede kanter, og de kanter er dømt under Genfinding nedenfor); de måles ikke mod facit. "hjemmel_for, kun Retsinformations felt" og målene mod registry'et har alle dokumenter med. Holdt ude pr. mål: hjemmel_for 16 (runde 1: 5, runde 2: 3, runde 3: 6, runde 4: 2); implementerer_EU 19 (runde 1: 3, runde 2: 5, runde 3: 8, runde 4: 3); klageinstans pr. forskrift 3 (runde 1: 0, runde 2: 0, runde 3: 3, runde 4: 0); tilsynsmyndighed pr. forskrift 5 (runde 1: 2, runde 2: 0, runde 3: 3, runde 4: 0). De læsninger er i stedet bedømt blindt mod de ordrette tekster (`aendringer-domme.jsonl`): leddene er dømt af to sprogmodeller hver for sig (en Haiku-agent og en agent på sessionens hovedmodel; 1 led har kun den ene models dom; for 320 led var den anden dommer en Sonnet-agent), og de 32 led, hvor de ikke begge sagde rigtig, er afgjort af et gennemsyn. Navneskift, gennemgående eller i nævnte paragraffer: 17 af 18 kanter rigtige; ny eller ændret indledning: 287 af 305 forskrifter rigtige; ny, ændret eller ophævet titelfodnote: 96 af 103 forskrifter rigtige; læserens rettelser 2026-11-27 (JGA-201 og JGA-203) og 2026-12-20 (JGA-554): 21 af 21 kanter rigtige; ny paragraf på en klageinstans-kant fra en nyhentet forskrifts egen tekst (JGA-300 og JGA-563): 7 af 7 paragraffer rigtige. I 19 af de 26 forkerte mangler et led, uden at nogen kant er forkert (lta-1994-518, lta-1997-996, lta-2007-1292, lta-2011-176, lta-2013-1289, lta-2008-1142, lta-2005-1230, lta-2012-1358, lta-2025-658, lta-2005-726, lta-2007-1592, lta-2007-732, lta-2014-115, lta-2014-1178, lta-2016-422, lta-2019-1079, lta-2019-1108, lta-2021-339, lta-2026-99). I 7 er en kant forkert (A:klageinstans:sty-naevnenes-hus:lta-2015-524, lta-2005-1233, lta-2010-1021, lta-2022-978, lta-2023-774, lta-2022-977, lta-2023-153). På de dokumenter og mål, der er holdt ude her, er 42 af 43 domme rigtige. Bedømmelsen dækker alle forskrifter og kanter med de to felter, ikke kun dem i facit. Den måler, om det læste er rigtigt, ikke genfinding: en ændringsforskrift, hvis tekst ikke er hentet, ses ikke. Dommene er afsagt 2026-11-28; de led, rettelserne samme dag ændrede, er dømt igen (3 linjer med `runde`; `MANIFEST.md`, evalueringsafsnittet, nævner rettelserne); 7 led er dømt 2026-12-17 (feltet `dato`); 320 led er dømt 2026-12-20 (feltet `dato`). Den seneste dom pr. led står sidst i filen og gælder.

## Stikprøve uden for de otte domæner

`stikproeve.jsonl` har 200 kanter fra dokumenternes egne bestemmelser (metode `bestemmelse`) i dokumenter uden for de otte domæner, trukket med frø 20261121 (100 pr. type). Uafhængige dommere har givet hver kant en dom (rigtig, forkert, kan ikke afgøres) med den sætning, dommen hviler på, i `stikproeve-domme.jsonl`; de forkerte, de uafgjorte og dem med forkert afgørende myndighed er gennemset igen mod bestemmelsernes tekst, og gennemsynets dom står i feltet `gennemsyn` ved siden af dommerens. 10 domme er ændret ved gennemsyn. Tallene er målt på læseren, som den var, da stikprøven blev trukket (2026-11-21), før rettelserne efter den.

| Kanttype | Kanter | Rigtige | Forkerte | Kan ikke afgøres | Præcision | Dommernes præcision | Afgørende myndighed rigtig |
|---|---:|---:|---:|---:|---:|---:|---:|
| klageinstans | 100 | 80 | 19 | 1 | 81 % | 78 % | 39 af 40 (98 %) |
| tilsyn | 100 | 92 | 8 | 0 | 92 % | 90 % | – |

Præcision er rigtige af rigtige plus forkerte; "kan ikke afgøres" tæller ikke med. Den afgørende myndighed er kun bedømt for de kanter, der har en.

| Fejlklasse | Kanter | Beskrivelse | Behandling |
|---|---:|---|---|
| klage-over-privat | 4 | klage over en privat virksomheds eller et massemedies afgørelse eller en tvist mellem private læst som klage over en myndigheds afgørelse | kendt grænse (registry meta) |
| domstolsanke | 3 | anke af en dom til en domstol læst som klagevej | rettet i læseren |
| kompetenceafgraensning | 3 | en bestemmelse, der afgrænser et klageorgans kompetence (i dets egen lov eller forretningsorden eller over for et andet organ), læst som klagevej | kendt grænse (registry meta) |
| til-brug-for-tilsyn | 3 | "til brug for X's tilsyn med": oplysninger videregives til et tilsyn efter en anden lov | rettet i læseren |
| bemyndigelse | 2 | ministerens bemyndigelse til at fastsætte regler om klageadgang læst som klagevej (formen "fastsætte regler om, at … kan påklages til X" er rettet i læseren 2026-11-27, "regler om adgang til at klage til X" 2026-12-17) | kendt grænse (registry meta) |
| forkert-saetningsled | 2 | klageinstansen taget fra et andet sætningsled (en relativsætning, "adressater for X's afgørelser") | kendt grænse (registry meta) |
| frist-eller-klageberettigelse | 2 | frist- eller klageberettigelsesregel, der forudsætter en klage, men ikke giver klageadgang over dokumentets afgørelser | kendt grænse (registry meta) |
| godkendelse-eller-udbetaling | 2 | kontrol som led i behandlingen af en anmeldelse eller en udbetaling | kendt grænse (registry meta) |
| overgangsregel | 2 | overgangsregel for verserende eller ældre klagesager ("færdigbehandles") | rettet i læseren |
| tilsyn-med-person | 2 | tilsyn med en dømt eller en person under strafferetlige vilkår, ikke med at lovens regler overholdes ("fører tilsyn med den dømte" og "med, at den dømte" er rettet i læseren 2026-11-27, "tilsyn med personer, som i henhold til dom" 2026-12-17) | kendt grænse (registry meta) |
| afgoerelse-sammensat-ord | 1 | afgørende myndighed læst af et sammensat ord ("X's afgørelseskompetence") | rettet i læseren |
| henvisning-til-andet-tilsyn | 1 | omtale af et tilsyn efter anden lovgivning ("den lovgivning, som X fører tilsyn med") | kendt grænse (registry meta) |
| undtagelse-jf-dog | 1 | klagevej, som "jf. dog" lægger hos et andet organ | kendt grænse (registry meta) |

Efter rettelserne i læseren findes 90 af stikprøvens 100 klageinstans-kanter stadig i kataloget (78 rigtige, 12 forkerte, præcision 87 %) og 95 af stikprøvens 100 tilsyn-kanter stadig i kataloget (93 rigtige, 2 forkerte, præcision 98 %). Rettelserne er lavet efter stikprøven, så dette tal er til den pæne side: stikprøven og runde 4 er fra nu af data, læseren er rettet efter, ikke uafhængige kontroller.

## Domstolsprøvelse

`domstolsproevelse-stikproeve.jsonl` har 87 `domstolsproevelse`-kanter på gældende dokumenter (metode `bestemmelse`, alle domæner), trukket med frø 20261124 (højst 100). Kanten siger, at dokumentet giver en særlig vej til domstolen for en myndigheds eller et nævns afgørelse: en bestemt domstol, en frist, et krav om indbringelse eller en pligt for myndigheden til at indbringe sagen. To uafhængige dommere har bedømt hver kant mod bestemmelsernes tekst; hvor de var uenige, eller en af dem ikke sagde rigtig, har et gennemsyn afgjort det (`domstolsproevelse-stikproeve-domme.jsonl`, feltet `gennemsyn`). 5 domme er ændret ved gennemsyn. Tallene er målt på læseren, som den var, da stikprøven blev trukket (2026-11-24).

| Kanter | Rigtige | Forkerte | Kan ikke afgøres | Præcision | Første dommers præcision | Afgørende myndighed rigtig |
|---:|---:|---:|---:|---:|---:|---:|
| 87 | 83 | 4 | 0 | 95 % | 92 % | 22 af 24 (92 %) |

| Fejlklasse | Kanter | Beskrivelse | Behandling |
|---|---:|---|---|
| forkert-afgoerende-myndighed | 2 | afgørende myndighed læst af "klager over afgørelser truffet af X", hvor kun klageinstansens afgørelse kan indbringes | rettet i læseren |
| forkert-domstol | 2 | "retten" sat til en domstol, som en anden sætning i dokumentet nævner uden at give en vej til den | rettet i læseren |
| generel-adgang | 1 | omtale af den almindelige adgang til domstolene uden bestemt domstol, frist, krav eller pligt | rettet i læseren |
| privat-afgoerelse | 1 | afgørelse truffet af private i en tvist mellem private læst som en myndigheds afgørelse (skønsmænd og revisorer er rettet i læseren) | kendt grænse (registry meta) |

Efter rettelserne i læseren er de kanter, der er nye eller har fået andet indhold (bestemmelser, første sætning eller afgørende myndighed), bedømt igen: 24 domme med feltet `runde` i de to filer, hver afsagt af to dommere eller af én dommer og et gennemsyn. Den seneste dom pr. kant gælder. Af de kanter, der har en dom, findes 93 i kataloget nu: 93 rigtige, 0 forkerte og 0, der ikke kan afgøres (præcision 100 %). Rettelserne er lavet efter den første måling, så dette tal er til den pæne side. Genfindingen er ikke målt: en vej til domstolen med andre ord end læserens, eller til en domstol uden node (skifteretten), giver ingen kant.

## Genfinding

Målene ovenfor siger, om det, kataloget har læst, er rigtigt. Her er målt, hvad læseren og registry'et går glip af i gældende ret efter rettelserne 2026-11-27 og 2026-11-28 (`genfinding.jsonl`): de led, der har en dom (`dom_a`, `dom_b`), er dømt af to sprogmodeller hver for sig mod de ordrette tekster, og et gennemsyn har afgjort de led, hvor de var uenige. Medmindre målets note siger andet, er det målt 2026-12-09, og dommerne var en Haiku-agent og en agent på sessionens hovedmodel. De øvrige led er sorteret fra af et filter eller af katalogets egen læser og kontrolleret på et udtag, som målets note siger. "Fundet" er det, kataloget eller registry'et har rigtigt, "mangler" det, teksterne giver, og som ikke er der, og "udenfor" det, der ikke tæller på nogen af siderne.

### Instansnavne, læseren ikke kender (JGA-201)

Læseren slår en instans op på nodens navn og på `eksport.ALIAS`. Her er alle de ord og navne, der i gældende hoveddokumenters klage- og tilsynssætninger står, hvor læseren venter en instans, uden at den finder en node: 218 forskellige i 531 par af navn og dokument. Hvert navn er dømt én gang på op til tre sætninger (2026-12-09). "Fundet" er de gældende klageinstans- og tilsyn-kanter fra dokumenternes bestemmelser. Et navn på en node, som dokumentet i forvejen har en kant fra, tæller ikke som manglende. Navne, der kun kan forstås af sammenhængen ("ministeren", "nævnet", "retten"), er ikke fulgt til en instans og er uden for tallet; de kan dække over kanter, der mangler. Målt om 2026-12-17 efter JGA-544 (nye aliaser, 8 nye instansnoder og 3 tidligere navne) og JGA-301 (læseren læser ikke længere to formuleringer af en bemyndigelse som klagevej): 93 af de 624 par fra 2026-12-09 er væk, ingen nye er kommet til, og dommene over resten står uændret. 43 af dem er ord, der ikke er en instans (mest "bemyndigelse"), og faldt bort med JGA-301; resten faldt bort med JGA-544. Af de 47 par, der er væk og talte som manglende, har 33 fået en klageinstans- eller tilsyn-kant på dokumentet; de 14 andre er domstolsnavne (familieretten, Københavns Byret, landsretten), som læseren nu kender, uden at sætningen giver en klage- eller tilsyn-kant: vejen til familieretten og Københavns Byret er domstolsprøvelse og læses i forvejen af domstolslæseren, og anke fra én domstol til en anden læser læseren ikke. De par, der stadig tæller som manglende, er udeladt med begrundelse i MANIFEST.md (JGA-544): navnet afhænger af forskriften eller sætningen giver ingen kant (kommune, en domstol, Kommissionen, voldgiftsretten, Styrelsen for International Rekruttering og Integration i en omvendt sætning), instansen er nedlagt uden én efterfølger eller kilde (Erhvervs- og Byggestyrelsen, Fiskerikontrollen), forskriften er reelt ophævet (lov nr. 456 af 2011: Erhvervs- og Selskabsstyrelsen, Fondsrådet), eller tilsynet gælder en person (ungekriminalforsorgen).

Rettet 2026-12-17 efter gennemgangen af JGA-544: aliaserne for landsretten, familieretten og Københavns Byret gav ingen kant i kataloget og er fjernet fra læseren igen, så de 15 par med de navne står her igen. De 4 par med landsretten, som talte som manglende (LBK nr. 928 af 2019, LBK nr. 342 af 2022 og to i retsplejeloven, LBK nr. 1298 af 2025), mangler stadig: anke og kære fra én domstol til en anden er en klageinstans-kant, som læseren ikke bygger (leddenes felt `rettet`). De 10 par med familieretten og Københavns Byret er nu `alias-kant-findes` (klassen fra første måling står i `foer_rettelsen`): domstolslæseren læser navnet som byretten, og alle 10 dokumenter har en `domstolsproevelse`-kant fra `dom-byretterne`. Parret "at" i LBK nr. 680 af 2026 er væk, fordi læseren nu læser "har pligt til at føre tilsyn". Tekstindekset skærer ikke længere et dokuments klage- og tilsynssætninger af ved 80; det giver 19 nye par i retsplejeloven, som to blinde dommere har dømt 2026-12-17 (feltet `dato`): 17 er ord, der ikke er en instans, og 2 kan kun forstås af sammenhængen; ingen tæller som manglende. To af dem var dommerne uenige om (`gennemsyn`).

Rettet 2026-12-20 efter dommene over de nye kanter (målet `nye-kanter-2026-12-17`): aliasset »havnaturfonden« er fjernet igen, og parret står her med klassen `ingen-rolle` uden for tallet. "Fundet" er talt om: 1026.

| Klasse | Par af navn og dokument | Tæller som |
|---|---:|---|
| navnet er et andet navn på en node, og dokumentet har ingen kant fra den | 14 | mangler |
| navnet er en bestemt instans uden node | 7 | mangler |
| navnet er et andet navn på en node, som dokumentet har en kant fra | 17 | udenfor |
| henvisning, der kun kan forstås af sammenhængen | 146 | udenfor |
| ikke en instans (almindeligt ord, privat part, en gruppe af myndigheder) | 380 | udenfor |
| navnet er en bestemt instans, men sætningerne giver den ingen klage- eller tilsynsrolle | 1 | udenfor |

Genfinding: 1026 af 1047 (98 %).

### Bemyndigelser og tilsyn med en person, der stadig giver en kant (JGA-203 og JGA-301)

Rettelsen 2026-11-27 (JGA-203) fjernede 6 kanter på gældende dokumenter (5 klageinstans og 1 tilsyn), som kun hvilede på en bemyndigelse til at fastsætte regler om klageadgang eller på tilsyn med en dømt. Rettelsen 2026-12-17 (JGA-301) fjernede 3 mere: 2 klageinstans, der kun hvilede på "regler om adgang til at klage til X", og 1 tilsyn på "tilsyn med personer, som i henhold til dom". De 9 er "fundet". Leddene er dømt 2026-12-09 over kataloget før rettelsen 2026-12-17: de gældende klageinstans- og tilsyn-kanter, der dengang havde mindst én sætning med et ord, der tyder på en af de to fejl (62 kanter, 81 sætninger; klage: fastsætte, bestemme, bemyndige, regler om; tilsyn: dømte, indsatte, person, barnet, patient og lignende). Hver sætning er dømt. Efter rettelsen 2026-12-17 er de 3 fjernede kanter og de 10 sætninger, læseren ikke længere læser, taget ud uden ny dom; 5 kanter, hvis eneste sådanne sætning var en af dem, er dermed ude af målet, og her står 54 kanter og 71 sætninger. En kant mangler at blive fjernet, når alle dens sætninger er dømt som en af de to fejl; hviler den også på en rigtig sætning, står den ret. De 2 kanter, der mangler, går fra Forsyningstilsynet til LOV nr. 690 af 2018 og LBK nr. 1031 af 2024 og hviler kun på "regler om frister for klage til Forsyningstilsynet". De er ladt stå med vilje: begge love nævner et andet sted klage til Forsyningstilsynet, og teksten afgør ikke, om det er en klagevej (leddenes felt note).

| Klasse | Kanter | Tæller som |
|---|---:|---|
| kanten hviler kun på en bemyndigelse til at fastsætte regler om eller bestemme klageadgangen | 2 | mangler |
| kanten hviler kun på sætninger, der er forkerte af en anden grund | 1 | udenfor |
| en af sætningerne er en af de to fejl, men kanten hviler også på andre sætninger | 7 | udenfor |
| kandidatsætningerne er rigtige | 44 | udenfor |

Genfinding: 9 af 11 (82 %).

### Ændringer af en del af en indledning eller titelfodnote (JGA-202, JGA-546)

Læseren følger en ændringsforskrift, når den affatter hele indledningen eller hele titelfodnoten; det har den gjort for 97 indledninger og titelfodnoter i gældende forskrifter ("fundet"). En ændring af en del ("I indledningen indsættes efter »§ 4, stk. 4«: », § 4 a,«") læste den 2026-12-09 kun oven på en ny indledning; fra 2026-12-17 (JGA-546) sætter den også ændringen ind i forskriftens egen tekst, som den er udstedt. Her er alle de 21 ændringer af den slags, der står i en hentet, gældende ændringsforskrift under en gældende forskrift, dømt 2026-12-09 mod katalogets kanter for forskriften (`dom_a`, `dom_b`). Klasserne er ført ajour 2026-12-17 efter kataloget: to af de tre ændringer med betydning læses nu (det, kataloget læser af dem, dømmes i `aendringer-domme.jsonl`), og den tredje kan ikke læses, fordi forskriftens XML hos Retsinformation kun har metadata, så der ikke er nogen indledning at sætte ændringen ind i.

| Klasse | Ændringer | Tæller som |
|---|---:|---|
| ændring af en del af indledningen eller titelfodnoten, som ændrer hjemmel eller EU-retsakt, og som kataloget læser | 2 | fundet |
| ændring af en del af indledningen eller titelfodnoten, som ændrer hjemmel eller EU-retsakt, og som kataloget ikke har | 1 | mangler |
| ændring af en del, som ikke ændrer, hvilke love, paragraffer eller EU-retsakter der nævnes, eller som kataloget har fra en senere ændring | 14 | udenfor |
| hjemmel i en tekstanmærkning til finansloven (tælles ikke i evalueringen) | 1 | udenfor |
| ikke forskriftens indledning eller titelfodnote (bilag, fodnote til en paragraf) | 3 | udenfor |

Genfinding: 99 af 100 (99 %).

### Veje til domstolen, læseren ikke finder (JGA-204 og JGA-205)

Populationen er de paragraffer i gældende hoveddokumenter, som kataloget ikke har nogen `domstolsproevelse`-kant fra, og som har en sætning, der nævner en domstol (domstolene, retten, byretten, landsretten, boligretten og andre) sammen med et ord for at bringe en sag for den (indbringe, prøve, forelægge, anlægge, søgsmål, sagsanlæg, stævning, påkende): 729 sætninger i 545 paragraffer. Udtaget er 100 af sætningerne; en paragraf med flere sådanne sætninger trækkes derfor lettere, så skønnet er til den høje side. "Fundet" er de 195 paragraffer, de gældende kanter er læst fra. En sætning, der kun kræver klageadgangen udnyttet først ("kan ikke indbringes for domstolene, før …"), har dommerne regnet som en frist; den er ingen af typens fire kendetegn (bestemt domstol, frist, krav om indbringelse, pligt for myndigheden), læseren udelader den med vilje, og den står her uden for tallet. Læseren er rettet efter målingen (2026-12-17, JGA-545): de seks paragraffer, der manglede, giver nu alle en kant og står som fundet (klassen `vej-fundet`; `laeser` på hver sætning siger, hvad læseren nu gør ved den, og `kant_fra`, hvilken domstol kanten går fra). Rettelsen gav i alt kanter fra 25 paragraffer mere i gældende dokumenter (220 mod 195), mod de omkring 35, målingen skønnede manglede; tallet 230 nedenfor er de 195 plus udtagets seks ganget op og er et skøn. Udtaget har ingen manglende tilbage, men det er målt på de led, læseren er rettet efter: intervallet siger, hvad udtaget kan bære, ikke at de andre ordlyde i populationen er fundet. En ny uafhængig måling kræver et nyt udtag. Retsplejelovens § 783 står stadig som ingen særlig vej efter den dømte sætning; paragraffen har nu en kant fra stk. 4 (politiet skal senest inden 24 timer forelægge sagen for retten), som ikke var den dømte sætning.

| Klasse | Paragraffer | Tæller som |
|---|---:|---|
| paragraffen giver en særlig vej til domstolen, og læseren finder den efter rettelsen 2026-12-17 (JGA-545) | 6 | fundet |
| kræver kun, at klageadgangen er udnyttet, før sagen kan gå til domstolene | 3 | udenfor |
| ingen særlig vej (almindelig adgang, anke af en dom, straffesag, privat tvist, rettens egen sagsbehandling) | 85 | udenfor |

Udtaget er 94 af 545 paragraffer (frø 20261209). De 0 manglende svarer til omkring 0 i hele populationen (95 %-interval 0-21). Med de 230 fundne er genfindingen omkring 100 % (92-100 %).

### Domstolsprøvelse, registry'et mangler (JGA-205)

Registry'et havde 26 `domstolsproevelse`-kanter fra en domstol til en instans, da målet blev målt 2026-12-09 ("fundet"). Kataloget havde da 94 gældende kanter af typen fra dokumenternes bestemmelser (98 den 2026-12-17); 31 af dem navngiver den instans, hvis afgørelse kan indbringes, og de giver 20 par af domstol og instans. 5 af parrene stod i registry'et; de 15 andre er dømt mod bestemmelsernes tekst. De 14 par, dommene gav, er lagt i registry'et 2026-12-17 (JGA-543) med ordrette citater, som `populate.py apply` har genfundet i de gældende tekster (`raw/populate/2026-12-17-jga-543.json` og `.kontrol.json`), så registry'et nu har 40 kanter. Tallet er derfor målt på de par, kanterne er tilføjet efter. Målet ser kun de instanser, katalogets læser har fundet i hentede tekster, og viser ikke, at 40 er alle.

| Klasse | Par af domstol og instans | Tæller som |
|---|---:|---|
| en lov giver en særlig vej til domstolen for instansens egne afgørelser, og registry'et har fået kanten 2026-12-17 (JGA-543) | 14 | fundet |
| teksten giver ikke den vej for instansens egne afgørelser | 1 | udenfor |

Genfinding: 40 af 40 (100 %).

### Klage-, tilsyns- og domstolsprøvelseskanter efter senere ændringer

394 gældende kanter fra dokumenternes bestemmelser stod 2026-12-09 på en forskrift, der er ændret siden (`senere_aendret_ved`), af i alt 331 ændringsforskrifter. Tekstlaget havde 158 af dem; resten er hentet til målingen og ligger ikke i tekstlaget (JGA-300). Læseren følger kun et navneskift gennem hele forskriften (`omdoebt_ved`). For 153 kanter nævner mindst én ændring kantens paragraf, instansens navn i et citat, hele forskriften ("Overalt i loven") eller et kapitel, der ophæves eller affattes; de er alle dømt mod ændringernes ordlyd. Af de 241 andre er 30 trukket (frø 20261209) og dømt mod samtlige ændringer under forskriften som kontrol af det filter: 30 er uændrede. De 11 kanter, dommerne fandt forældede, er bagefter efterprøvet af en agent, der skulle modbevise dem mod lovteksterne: 10 holder, og 1 er rettet fra ophævet til en anden instans (feltet `efterproevet`). Første måling: kataloget havde fulgt 11 af de 22 kanter, ændringerne har flyttet eller ophævet (50 %).

Rettet 2026-12-17 (JGA-547): de 11 forældede kanter er fjernet fra kataloget efter en liste, der føres i hånden (`raw/populate/2026-12-17-foraeldede-kanter.tsv`, hver række med ændringsforskriften som kilde), og leddenes klasse er sat efter kataloget, som det er nu; klassen fra første måling står i feltet `foer_rettelsen`. Under rettelsen blev en 12. forældet kant fundet blandt de 241, filteret sorterede fra: `naevn-erhvervsankenaevnet|klageinstans|lta-2011-456` står på den lov, lov nr. 597 af 2013 ophæver i sin helhed, og filteret ser ikke en ophævelse, der står i en anden lovs egne bestemmelser. Den kant blev læst mod lovteksten af én agent og rettet på samme måde. To blinde dommere fik den 2026-12-17: én fandt den forældet, én kunne ikke afgøre det, fordi teksterne ikke viser, at lovbekendtgørelse nr. 333 af 2013 er lov nr. 456 af 2011. Rækken var derfor ude af listen fra 2026-12-20. Den er sat ind igen 2026-12-25 (JGA-623), efter at det er afklaret, at lovbekendtgørelse nr. 333 af 2013 bekendtgør loven, så alle tre kanter på loven er fjernet fra kataloget. Leddet er ikke dømt på ny og har stadig klassen `kan-ikke-afgoeres` uden for tallet (dommene står i målet `nye-kanter-2026-12-17`). "Fundet" er nu de kanter, hvor kataloget har fulgt et navneskift, og dem, listen har rettet, så kataloget ikke længere giver en instans en rolle, den ikke har. En kant mangler, når rollen ligger hos en anden instans, som kataloget ikke har kanten fra. Tallet er til den pæne side: listen er skrevet efter netop denne måling og retter kun de kanter, målingen har set, filteret har mindst ét hul (en lov, en anden lov ophæver i sin helhed), og kontrollen af 30 fangede det ikke.

Rettet 2026-12-17: 3 led pegede på kanter, læseren siden har fjernet af en anden grund end en ændring: `sty-klimadatastyrelsen|klageinstans|lta-2022-958` (JGA-301: sætningen er en bemyndigelse) og `naevn-taksationskommissionen|klageinstans|lta-2024-1230` og `naevn-taksationsmyndighederne|klageinstans|lta-2024-572` (JGA-544: det er et erstatningsspørgsmål, der indbringes i første instans). De har nu klassen `kant-fjernet` og er uden for tallet, som de var som `ikke-beroert` (`foer_rettelsen`).

Rettet 2026-12-20 (JGA-300): ændringsforskrifterne er nu hentet til tekstlaget. Med lov nr. 640 af 2024 i tekstlaget følger læseren selv navneskiftet i forbrugerklageloven (lov nr. 524 af 2015): kanten går fra Nævnenes Hus (§ 9, `omdoebt_ved`), rækken er slettet fra listen over forældede kanter (10 rækker i 8 dokumenter), og leddet har klassen `foelger`. Byggeloven (LBK nr. 1178 af 2016) mangler stadig kanten fra Nævnenes Hus: lov nr. 1711 af 2018 er hentet, men ændrer kun navnet i § 23, stk. 1, og § 24, stk. 1, og læseren følger kun et navneskift gennem hele loven. To blinde dommere har dømt den nye kant på forbrugerklageloven (`aendringer-domme.jsonl`): navneskiftet er fulgt rigtigt, men begge finder, at § 9 er en forbrugers klage over en erhvervsdrivende i første instans og ikke en klage over en afgørelse. Det gjaldt også kanten fra Konkurrence- og Forbrugerstyrelsen før navneskiftet; det er en kendt læserfejl og ikke en følge af ændringen, så leddet tæller her som fulgt.

Rettet 2026-12-20 (JGA-554): læseren følger nu også et navneskift i nævnte paragraffer og læser ikrafttræden for hver ændring for sig. Lov nr. 1711 af 2018 § 35, nr. 1 (»I § 23, stk. 1, og § 24, stk. 1, ændres »statsforvaltningen« til: »Nævnenes Hus««, i kraft 1. januar 2019) flytter derfor byggelovens klagekant: den går fra Nævnenes Hus (§ 24, `omdoebt_ved`), rækken er slettet fra listen over forældede kanter (9 rækker i 7 dokumenter), og leddet har klassen `foelger`. Ingen af de 22 kanter, ændringerne har flyttet eller ophævet, mangler nu.

| Klasse | Kanter | Tæller som |
|---|---:|---|
| kataloget har fulgt et navneskift, og teksten giver nu den instans rollen | 13 | fundet |
| bestemmelsen er ophævet eller giver ikke længere instansen rollen; kanten er fjernet efter listen over forældede kanter | 7 | fundet |
| rollen ligger nu hos en anden instans; den gamle kant er fjernet efter listen, og kataloget har kanten fra den nye instans | 2 | fundet |
| bestemmelsen giver stadig samme instans rollen | 131 | udenfor |
| ingen ændring nævner paragraffen, instansen, hele forskriften eller kapitlet | 237 | udenfor |
| kan ikke afgøres | 1 | udenfor |
| læseren har siden fjernet kanten, fordi sætningen ikke giver instansen rollen; ændringerne er uden betydning for den | 3 | udenfor |

Genfinding: 22 af 22 (100 %).

### Ændringsforskrifter uden tekst: ændret indledning eller titelfodnote (JGA-300)

Læseren kan kun følge en ændringsforskrift, tekstlaget har. Populationen er de 1642 gældende ændringsforskrifter uden tekst, der ændrer en gældende hovedforskrift i Lovtidende A. Udtaget er hentet til målingen (ikke lagt i tekstlaget) og læst med katalogets egen læser (`eksport.indsat`); 5 af dem har ingen brødtekst hos Retsinformation. De 20 hele nye indledninger og titelfodnoter, kataloget ville læse med teksten (forskriften er gældende, datoen stemmer, ændringen er trådt i kraft, og ingen senere hentet ændring afløser den), og de 12 ændringer af en del er dømt mod det, kataloget viser for forskriften i dag. En ændring har betydning, når kataloget efter den skulle vise en anden hjemmel (lov eller paragraf) eller en anden gennemført EU-retsakt. Tekstlaget har teksten til 1673 af 9026 gældende hovedforskrifter, og de fleste ændringsforskrifter uden tekst ændrer en forskrift, der heller ikke selv har tekst. For sådan en forskrift har kataloget som regel hverken paragrafnumre fra indledningen eller titelfodnotens EU-retsakter, heller ikke som forskriften blev udstedt; det er et hul i tekstlaget, ikke en ændring, læseren har overset, og står uden for tallet. En ændringsforskrift mangler kun, når ændringen har betydning for en forskrift, tekstlaget har. "Fundet" er de 81 ændringsforskrifter, kataloget har læst en indledning eller titelfodnote fra for en forskrift med tekst (yderligere 6 for en forskrift uden); de er ikke dømt for betydning, så genfindingen er til den pæne side. Af de 66 ændringsforskrifter med brødtekst, der efter læseren ikke rører indledning eller titelfodnote, har en agent læst 19 i fuld tekst for at modbevise det; alle holder.

Hentet 2026-12-17 til 2026-12-20 (JGA-300): ændringsforskrifterne er nu i tekstlaget (trinnet `aendring` i `tekst.py plan`, 2.344 af 2.344 dokumenter), så populationen af ændringsforskrifter uden tekst findes ikke længere. Af de 2.164 gældende ændringsforskrifter, kataloget fører som ændring af en gældende forskrift i Lovtidende A, har 1.978 brødtekst, 185 har kun metadata hos Retsinformation, og 1 er ikke hentet (BEK nr. 693 af 2021 ændrer en ophævelsesbekendtgørelse og er ikke i trinnet). Tallet nedenfor er målingen 2026-12-09 og er ikke regnet om; der er ikke trukket et nyt udtag. Leddene i udtaget er set efter i kataloget 2026-12-20, uden dommere, mod kanternes bestemmelser og EU-retsakter (feltet `efter_hentning`). De 2 led, der manglede for en forskrift med tekst, mangler stadig, nu af en anden grund end manglende tekst: lov nr. 1643 af 2025 sætter en del af sig selv i kraft senere (1. januar 2028), og læseren læser ikrafttrædelsen for hele ændringsforskriften; lov nr. 710 af 2025 lader ministeren fastsætte ikrafttrædelsen. Af de 17 led, hvis ændring havde betydning for en forskrift uden egen tekst, læses 15 nu (klassen `laest-efter-hentning`; i 2 af dem, BEK nr. 909 af 2017 og BEK nr. 2434 af 2021, læser kataloget en senere affattelse af samme indledning), og 2 læses ikke (`ikke-laest-efter-hentning`: BEK nr. 1500 af 2023 og BEK nr. 886 af 2026 ændrer en del af en indledning, tekstlaget ikke har). Begge klasser står uden for tallet, som leddene gjorde før (`foer_hentning`). Om det læste er rigtigt, er dømt i `aendringer-domme.jsonl`: 14 af de 15 forskrifter er rigtige, og den 15. (BEK nr. 422 af 2016) er rettet efter dommen.

| Klasse | Ændringsforskrifter | Tæller som |
|---|---:|---|
| ændrer indledningen eller titelfodnoten i en forskrift med tekst i tekstlaget, så hjemmel eller EU-retsakt ændres, og kataloget viser det ikke | 2 | mangler |
| ændrer en indledning eller titelfodnote uden at ændre hjemmel eller EU-retsakt, eller kataloget viser allerede det nye | 7 | udenfor |
| affatter en hel indledning eller titelfodnote, men datoen stemmer ikke, ændringen er ikke i kraft eller er afløst, eller forskriften er ikke gældende | 3 | udenfor |
| Retsinformation har ingen brødtekst til ændringsforskriften | 5 | udenfor |
| rører hverken indledning eller titelfodnote | 66 | udenfor |
| ændringen havde betydning for en forskrift uden egen tekst i tekstlaget; ændringsforskriften er hentet (JGA-300), og kataloget læser nu ændringen eller en senere affattelse af samme tekst | 15 | udenfor |
| ændringen har betydning for en forskrift uden egen tekst i tekstlaget; ændringsforskriften er hentet (JGA-300), men kataloget kan ikke læse ændringen | 2 | udenfor |

Udtaget er 100 af 1642 ændringsforskrifter (frø 20261209). De 2 manglende svarer til omkring 33 i hele populationen (95 %-interval 9-115). Med de 81 fundne er genfindingen omkring 71 % (41-90 %).

### Nye klage-, tilsyns- og domstolsprøvelseskanter efter rettelserne 2026-12-17 (præcision, ikke genfinding)

Tallet her er præcision, ikke genfinding: hvor mange af de nye læsninger, der er rigtige. Det siger intet om, hvad læseren går glip af. Ordene i tabellen passer derfor kun halvt: "fundet" er de rigtige, og "mangler" er de forkerte, der stadig står i kataloget.

Leddene er alle de steder, hvor kataloget efter rettelserne 2026-12-17 (JGA-301, 543, 544, 545, 546, 547 og gennemgangen af dem) har en klageinstans-, tilsyn- eller domstolsprøvelseskant fra en paragraf, som det ikke havde ved målingen 2026-12-09 (commit 31bb679d3): 86 paragraffer på 62 kanter (47 nye kanter med 57 paragraffer og 29 nye paragraffer på 15 ældre kanter). Dertil 8 paragraffer, læseren ikke længere giver en kant fra, og 1 række i listen over forældede kanter. To sprogmodeller har dømt hvert led for sig 2026-12-17 mod sætningerne og hele paragraffen (en Haiku-agent og en agent på sessionens hovedmodel; `dom_a`, `dom_b`); de var enige om 89 af de 95 led, og de 6 andre er afgjort ved gennemsyn mod teksten (`gennemsyn`, med grunden på dansk). Hvor dommerne er enige, er `grund` dommer B's egen, på engelsk.

Som dømt: 71 rigtige, 13 forkerte og 2 uafgjorte af 86, altså 71 af 84 afgjorte (85 %). Rettet 2026-12-20: 9 af de forkerte er væk (7 ved en smal regel i læseren, `eksport.ANDET_END_KLAGE`: en ansøgning om ankebevilling, en kopi, en udlejers opsigelse, en oplysningspligt og en anden lovs klagevej er ikke en klage til instansen; 2 ved at aliasset »havnaturfonden« er fjernet). Kataloget tabte ingen anden paragraf ved det. De 4 forkerte, der står, er kendte læserfejl uden en smal regel (feltet `rettet` siger hvorfor), og de 2 uafgjorte står som tvivlsomme. Tallet nedenfor er efter rettelsen. Alle 8 fjernelser er dømt rigtige. Rækken i listen over forældede kanter (Erhvervsankenævnet, lov nr. 456 af 2011) blev ikke bekræftet af begge dommere og blev taget ud af listen; den er sat ind igen 2026-12-25 (JGA-623), efter at det er afklaret, at lovbekendtgørelse nr. 333 af 2013 bekendtgør loven. De 19 nye par af et ukendt navn og retsplejeloven, som dommerne fik samtidig, står i målet `instansnavn`.

Forbehold: leddene er netop de læsninger, rettelserne tilføjede, ikke et tilfældigt udtag af kataloget, og rettelsen 2026-12-20 er skrevet efter disse domme, så tallet efter rettelsen er til den pæne side.

| Klasse | Paragraffer på kanter | Tæller som |
|---|---:|---|
| ny paragraf på en kant, som dommerne finder rigtig | 71 | fundet |
| dømt forkert og står stadig i kataloget (kendt læserfejl) | 4 | mangler |
| dømt forkert; læseren giver den ikke længere efter rettelsen 2026-12-20 | 9 | udenfor |
| kan ikke afgøres af teksten; står i kataloget som tvivlsom | 2 | udenfor |
| paragraf, læseren ikke længere giver kanten fra; dommerne finder fjernelsen rigtig | 8 | udenfor |
| række i listen over forældede kanter, som dommerne ikke begge bekræfter; rækken er taget ud | 1 | udenfor |

Præcision: 71 af 75 (95 %).

### Klage- og tilsynskanter på gældende dokumenter, næsten alle uden en tidligere dom (præcision, ikke genfinding)

Tallet her er præcision, ikke genfinding: "fundet" er de rigtige kanter, og "mangler" er de forkerte, der står i kataloget.

Leddene er 581 klageinstans- og tilsyn-kanter fra gældende dokumenters egne bestemmelser (251 og 330), ikke et udtag: alle dem, der hverken er med i stikprøven, i målene `nye-kanter-2026-12-17` og `kant-efter-aendring` eller i dommene over læserens rettelser. 560 af dem har ingen tidligere dom. De 21 andre (17 og 4) er dømt igen: 16 har også en dom i målet `bemyndigelse-persontilsyn` og 5 i `aendringer-domme.jsonl`. 20 af de 21 fik samme dom som før, også Nævnenes Hus i LOV nr. 524 af 2015, som var dømt forkert i forvejen. Den sidste fik den modsatte dom: Arbejdsmiljøklagenævnet i BEK nr. 25 af 2026, § 1, er dømt rigtig af begge dommere i `bemyndigelse-persontilsyn` og forkert af begge dommere og gennemsynet her, fordi nævnets forretningsorden henviser til anden lovgivning for klageadgangen. Tallet nedenfor følger den nye dom; efter den gamle er klageinstans 234 af 251 i stedet for 233. To sprogmodeller har dømt hvert led for sig, blinde for hinanden, kun mod teksten på leddet (`dom_a`, `dom_b`; hvilke modeller er ikke noteret). Et gennemsyn har den endelige dom (`gennemsyn`): det har læst alle led, hvor de ikke begge sagde rigtig, og omkring fem af de øvrige i hvert bundt på 25-30 led. På resten er den endelige dom de to dommeres fælles. Intet menneske har set dommene efter. De to dommere var uenige om 11 led. Den afgørende myndighed er dømt for sig på de 120 klageinstans-kanter, der har en (`afgoerelse`): 120 rigtige, 0 forkerte.

En kant er rigtig, når mindst én af dens bestemmelser bærer den: at en myndigheds afgørelser kan påklages til instansen, eller at instansen fører tilsyn med, at reglerne overholdes. En bemyndigelse til at fastsætte regler, domstolsprøvelse, en ren frist-, gebyr- eller kompetenceregel og en tvist mellem private er ikke en klagevej. De forkerte kanter står i `raw/populate/2026-12-25-eval-forkerte-kanter.json` med sætningen og et forslag til læseren pr. klasse; læseren er rettet bagefter samme dag, se målet `laeserens-rettelser-2026-12-25`, og tallet her er fra før.

Forbehold: 222 andre gældende klage- og tilsynskanter (125 og 97) er ikke dømt her, fordi de står i målet `kant-efter-aendring`; det siger, om en senere ændring har flyttet rollen, og ikke, om læseren har læst sætningen rigtigt. Kun 30 af dem har også en dom over læsningen (18 i `bemyndigelse-persontilsyn` og 12 i `aendringer-domme.jsonl`). De er dømt bagefter i målet `kanter-med-aendringsdom-2026-12-25`. Grænsen er ikke trukket ens overalt: gebyrreglen for Jernbanenævnet (LBK nr. 1091 af 2023) er dømt rigtig i stikprøven, mens den tilsvarende regel for Energiklagenævnet (BEK nr. 568 af 2026) er dømt forkert her.

| Klasse | Kanter | Tæller som |
|---|---:|---|
| rigtig | 553 | fundet |
| klage over en virksomheds forhold eller en tvist mellem private læst som klage over en myndigheds afgørelse | 13 | mangler |
| omtale af et tilsyn, dokumentet ikke selv giver (en relativ- eller bisætning, et gebyr, et anvendelsesområde) | 8 | mangler |
| klageorganets egen forretningsorden siger, hvilke klager det behandler, og henviser til anden lovgivning for klageadgangen | 2 | mangler |
| fremgangsmåde eller gebyr for en klage, som bestemmelsen forudsætter, men ikke giver | 2 | mangler |
| et andet organ med samme korte navn | 1 | mangler |
| oplysninger, der er nødvendige for et tilsyn efter andre regler | 1 | mangler |
| kontrol som led i behandlingen af én ansøgning | 1 | mangler |

| Lag | Kanter i kataloget | Dømt | Rigtige | Forkerte | Præcision | 95 %-interval |
|---|---:|---:|---:|---:|---:|---:|
| klageinstans | 251 | 251 | 233 | 18 | 92,8 % | 89,0-95,4 % |
| tilsyn | 330 | 330 | 320 | 10 | 97,0 % | 94,5-98,3 % |

Vægtet efter populationen er præcisionen 95,2 % (95 %-interval 93,0-96,5 %). Vægtene: klageinstans 43,2 %, tilsyn 56,8 %.

### Henvisninger fra gældende dokumenter, pr. læsemetode (præcision, ikke genfinding)

Tallet her er præcision, ikke genfinding: "fundet" er de rigtige kanter, og "mangler" er de forkerte, der står i kataloget. Det er første gang, præcisionen af `henviser_til` er målt.

Populationen er de 17492 `henviser_til`-kanter, der går fra gældende dokumenter med hentet tekst, og som er læst af teksten eller titlen. Kanterne fra Retsinformations egne felter (metode `retsinformation-eksport`) er ikke med. Udtaget er stratificeret: op til 40 pr. læsemetode (frø 20261225), så også de sjældne metoder kan måles. Et samlet tal skal derfor vægtes med metodens andel af populationen; det rå forhold mellem rigtige og forkerte i udtaget siger ikke noget om kataloget.

To sprogmodeller har dømt hvert led for sig, blinde for hinanden, kun mod teksten på leddet (`dom_a`, `dom_b`; hvilke modeller er ikke noteret). Et gennemsyn har den endelige dom (`gennemsyn`): det har læst alle led, hvor de ikke begge sagde rigtig, og omkring fem af de øvrige i hvert bundt på 25-30 led. På resten er den endelige dom de to dommeres fælles. Intet menneske har set dommene efter. De to dommere var uenige om 2 led. En henvisning er rigtig, når teksten nævner netop det dokument med nummer og dato, eller når den nævner loven kun ved navn, og kanten går til den version, der gjaldt ved udstedelsen.

Metoderne: `nr` og `nr+dato` er nummer og dato i teksten, `kort` lovens korte navn ("retsplejeloven"), `lovom` "lov om …", `titel-navnematch` navnet i en ændrings- eller ikrafttrædelsesforskrifts titel, `tekst-regex` EU-retsakter og `xml-tekst` nummer og dato i den hentede tekst; et plus betyder, at flere metoder fandt samme kant.

Forbehold: Hvor loven kun er nævnt ved navn, fik dommerne listen over lovens versioner fra kataloget. Er loven afløst af en ny hovedlov, som kataloget ikke kobler til den gamle, kan de ikke se fejlen, så præcisionen for `kort` og `lovom` er til den pæne side. Det er sket mindst én gang: henvisningen fra LOV nr. 2616 af 2021 til LBK nr. 60 af 1986 (bogføringsloven) er dømt rigtig, men kataloget har den senere LBK nr. 648 af 2006 af bogføringsloven. Dommen er ikke ændret.

| Klasse | Henvisninger | Tæller som |
|---|---:|---|
| rigtig | 385 | fundet |
| loven er rigtig, men kanten går til en ældre version end den, der gjaldt ved udstedelsen | 13 | mangler |
| teksten nævner en anden version af loven med nummer og dato | 2 | mangler |
| et andet dokument med samme eller næsten samme navn | 2 | mangler |
| nummer og dato passer, men teksten nævner en anden dokumenttype | 1 | mangler |

| Lag | Henvisninger i kataloget | Dømt | Rigtige | Forkerte | Præcision | 95 %-interval |
|---|---:|---:|---:|---:|---:|---:|
| xml-tekst | 8835 | 40 | 39 | 1 | 97,5 % | 87,1-99,6 % |
| titel-navnematch | 2503 | 40 | 36 | 4 | 90,0 % | 76,9-96,0 % |
| lovom | 2392 | 40 | 35 | 5 | 87,5 % | 73,9-94,5 % |
| nr+dato | 1579 | 40 | 40 | 0 | 100,0 % | 91,2-100,0 % |
| tekst-regex | 910 | 40 | 40 | 0 | 100,0 % | 91,2-100,0 % |
| kort | 658 | 40 | 32 | 8 | 80,0 % | 65,2-89,5 % |
| nr | 314 | 40 | 40 | 0 | 100,0 % | 91,2-100,0 % |
| lovom+nr | 217 | 40 | 40 | 0 | 100,0 % | 91,2-100,0 % |
| kort+nr | 41 | 40 | 40 | 0 | 100,0 % | 91,2-100,0 % |
| kort+lovom | 34 | 34 | 34 | 0 | 100,0 % | 89,8-100,0 % |
| kort+lovom+nr | 9 | 9 | 9 | 0 | 100,0 % | 70,1-100,0 % |

Vægtet efter populationen er præcisionen 94,8 % (95 %-interval 88,9-96,5 %). Vægtene: xml-tekst 50,5 %, titel-navnematch 14,3 %, lovom 13,7 %, nr+dato 9,0 %, tekst-regex 5,2 %, kort 3,8 %, nr 1,8 %, lovom+nr 1,2 %, kort+nr 0,2 %, kort+lovom 0,2 %, kort+lovom+nr 0,1 %.

### Klage- og tilsynskanter, der kun var dømt for, om en senere ændring flyttede rollen (præcision, ikke genfinding)

Tallet her er præcision, ikke genfinding: "fundet" er de rigtige kanter, og "mangler" er de forkerte, der stod i kataloget.

Leddene er de 222 klageinstans- og tilsyn-kanter fra gældende dokumenters egne bestemmelser (125 og 97), som ikke er med i målet `kanter-uden-dom-2026-12-25`, fordi de står i målet `kant-efter-aendring`. Den dom siger kun, om en senere ændring har flyttet rollen, og ikke, om læseren har læst sætningen rigtigt. 30 af dem havde også en dom over læsningen (18 i `bemyndigelse-persontilsyn` og 12 i `aendringer-domme.jsonl`), og ingen af de domme er modsagt her: 23 var dømt rigtige og 2 forkerte som her, og for 5 var kun enkelte af kantens sætninger dømt.

To sprogmodeller har dømt hvert led for sig, blinde for hinanden, kun mod teksten på leddet (`dom_a`, `dom_b`; hvilke modeller er ikke noteret), og et gennemsyn har den endelige dom (`gennemsyn`). Gennemsynet har læst de 13 led, hvor de ikke begge sagde rigtig, og 35 af de 209 andre; på resten er den endelige dom de to dommeres fælles. Intet menneske har set dommene efter. De to dommere var uenige om 3 led. Den afgørende myndighed er dømt for sig på de 63 klageinstans-kanter, der har en (`afgoerelse`): 63 rigtige, 0 forkerte.

Kravene til en rigtig kant er dem i `kanter-uden-dom-2026-12-25`. Tallet er kataloget, som det stod før rettelserne 2026-12-25. Alle 7 kanter i klassen klage over en virksomhed eller tvist mellem private er siden fjernet af læserens regel. De 3 andre forkerte står: Konkurrenceankenævnets egen bekendtgørelse (BEK nr. 496 af 2021), fordi det ikke er afgjort, om et nævns egen forretningsorden er en klagevej, og "regler om frister for klage til Forsyningstilsynet" (LOV nr. 690 af 2018 og LBK nr. 1031 af 2024; de to domme har hver sin klasse for den samme ordlyd). De forkerte kanter står i `raw/populate/2026-12-25-eval-forkerte-kanter.json`.

De to led, der ikke kan afgøres, er tilsyn, som kun er nævnt i en bemyndigelse til en minister (LBK nr. 2166 af 2021 og LBK nr. 544 af 2026).

| Klasse | Kanter | Tæller som |
|---|---:|---|
| rigtig | 210 | fundet |
| klage over en virksomheds forhold eller en tvist mellem private læst som klage over en myndigheds afgørelse | 7 | mangler |
| klageorganets egen forretningsorden siger, hvilke klager det behandler, og henviser til anden lovgivning for klageadgangen | 1 | mangler |
| fremgangsmåde eller gebyr for en klage, som bestemmelsen forudsætter, men ikke giver | 1 | mangler |
| klagevejen er kun nævnt i en bemyndigelse til at fastsætte regler om klage eller klagefrister | 1 | mangler |
| kan ikke afgøres af teksten | 2 | udenfor |

| Lag | Kanter i kataloget | Dømt | Rigtige | Forkerte | Præcision | 95 %-interval |
|---|---:|---:|---:|---:|---:|---:|
| klageinstans | 125 | 125 | 115 | 10 | 92,0 % | 85,9-95,6 % |
| tilsyn | 97 | 95 | 95 | 0 | 100,0 % | 96,1-100,0 % |

Vægtet efter populationen er præcisionen 95,5 % (95 %-interval 91,7-97,5 %). Vægtene: klageinstans 56,3 %, tilsyn 43,7 %.

### Læserens rettelser 2026-12-25: blev kataloget rigtigere? (præcision for ændringerne, ikke genfinding)

Tallet her er præcision for selve rettelsen, ikke for kataloget: "fundet" er de ændringer, der gjorde kataloget rigtigere, og "mangler" er dem, der gjorde det dårligere. Rigtige og forkerte i tabellen pr. lag er altså ændringer og ikke kanter.

Læseren og kataloget fik 2026-12-25 en regel for hver klasse af fejl i målene `kanter-uden-dom-2026-12-25` og `henviser-til-2026-12-25`. Den første udgave ændrede 4.244 kanter, og 146 af ændringerne er dømt her: alle, der fjernede en klage- eller tilsynskant, en kant med en anden versions nummer eller en kant til en forkert type, og et udtag af de andre (frø 20261226). For en kant, der gik til et nyt dokument, er den nye kant dømt; for en fjernet er den gamle. En ændring er bedre, når den nye kant er rigtig eller den fjernede forkert, og værre omvendt. Kanter, der stod i forvejen og kun fik antallet af omtaler lagt til, er ikke talt med.

Udtaget for `version-navn` og `samme-navn, titel` er kun trukket blandt de kanter, hvis dokument er hentet med tekst (307 af 3.932 og 54 af 243), for dommerne skal have en tekst at dømme mod; kolonnen "Ændrede kanter i kataloget" er dem, der er trukket fra. De 3.814 andre er ikke dømt, og tallet siger ikke noget om dem.

| Regel | Ændrede kanter i alt | Trukket fra | Dømt | Bedre | Værre | Uklare | Reglen efter dommene |
|---|---:|---:|---:|---:|---:|---:|---|
| version-navn | 3.932 | 307 | 69 | 62 | 2 | 5 | snævret ind; 3.800 kanter ændret |
| samme-navn, kort navn | 32 | 32 | 20 | 10 | 0 | 10 | uændret |
| samme-navn, titel | 243 | 54 | 20 | 20 | 0 | 0 | uændret |
| version-nummer | 9 | 9 | 9 | 9 | 0 | 0 | uændret |
| forkert-type | 2 | 2 | 2 | 2 | 0 | 0 | uændret |
| klage-over-privat | 14 | 14 | 14 | 14 | 0 | 0 | rettet; 22 kanter fjernet |
| samme-navn, klageinstans | 1 | 1 | 1 | 1 | 0 | 0 | uændret |
| frist-eller-klageberettigelse | 1 | 1 | 1 | 0 | 1 | 0 | taget ud; kanten er tilbage |
| henvisning-til-andet-tilsyn | 8 | 8 | 8 | 8 | 0 | 0 | snævret ind; de samme 8 fjernet |
| til-brug-for-tilsyn | 2 | 2 | 2 | 2 | 0 | 0 | uændret |

De tre ændringer, der gjorde det værre, er trukket tilbage. To var `version-navn`: en lovbekendtgørelse, der nævner sin forgænger med nummer, mistede den kant, og en kant læst af titlen på en ikrafttrædelsesanordning (nr. 1325 af 2019) blev flyttet fra den lov, titlen nævner ved dens gamle navn, til en senere lovbekendtgørelse med et nyt navn. Den tredje var `frist-eller-klageberettigelse`: samme sætning (LOV nr. 468 af 2025 § 17) er dømt forkert i `kanter-uden-dom-2026-12-25` og rigtig her, og så er der ikke grundlag for en regel. Alle 128 ændringer, der er dømt bedre, står stadig.

De 15 uklare: 10 af `samme-navn, kort navn`, fordi dokumentets tekst ikke er hentet, og dommerne kun havde en maskinel optælling af lovnavnet (7 andre dømt på samme optælling er dømt bedre), og 5 af `version-navn`, fordi teksten bruger et ældre eller kortere navn end titlen på den lov, kanten går til. Fire af de fem går til tilbudsloven: kataloget har navnet i teksten som titlen på LOV nr. 338 af 2005 og de to som samme lov, men dommen er ikke ændret.

To sprogmodeller har dømt hvert led for sig, blinde for hinanden og for, hvad reglen havde gjort (`dom_a`, `dom_b`; hvilke modeller er ikke noteret), og et gennemsyn har den endelige dom (`gennemsyn`): det har læst de 60 led, hvor de ikke begge sagde rigtig, og 13 af de 86 andre. De var uenige om 23 led. Intet menneske har set dommene efter. De udvidelser af `klage-over-privat`, der kom bagefter, fjernede 8 kanter mere: 6 er dømt forkerte i målet `kanter-med-aendringsdom-2026-12-25`, og 2 fra historiske love er ikke dømt.

| Klasse | Ændrede kanter | Tæller som |
|---|---:|---|
| bedre: den nye kant er rigtig, eller den fjernede var forkert | 128 | fundet |
| værre: den nye kant er forkert, eller den fjernede var rigtig; alle er trukket tilbage | 3 | mangler |
| uklar: teksten på leddet afgør det ikke | 15 | udenfor |

| Lag | Ændrede kanter i kataloget | Dømt | Rigtige | Forkerte | Præcision | 95 %-interval |
|---|---:|---:|---:|---:|---:|---:|
| version-navn | 307 | 64 | 62 | 2 | 96,9 % | 89,3-99,1 % |
| samme-navn, kort navn | 32 | 10 | 10 | 0 | 100,0 % | 72,2-100,0 % |
| samme-navn, titel | 54 | 20 | 20 | 0 | 100,0 % | 83,9-100,0 % |
| version-nummer | 9 | 9 | 9 | 0 | 100,0 % | 70,1-100,0 % |
| forkert-type | 2 | 2 | 2 | 0 | 100,0 % | 34,2-100,0 % |
| klage-over-privat | 14 | 14 | 14 | 0 | 100,0 % | 78,5-100,0 % |
| samme-navn, klageinstans | 1 | 1 | 1 | 0 | 100,0 % | 20,7-100,0 % |
| frist-eller-klageberettigelse | 1 | 1 | 0 | 1 | 0,0 % | 0,0-79,3 % |
| henvisning-til-andet-tilsyn | 8 | 8 | 8 | 0 | 100,0 % | 67,6-100,0 % |
| til-brug-for-tilsyn | 2 | 2 | 2 | 0 | 100,0 % | 34,2-100,0 % |

Vægtet efter populationen er præcisionen 97,5 % (95 %-interval 91,3-99,2 %). Vægtene: version-navn 71,4 %, samme-navn, kort navn 7,4 %, samme-navn, titel 12,6 %, version-nummer 2,1 %, forkert-type 0,5 %, klage-over-privat 3,3 %, samme-navn, klageinstans 0,2 %, frist-eller-klageberettigelse 0,2 %, henvisning-til-andet-tilsyn 1,9 %, til-brug-for-tilsyn 0,5 %.

## Forbehold

- Annotatoren er en sprogmodel (Haiku), ikke en jurist. Hvert led er kontrolleret mekanisk: citatet står ordret i dokumentet, nummer og år står i citatet, og paragrafferne står i indledningen. At citatet betyder det, leddet siger, er kun set efter for de afvigelser, der står som rettet efter gennemsyn.
- Annotatoren fik i runde 1-4 først fodnoter klippet ved 3000 tegn og paragraffer klippet ved 1500 tegn. 2026-12-25 fik de 72 klippede opgaver deres fulde tekst, og én annotator læste felterne i de 56 af dem, hvor det kunne betyde noget, igen; de ændrede svar står i `rettelser.json` med feltet `genlaest`. En EU-retsakt, en klageinstans eller en tilsynsmyndighed, der kun er nævnt efter klippet, talte før som en forkert kant. De første målinger af runde 3 og 4 (`kontrol-3.json`, `kontrol-4.json`) er frosset mod det klippede facit, så deres præcision, især 77 % for implementerer_EU i runde 4, er for lav; tallene under "nuværende stand" er mod hele teksten.
- Annotatoren ser indledning og fodnoter og, for forskrifter, de paragraffer, der indeholder et af ordene i `SOEG`; for vejledninger de første 10000 tegn. En klagebestemmelse med andre ord, eller en henvisning længere nede i en vejledning, er ikke i facit.
- Klage og tilsyn pr. forskrift måler katalogets kanter fra dokumentets egne bestemmelser (metode `bestemmelse`). En kant tæller kun med, når mindst én af dens paragraffer blev vist for annotatoren; kanter fra paragraffer uden et af ordene i `SOEG` (fx "fører kontrol med") kan facit ikke indeholde. Facit-led, hvis myndighed ikke er en node, tælles under "er en node" og ikke her.
- Læseren af klage- og tilsynsbestemmelser er rettet til efter afvigelserne i runde 1-3 og, 2026-11-21 og 2026-11-27, efter runde 4 og stikprøven uden for de otte domæner. Den første måling af runde 4 (`kontrol-4.json`) og stikprøvens domme er målt før de rettelser og var de uafhængige kontroller; fra nu af er begge data, læseren er rettet efter, og en ny uafhængig måling kræver en ny runde eller stikprøve.
- "Klagekant mellem de to noder" måler registry'ets kanter mellem myndigheder, ikke katalogets kanter til den enkelte forskrift.
- En hjemmelskant til den gældende version af en omdøbt lov tæller som forkert, når kataloget ikke kobler den citerede version til den gældende. Fra 2026-11-15 kobles gældende loves versioner efter Retsinformations tidslinje; en lov, der er afløst af en ny hovedlov, kobles ikke til afløseren. Det samme gælder vejledningernes kanter, som Retsinformation fører under lovens gældende version.
- Hjemmel i en tekstanmærkning til finansloven eller et aktstykke er ikke i facit og tælles ikke.
- Udtaget er dokumenter fra 2010 og frem i de otte domæner, fordi ældre dokumenter sjældent har tekst i XML. Tallene siger ikke noget om resten af kataloget.
