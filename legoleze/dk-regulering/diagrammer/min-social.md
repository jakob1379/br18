# Socialministeriet

> Genereret af `scripts/build.py` fra `registry.yaml` (dato 2026-10-28). Redigér ikke i hånden.
> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. Grå stiplede bokse = nedlagt/omdøbt/ophævet.

Noder: 131 · kanter: 220

```mermaid
flowchart LR
    classDef ministerium fill:#1f3a5f,stroke:#0d1b2a,color:#fff
    classDef instans fill:#d7e3f4,stroke:#1f3a5f,color:#0d1b2a
    classDef klage fill:#f6dcc2,stroke:#8a4b08,color:#3b1f00
    classDef retsakt fill:#e6f2e6,stroke:#2e6b2e,color:#103010
    classDef eu fill:#fff3b0,stroke:#7a6a00,color:#333
    classDef kilde fill:#eee,stroke:#666,color:#222
    classDef nedlagt fill:#fff,stroke:#999,color:#999,stroke-dasharray:4 3
    min_social["Socialministeriet"]:::ministerium
    eu_reg_2011_305["Byggevareforordningen (EU) nr. 305/2011 (CPR)"]:::eu
    eu_dir_2023_2413["Direktiv (EU) 2023/2413 om ændring af VE-direktivet (RED III)"]:::eu
    eu_dir_2024_1275["Direktiv (EU) 2024/1275 om bygningers energimæssige ydeevne (omarbejdning, EPBD)"]:::eu
    eu_dir_2005_36["Europa-Parlamentets og Rådets direktiv 2005/36/EF af 7. september 2005 om anerkendelse af erhvervsmæssige kvalifikationer"]:::eu
    eu_reg_2019_1020["Markedsovervågningsforordningen (EU) 2019/1020"]:::eu
    eu_reg_2024_3110["Revideret byggevareforordning (EU) 2024/3110"]:::eu
    sty_ankestyrelsen["Ankestyrelsen"]:::instans
    org_arbejdsmarkedets_erhvervssikring["Arbejdsmarkedets Erhvervssikring (AES)"]:::instans
    raad_boerneraadet["Børnerådet"]:::instans
    sty_civilstyrelsen["Civilstyrelsen"]:::instans
    fond_danak["DANAK (nationalt akkrediteringsorgan)"]:::instans
    tilsyn_socialtilsynene["De fem socialtilsyn"]:::instans
    fond_den_sociale_investeringsfond["Den Sociale Investeringsfond"]:::instans
    raad_det_centrale_handicapraad["Det Centrale Handicapråd"]:::instans
    sty_erhvervsstyrelsen["Erhvervsstyrelsen"]:::instans
    sty_familieretshuset["Familieretshuset"]:::instans
    kommune_redningsberedskaber["Fælleskommunale redningsberedskaber (§ 60-fællesskaber med fælles beredskabskommission)"]:::instans
    raad_kommunale_handicapraad["Kommunale handicapråd"]:::instans
    kommune_alle["Kommunerne (98 kommunalbestyrelser)"]:::instans
    fond_landsbyggefonden["Landsbyggefonden"]:::instans
    fond_loenmodtagernes_feriemidler["Lønmodtagernes Fond for Tilgodehavende Feriemidler (Lønmodtagernes Feriemidler)"]:::instans
    region_alle["Regionerne (5 regionsråd)"]:::instans
    sty_rigsombudsmanden_i_groenland["Rigsombudsmanden i Grønland"]:::instans
    raad_socialt_udsatte["Rådet for Socialt Udsatte"]:::instans
    org_seniorpensionsenheden["Seniorpensionsenheden"]:::instans
    sty_social_og_boligstyrelsen["Social- og Boligstyrelsen"]:::instans
    sty_star["Styrelsen for Arbejdsmarked og Rekruttering (STAR)"]:::instans
    sty_stuk["Styrelsen for Undervisning og Kvalitet (STUK)"]:::instans
    sty_sundhedsstyrelsen["Sundhedsstyrelsen"]:::instans
    org_udbetaling_danmark["Udbetaling Danmark"]:::instans
    sty_uddannelses_og_forskningsstyrelsen["Uddannelses- og Forskningsstyrelsen"]:::instans
    sty_udlaendingestyrelsen["Udlændingestyrelsen"]:::instans
    kilde_adoptionsnaevnets_afgoerelser["Adoptionsnævnets afgørelser (ast.dk)"]:::kilde
    kilde_christiania_aftaler["Aftalerne mellem staten og Christiania (Fonden Fristaden Christiania)"]:::kilde
    org_certificeringsorganer["Akkrediterede certificeringsorganer for brandrådgivere (og statikere)"]:::kilde
    org_almene_boligorganisationer["Almene boligorganisationer og afdelinger"]:::kilde
    kilde_ast_amkn["Ankestyrelsen – Arbejdsmiljøklagenævnets publikationer (ast.dk)"]:::kilde
    kilde_ast_principmeddelelser["Ankestyrelsens principmeddelelser"]:::kilde
    kilde_ast_tilsynsudtalelser["Ankestyrelsens udtalelsesdatabase (kommunaltilsynet)"]:::kilde
    org_dukh["Den Uvildige Konsulentordning på Handicapområdet (DUKH)"]:::kilde
    std_eurocodes["Eurocodes (DS/EN 1990-1999) med danske nationale annekser"]:::kilde
    kilde_familieretshuset_lovsamling["Familieretshusets lovsamling"]:::kilde
    kilde_certificerede_brandraadgivere_statikere["Find certificerede brandrådgivere og statikere (Social- og Boligstyrelsens certificeringsdatabase)"]:::kilde
    kilde_huslejenaevn_dk["Huslejenævnsdatabasen (huslejenævn.dk)"]:::kilde
    kilde_parallelsamfundslister["Liste over parallelsamfund og liste over omdannelsesområder (offentliggøres årligt 1. december efter almenboligloven § 61 a)"]:::kilde
    kilde_tilbudsportalen["Tilbudsportalen"]:::kilde
    kilde_bygningsreglementet_dk["bygningsreglementet.dk"]:::kilde
    naevn_adoptionsnaevnet["Adoptionsnævnet"]:::klage
    naevn_adoptionssamraadet["Adoptionssamrådet"]:::klage
    naevn_ankenaevnet_for_su["Ankenævnet for Statens Uddannelsesstøtteordninger"]:::klage
    naevn_arbejdsmiljoeklagenaevnet["Arbejdsmiljøklagenævnet"]:::klage
    dom_byretterne["Byretterne"]:::klage
    naevn_boerne_og_ungeudvalg["Børne- og ungeudvalget (kommunalt)"]:::klage
    naevn_socialfaglige_naevn_magtanvendelse["Det Socialfaglige Nævn vedrørende Magtanvendelse over for Borgere med Handicap"]:::klage
    dom_domstolene["Domstolene (byret, landsret, Højesteret)"]:::klage
    ombud_folketingets_ombudsmand["Folketingets Ombudsmand"]:::klage
    naevn_ungdomskriminalitetsnaevnet["Ungdomskriminalitetsnævnet"]:::klage
    min_boern_aeldre_og_bolig["Børne-, Ældre- og Boligministeriet"]:::ministerium
    min_oekonomi_og_indenrigs["Økonomi- og Indenrigsministeriet"]:::ministerium
    eu_dir_2010_31["Direktiv 2010/31/EU om bygningers energimæssige ydeevne (EPBD, som ændret ved 2018/844) (ophævet)"]:::nedlagt
    eu_dir_2012_27["Europa-Parlamentets og Rådets direktiv 2012/27/EU af 25. oktober 2012 om energieffektivitet (EED) (ophævet)"]:::nedlagt
    eu_dec_2012_21["Kommissionens afgørelse 2012/21/EU af 20. december 2011 om SGEI-kompensation (ophævet)"]:::nedlagt
    org_statsforvaltningen["Statsforvaltningen (nedlagt)"]:::nedlagt
    lov_adoptionsloven["Adoptionsloven"]:::retsakt
    lov_barnets_lov["Barnets lov"]:::retsakt
    bek_faderskab_groenland["Bekendtgørelse for Grønland om Rigsombudsmandens behandling af sager om faderskab og medmoderskab (BEK nr. 318 af 27/03/2024)"]:::retsakt
    bek_adoption_groenland["Bekendtgørelse for Grønland om adoption (BEK nr. 555 af 25/03/2021)"]:::retsakt
    bek_danak_byggevarer["Bekendtgørelse om DANAK's opgaver vedrørende notificerede organer, der fører 3. partskontrol med byggevarer, og om tekniske vurderingsorganer (BEK nr. 1744 af 2025)"]:::retsakt
    bek_sbst_opgaver["Bekendtgørelse om Social- og Boligstyrelsens opgaver og beføjelser samt klageadgang på bolig- og byggeområdet (BEK nr. 519/2023)"]:::retsakt
    bek_tilbudsportalen["Bekendtgørelse om Tilbudsportalen"]:::retsakt
    bek_adoption["Bekendtgørelse om adoption (BEK nr. 1755 af 30/12/2024)"]:::retsakt
    bek_klageafskaering_sbst_tilskud["Bekendtgørelse om afskæring af klageadgang på Social- og Boligstyrelsens tilskudsområde (BEK nr. 163 af 27/01/2026)"]:::retsakt
    bek_br18["Bekendtgørelse om bygningsreglement 2018 (BR18)"]:::retsakt
    bek_midlertidige_arrangementer["Bekendtgørelse om bygningsreglement for midlertidige arrangementer og midlertidige konstruktioner"]:::retsakt
    bek_certificering["Bekendtgørelse om certificeringsordninger for dokumentation af tekniske forhold i bygningsreglementet (statikere og brandrådgivere)"]:::retsakt
    bek_tilbudsportalen_delegation["Bekendtgørelse om delegation af socialministerens forpligtelser og beføjelser vedrørende Tilbudsportalen (BEK nr. 520 af 09/06/2026)"]:::retsakt
    bek_viso["Bekendtgørelse om den nationale videns- og specialrådgivningsorganisation (VISO) i Social- og Boligstyrelsen (BEK nr. 421 af 29/04/2025)"]:::retsakt
    bek_almen_drift["Bekendtgørelse om drift af almene boliger m.v. (driftsbekendtgørelsen)"]:::retsakt
    bek_forretningsorden_ankestyrelsens_beskaeftigelsesudvalg["Bekendtgørelse om forretningsorden for Ankestyrelsens Beskæftigelsesudvalg"]:::retsakt
    bek_forretningsorden_socialfaglige_naevn["Bekendtgørelse om forretningsorden for Det Socialfaglige Nævn vedrørende Magtanvendelse over for Borgere med Handicap (BEK nr. 1413 af 05/12/2024)"]:::retsakt
    bek_adoptionsnaevnet_forretningsorden["Bekendtgørelse om forretningsordenen for Adoptionsnævnet (BEK nr. 1754 af 30/12/2024)"]:::retsakt
    bek_byggesagsgebyr["Bekendtgørelse om gebyrer på byggeområdet fastsat af Social- og Boligstyrelsen (byggesagsgebyr)"]:::retsakt
    bek_byggevarer_cpr2011["Bekendtgørelse om markedsføring og markedsovervågning af byggevarer (efter forordning 305/2011)"]:::retsakt
    bek_byggevarer_cpr2024["Bekendtgørelse om markedsføring og markedsovervågning af byggevarer efter den reviderede byggevareforordning"]:::retsakt
    bek_raad_paa_det_sociale_omraade["Bekendtgørelse om råd på det sociale område (BEK nr. 580 af 09/05/2022)"]:::retsakt
    bek_socialtilsyn["Bekendtgørelse om socialtilsyn (BEK nr. 1559 af 05/12/2025)"]:::retsakt
    bek_almen_udlejning["Bekendtgørelse om udlejning af almene boliger m.v."]:::retsakt
    vejl_br18_vejledninger["Bygningsreglementets vejledninger og 'Spørgsmål og svar' (samling)"]:::retsakt
    lov_boerneloven["Børneloven"]:::retsakt
    lov_foraeldreansvarsloven["Forældreansvarsloven"]:::retsakt
    reg_byggesagsgebyr["Kommunale gebyrer for byggesagsbehandling (gebyrinstruks/takstblad)"]:::retsakt
    lov_kommunestyrelsesloven["Kommunestyrelsesloven (lov om kommunernes styrelse)"]:::retsakt
    lov_den_sociale_investeringsfond["Lov om Den Sociale Investeringsfond"]:::retsakt
    lov_familieretshusloven["Lov om Familieretshuset"]:::retsakt
    lov_seniorpensionsenheden["Lov om Seniorpensionsenheden"]:::retsakt
    lov_udbetaling_danmark["Lov om Udbetaling Danmark"]:::retsakt
    lov_boerns_forsoergelse["Lov om børns forsørgelse"]:::retsakt
    lov_aktiv_beskaeftigelsesindsats["Lov om en aktiv beskæftigelsesindsats (LAB)"]:::retsakt
    lov_boligstoetteloven["Lov om individuel boligstøtte (boligstøtteloven)"]:::retsakt
    lov_bidragsopkraevningsloven["Lov om opkrævning af underholdsbidrag"]:::retsakt
    lov_regionsloven["Lov om regioner og om nedlæggelse af amtskommunerne, Hovedstadens Udviklingsråd og Hovedstadens Sygehusfællesskab (regionsloven)"]:::retsakt
    lov_retssikkerhedsloven_social["Lov om retssikkerhed og administration på det sociale område (retssikkerhedsloven)"]:::retsakt
    lov_serviceloven["Lov om social service (serviceloven)"]:::retsakt
    lov_socialtilsynsloven["Lov om socialtilsyn"]:::retsakt
    lov_su_loven["Lov om statens uddannelsesstøtte (SU-loven), LBK nr 395 af 13/04/2023 med senere ændringer"]:::retsakt
    lov_sygedagpenge["Lov om sygedagpenge (sygedagpengeloven)"]:::retsakt
    lov_voksenansvarsloven["Lov om voksenansvar for anbragte børn og unge (voksenansvarsloven)"]:::retsakt
    lov_aegteskabsloven["Lov om ægteskabs indgåelse og opløsning"]:::retsakt
    lov_navneloven["Navneloven"]:::retsakt
    lov_repatrieringsloven["Repatrieringsloven"]:::retsakt
    bek_skorstensfejer["Skorstensfejerbekendtgørelsen (brandværnsforanstaltninger for aftrækssystemer og fyringsanlæg)"]:::retsakt
    vejl_familieretshuset["Vejledning om Familieretshuset (VEJ nr. 9404 af 26/06/2020)"]:::retsakt
    vejl_adoption["Vejledning om adoption (VEJ nr. 10084 af 11/12/2023)"]:::retsakt
    vejl_aegteskabssager["Vejledning om behandling af ægteskabssager (VEJ nr. 10410 af 19/12/2022)"]:::retsakt
    vejl_boerne_og_aegtefaellebidrag["Vejledning om børne- og ægtefællebidrag (VEJ nr. 9424 af 26/06/2020)"]:::retsakt
    vejl_boernesagkyndige_undersoegelser["Vejledning om børnesagkyndige undersøgelser (VEJ nr. 9572 af 10/06/2026)"]:::retsakt
    vejl_faderskab_og_medmoderskab["Vejledning om faderskab og medmoderskab (VEJ nr. 9610 af 28/08/2024)"]:::retsakt
    vejl_foraeldremyndighed_bopael_samvaer["Vejledning om forældremyndighed, barnets bopæl og samvær (VEJ nr. 10262 af 28/10/2026)"]:::retsakt
    vejl_frigivelse_til_national_adoption["Vejledning om frigivelse af børn til national adoption (VEJ nr. 10083 af 11/12/2023)"]:::retsakt
    vejl_navne["Vejledning om navne (VEJ nr. 10409 af 19/12/2022)"]:::retsakt
    vejl_registrering_af_faderskab["Vejledning om registrering af faderskab og medmoderskab (VEJ nr. 9608 af 28/08/2024)"]:::retsakt
    vejl_satsvejledning_leje_almen["Vejledning om regulering af satser i lejelovgivningen og almenboligloven for 2026 (VEJ 9886/2025)"]:::retsakt
    vejl_samarbejde_familieretshuset_kommuner["Vejledning om samarbejdet mellem Familieretshuset og kommunerne i familieretlige sager (VEJ nr. 9254 af 20/03/2019)"]:::retsakt
    vejl_separation_og_skilsmisse["Vejledning om separation og skilsmisse (VEJ nr. 9397 af 26/06/2020)"]:::retsakt
    vejl_tilsyn_almen_boligsektor["Vejledning om tilsyn med den almene boligsektor (Social- og Boligstyrelsen, juni 2023)"]:::retsakt
    vejl_almen_udlejning["Vejledning om udlejning af almene boliger (VEJ nr. 9518 af 11/07/2024)"]:::retsakt
    vejl_voksenadoption["Vejledning om voksenadoption (VEJ nr. 9395 af 06/05/2025)"]:::retsakt
    vejl_almen_vejledninger["Vejledninger på almenområdet fra Social- og Boligstyrelsen og forgængere (samling)"]:::retsakt
    vejl_br18_brandvejledninger["Vejledninger til BR18 kapitel 5 Brand (brandvejledningerne: præaccepterede løsninger, brandklasser, certificerede brandrådgivere, brandteknisk dimensionering, kontrol)"]:::retsakt
    lov_vaergemaalsloven["Værgemålsloven"]:::retsakt
    min_boern_aeldre_og_bolig -->|delegation| sty_social_og_boligstyrelsen
    kilde_ast_principmeddelelser -->|henviser_til| lov_boligstoetteloven
    bek_sbst_opgaver -->|hjemmel_for| sty_social_og_boligstyrelsen
    lov_kommunestyrelsesloven -->|hjemmel_for| sty_ankestyrelsen
    lov_regionsloven -->|hjemmel_for| sty_ankestyrelsen
    lov_retssikkerhedsloven_social -->|hjemmel_for| sty_ankestyrelsen
    min_boern_aeldre_og_bolig -->|klageinstans| sty_social_og_boligstyrelsen
    sty_ankestyrelsen -->|klageinstans| kommune_alle
    sty_ankestyrelsen -->|klageinstans| org_udbetaling_danmark
    min_social -.->|ressortansvar| org_statsforvaltningen
    min_social -->|ressortansvar| lov_retssikkerhedsloven_social
    min_social -->|ressortansvar| sty_ankestyrelsen
    min_social -->|ressortansvar| sty_social_og_boligstyrelsen
    min_oekonomi_og_indenrigs -->|tilsyn| sty_ankestyrelsen
    ombud_folketingets_ombudsmand -->|tilsyn| sty_ankestyrelsen
    ombud_folketingets_ombudsmand -->|tilsyn| sty_social_og_boligstyrelsen
    sty_ankestyrelsen -->|tilsyn| kommune_alle
    sty_ankestyrelsen -->|tilsyn| kommune_redningsberedskaber
    sty_ankestyrelsen -->|tilsyn| region_alle
    sty_social_og_boligstyrelsen -->|tilsyn| fond_danak
    sty_social_og_boligstyrelsen -->|tilsyn| org_almene_boligorganisationer
    naevn_arbejdsmiljoeklagenaevnet -->|udsteder| kilde_ast_amkn
    sty_ankestyrelsen -->|udsteder| kilde_ast_amkn
    sty_ankestyrelsen -->|udsteder| kilde_ast_principmeddelelser
    sty_ankestyrelsen -->|udsteder| kilde_ast_tilsynsudtalelser
    sty_social_og_boligstyrelsen -->|udsteder| bek_br18
    sty_social_og_boligstyrelsen -->|udsteder| bek_byggevarer_cpr2011
    sty_social_og_boligstyrelsen -->|udsteder| bek_byggevarer_cpr2024
    sty_social_og_boligstyrelsen -->|udsteder| bek_certificering
    sty_social_og_boligstyrelsen -->|udsteder| bek_danak_byggevarer
    sty_social_og_boligstyrelsen -->|udsteder| kilde_bygningsreglementet_dk
    sty_social_og_boligstyrelsen -.->|udsteder| kilde_parallelsamfundslister
    sty_social_og_boligstyrelsen -->|udsteder| std_eurocodes
    sty_social_og_boligstyrelsen -->|udsteder| vejl_almen_vejledninger
    sty_social_og_boligstyrelsen -->|udsteder| vejl_br18_brandvejledninger
    sty_social_og_boligstyrelsen -->|udsteder| vejl_br18_vejledninger
    sty_social_og_boligstyrelsen -->|udsteder| vejl_satsvejledning_leje_almen
    sty_social_og_boligstyrelsen -->|udsteder| vejl_tilsyn_almen_boligsektor
    sty_ankestyrelsen -->|klageinstans| sty_udlaendingestyrelsen
    min_social -->|ressortansvar| lov_serviceloven
    min_social -->|ressortansvar| lov_barnets_lov
    min_social -.->|ressortansvar| lov_socialtilsynsloven
    min_social -.->|ressortansvar| lov_voksenansvarsloven
    min_social -.->|ressortansvar| naevn_socialfaglige_naevn_magtanvendelse
    min_social -->|ressortansvar| raad_boerneraadet
    min_social -->|ressortansvar| raad_det_centrale_handicapraad
    lov_socialtilsynsloven -->|hjemmel_for| tilsyn_socialtilsynene
    lov_socialtilsynsloven -->|hjemmel_for| bek_socialtilsyn
    bek_socialtilsyn -->|hjemmel_for| tilsyn_socialtilsynene
    lov_barnets_lov -->|hjemmel_for| naevn_boerne_og_ungeudvalg
    lov_serviceloven -->|hjemmel_for| naevn_socialfaglige_naevn_magtanvendelse
    lov_serviceloven -->|hjemmel_for| bek_forretningsorden_socialfaglige_naevn
    bek_forretningsorden_socialfaglige_naevn -->|hjemmel_for| naevn_socialfaglige_naevn_magtanvendelse
    lov_retssikkerhedsloven_social -->|hjemmel_for| bek_raad_paa_det_sociale_omraade
    bek_raad_paa_det_sociale_omraade -->|hjemmel_for| raad_boerneraadet
    bek_raad_paa_det_sociale_omraade -->|hjemmel_for| raad_det_centrale_handicapraad
    sty_ankestyrelsen -->|klageinstans| naevn_boerne_og_ungeudvalg
    dom_byretterne -->|domstolsproevelse| sty_ankestyrelsen
    sty_ankestyrelsen -->|klageinstans| tilsyn_socialtilsynene
    lov_socialtilsynsloven -->|henviser_til| lov_retssikkerhedsloven_social
    lov_voksenansvarsloven -->|henviser_til| lov_retssikkerhedsloven_social
    sty_social_og_boligstyrelsen -->|udsteder| kilde_tilbudsportalen
    lov_seniorpensionsenheden -->|henviser_til| lov_retssikkerhedsloven_social
    sty_ankestyrelsen -->|klageinstans| sty_star
    sty_ankestyrelsen -->|klageinstans| org_seniorpensionsenheden
    lov_aktiv_beskaeftigelsesindsats -->|henviser_til| lov_retssikkerhedsloven_social
    lov_sygedagpenge -->|henviser_til| lov_retssikkerhedsloven_social
    lov_udbetaling_danmark -->|henviser_til| lov_retssikkerhedsloven_social
    sty_ankestyrelsen -->|klageinstans| org_arbejdsmarkedets_erhvervssikring
    sty_ankestyrelsen -->|klageinstans| naevn_ungdomskriminalitetsnaevnet
    lov_serviceloven -->|hjemmel_for| bek_socialtilsyn
    min_social -->|ressortansvar| sty_familieretshuset
    min_social -->|ressortansvar| naevn_adoptionsnaevnet
    min_social -->|ressortansvar| lov_familieretshusloven
    min_social -->|ressortansvar| lov_foraeldreansvarsloven
    min_social -->|ressortansvar| lov_aegteskabsloven
    min_social -.->|ressortansvar| lov_boerneloven
    min_social -->|ressortansvar| lov_adoptionsloven
    min_social -->|ressortansvar| lov_boerns_forsoergelse
    min_social -->|ressortansvar| lov_navneloven
    min_social -.->|ressortansvar| lov_bidragsopkraevningsloven
    min_social -->|ressortansvar| bek_adoptionsnaevnet_forretningsorden
    min_social -->|ressortansvar| bek_adoption
    lov_familieretshusloven -->|hjemmel_for| sty_familieretshuset
    lov_vaergemaalsloven -->|hjemmel_for| sty_familieretshuset
    lov_adoptionsloven -->|hjemmel_for| naevn_adoptionsnaevnet
    lov_adoptionsloven -->|hjemmel_for| bek_adoptionsnaevnet_forretningsorden
    lov_adoptionsloven -->|hjemmel_for| bek_adoption
    lov_familieretshusloven -->|henviser_til| lov_foraeldreansvarsloven
    lov_familieretshusloven -->|henviser_til| lov_aegteskabsloven
    lov_familieretshusloven -->|henviser_til| lov_boerns_forsoergelse
    lov_familieretshusloven -->|henviser_til| lov_bidragsopkraevningsloven
    lov_familieretshusloven -->|henviser_til| lov_boerneloven
    lov_familieretshusloven -->|henviser_til| lov_navneloven
    dom_byretterne -->|domstolsproevelse| sty_familieretshuset
    sty_civilstyrelsen -->|klageinstans| sty_familieretshuset
    sty_familieretshuset -->|udsteder| kilde_familieretshuset_lovsamling
    lov_foraeldreansvarsloven -->|hjemmel_for| bek_adoption
    sty_social_og_boligstyrelsen -->|udsteder| bek_byggesagsgebyr
    sty_ankestyrelsen -->|klageinstans| sty_familieretshuset
    sty_ankestyrelsen -->|klageinstans| naevn_socialfaglige_naevn_magtanvendelse
    dom_domstolene -->|domstolsproevelse| sty_ankestyrelsen
    dom_domstolene -->|domstolsproevelse| sty_familieretshuset
    sty_social_og_boligstyrelsen -.->|udsteder| vejl_almen_udlejning
    min_social -->|ressortansvar| naevn_adoptionssamraadet
    lov_adoptionsloven -->|hjemmel_for| naevn_adoptionssamraadet
    naevn_adoptionsnaevnet -->|klageinstans| naevn_adoptionssamraadet
    naevn_adoptionsnaevnet -->|tilsyn| naevn_adoptionssamraadet
    min_social -->|ressortansvar| vejl_boernesagkyndige_undersoegelser
    sty_ankestyrelsen -->|tilsyn| tilsyn_socialtilsynene
    min_social -->|ressortansvar| bek_tilbudsportalen
    lov_serviceloven -->|hjemmel_for| bek_tilbudsportalen
    lov_socialtilsynsloven -->|hjemmel_for| bek_tilbudsportalen
    lov_serviceloven -->|hjemmel_for| org_dukh
    lov_foraeldreansvarsloven -->|hjemmel_for| vejl_boernesagkyndige_undersoegelser
    sty_social_og_boligstyrelsen -->|udsteder| kilde_huslejenaevn_dk
    min_social -.->|ressortansvar| naevn_ankenaevnet_for_su
    sty_social_og_boligstyrelsen -->|tilsyn| fond_landsbyggefonden
    sty_social_og_boligstyrelsen -.->|udsteder| bek_midlertidige_arrangementer
    lov_barnets_lov -->|hjemmel_for| org_dukh
    naevn_ankenaevnet_for_su -->|klageinstans| org_udbetaling_danmark
    naevn_ankenaevnet_for_su -->|klageinstans| sty_uddannelses_og_forskningsstyrelsen
    naevn_ankenaevnet_for_su -->|klageinstans| sty_stuk
    lov_retssikkerhedsloven_social -->|hjemmel_for| naevn_boerne_og_ungeudvalg
    naevn_adoptionsnaevnet -->|udsteder| kilde_adoptionsnaevnets_afgoerelser
    lov_su_loven -->|hjemmel_for| naevn_ankenaevnet_for_su
    lov_retssikkerhedsloven_social -->|hjemmel_for| raad_kommunale_handicapraad
    min_social -.->|ressortansvar| bek_adoption_groenland
    min_social -.->|ressortansvar| bek_faderskab_groenland
    bek_adoption_groenland -->|hjemmel_for| sty_rigsombudsmanden_i_groenland
    bek_faderskab_groenland -->|hjemmel_for| sty_rigsombudsmanden_i_groenland
    bek_adoption_groenland -->|henviser_til| lov_adoptionsloven
    bek_faderskab_groenland -->|henviser_til| lov_boerneloven
    sty_ankestyrelsen -->|klageinstans| sty_rigsombudsmanden_i_groenland
    min_social -.->|klageinstans| sty_rigsombudsmanden_i_groenland
    sty_ankestyrelsen -.->|klageinstans| fond_loenmodtagernes_feriemidler
    min_social -->|ressortansvar| raad_socialt_udsatte
    min_social -->|ressortansvar| fond_den_sociale_investeringsfond
    min_social -->|ressortansvar| lov_den_sociale_investeringsfond
    lov_den_sociale_investeringsfond -->|hjemmel_for| fond_den_sociale_investeringsfond
    min_social -->|tilsyn| fond_den_sociale_investeringsfond
    lov_retssikkerhedsloven_social -->|hjemmel_for| bek_forretningsorden_ankestyrelsens_beskaeftigelsesudvalg
    bek_forretningsorden_ankestyrelsens_beskaeftigelsesudvalg -->|hjemmel_for| sty_ankestyrelsen
    sty_ankestyrelsen -->|klageinstans| sty_sundhedsstyrelsen
    sty_social_og_boligstyrelsen -.->|udsteder| kilde_christiania_aftaler
    bek_skorstensfejer -->|hjemmel_for| sty_social_og_boligstyrelsen
    sty_social_og_boligstyrelsen -->|udsteder| kilde_certificerede_brandraadgivere_statikere
    min_social -->|ressortansvar| vejl_foraeldremyndighed_bopael_samvaer
    vejl_foraeldremyndighed_bopael_samvaer -->|henviser_til| lov_foraeldreansvarsloven
    min_social -->|ressortansvar| vejl_aegteskabssager
    vejl_aegteskabssager -->|henviser_til| lov_aegteskabsloven
    min_social -->|ressortansvar| vejl_separation_og_skilsmisse
    vejl_separation_og_skilsmisse -->|henviser_til| lov_aegteskabsloven
    min_social -->|ressortansvar| vejl_boerne_og_aegtefaellebidrag
    vejl_boerne_og_aegtefaellebidrag -->|henviser_til| lov_boerns_forsoergelse
    vejl_boerne_og_aegtefaellebidrag -->|henviser_til| lov_aegteskabsloven
    min_social -->|ressortansvar| vejl_faderskab_og_medmoderskab
    vejl_faderskab_og_medmoderskab -->|henviser_til| lov_boerneloven
    min_social -->|ressortansvar| vejl_registrering_af_faderskab
    vejl_registrering_af_faderskab -->|henviser_til| lov_boerneloven
    min_social -->|ressortansvar| vejl_adoption
    vejl_adoption -->|henviser_til| lov_adoptionsloven
    min_social -->|ressortansvar| vejl_frigivelse_til_national_adoption
    vejl_frigivelse_til_national_adoption -->|henviser_til| lov_adoptionsloven
    min_social -->|ressortansvar| vejl_voksenadoption
    vejl_voksenadoption -->|henviser_til| lov_adoptionsloven
    min_social -.->|ressortansvar| vejl_navne
    vejl_navne -->|henviser_til| lov_navneloven
    min_social -->|ressortansvar| vejl_familieretshuset
    vejl_familieretshuset -->|henviser_til| lov_familieretshusloven
    min_social -->|ressortansvar| vejl_samarbejde_familieretshuset_kommuner
    vejl_samarbejde_familieretshuset_kommuner -->|henviser_til| lov_familieretshusloven
    min_social -->|ressortansvar| org_dukh
    sty_social_og_boligstyrelsen -->|tilsyn| org_dukh
    lov_serviceloven -->|hjemmel_for| sty_social_og_boligstyrelsen
    lov_barnets_lov -->|hjemmel_for| sty_social_og_boligstyrelsen
    min_social -->|delegation| sty_social_og_boligstyrelsen
    lov_repatrieringsloven -->|hjemmel_for| sty_ankestyrelsen
    lov_familieretshusloven -->|hjemmel_for| vejl_foraeldremyndighed_bopael_samvaer
    lov_familieretshusloven -->|hjemmel_for| vejl_familieretshuset
    lov_familieretshusloven -->|hjemmel_for| vejl_samarbejde_familieretshuset_kommuner
    lov_foraeldreansvarsloven -->|hjemmel_for| vejl_foraeldremyndighed_bopael_samvaer
    lov_foraeldreansvarsloven -->|hjemmel_for| vejl_samarbejde_familieretshuset_kommuner
    lov_aegteskabsloven -->|hjemmel_for| vejl_aegteskabssager
    lov_aegteskabsloven -->|hjemmel_for| vejl_boerne_og_aegtefaellebidrag
    lov_aegteskabsloven -->|hjemmel_for| vejl_separation_og_skilsmisse
    lov_boerneloven -->|hjemmel_for| vejl_faderskab_og_medmoderskab
    lov_boerneloven -->|hjemmel_for| vejl_registrering_af_faderskab
    lov_adoptionsloven -->|hjemmel_for| vejl_voksenadoption
    lov_adoptionsloven -->|hjemmel_for| vejl_adoption
    lov_adoptionsloven -->|hjemmel_for| vejl_frigivelse_til_national_adoption
    lov_boerns_forsoergelse -->|hjemmel_for| vejl_boerne_og_aegtefaellebidrag
    lov_navneloven -->|hjemmel_for| vejl_navne
    min_social -->|ressortansvar| bek_tilbudsportalen_delegation
    bek_tilbudsportalen_delegation -->|henviser_til| lov_serviceloven
    min_social -->|ressortansvar| bek_viso
    lov_serviceloven -->|hjemmel_for| bek_viso
    lov_barnets_lov -->|hjemmel_for| bek_viso
    min_social -->|ressortansvar| bek_klageafskaering_sbst_tilskud
    sty_social_og_boligstyrelsen -->|udsteder| bek_almen_drift
    sty_social_og_boligstyrelsen -->|udsteder| bek_almen_udlejning
    bek_br18 -->|hjemmel_for| reg_byggesagsgebyr
    bek_byggevarer_cpr2011 -->|hjemmel_for| sty_erhvervsstyrelsen
    bek_byggevarer_cpr2024 -.->|hjemmel_for| sty_erhvervsstyrelsen
    bek_certificering -->|hjemmel_for| org_certificeringsorganer
    bek_danak_byggevarer -->|hjemmel_for| fond_danak
    bek_almen_drift -->|implementerer_EU| eu_dec_2012_21
    bek_br18 -->|implementerer_EU| eu_dir_2010_31
    bek_br18 -.->|implementerer_EU| eu_dir_2024_1275
    bek_byggevarer_cpr2011 -->|implementerer_EU| eu_reg_2011_305
    bek_byggevarer_cpr2011 -.->|implementerer_EU| eu_reg_2019_1020
    bek_byggevarer_cpr2024 -.->|implementerer_EU| eu_reg_2019_1020
    bek_byggevarer_cpr2024 -->|implementerer_EU| eu_reg_2024_3110
    bek_danak_byggevarer -->|implementerer_EU| eu_reg_2011_305
    bek_danak_byggevarer -->|implementerer_EU| eu_reg_2024_3110
    bek_almen_drift -->|hjemmel_for| vejl_satsvejledning_leje_almen
    bek_br18 -->|implementerer_EU| eu_dir_2012_27
    bek_certificering -->|implementerer_EU| eu_dir_2005_36
    bek_almen_udlejning -->|hjemmel_for| vejl_almen_udlejning
    bek_br18 -->|implementerer_EU| eu_dir_2023_2413
```

[← Overblik](oversigt.md)
