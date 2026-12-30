# By-, Land- og Transportministeriet

> Genereret af `scripts/build.py` fra `registry.yaml` (dato 2026-10-28). Redigér ikke i hånden.
> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. Grå stiplede bokse = nedlagt/omdøbt/ophævet.

Noder: 136 · kanter: 244

```mermaid
flowchart LR
    classDef ministerium fill:#1f3a5f,stroke:#0d1b2a,color:#fff
    classDef instans fill:#d7e3f4,stroke:#1f3a5f,color:#0d1b2a
    classDef klage fill:#f6dcc2,stroke:#8a4b08,color:#3b1f00
    classDef retsakt fill:#e6f2e6,stroke:#2e6b2e,color:#103010
    classDef eu fill:#fff3b0,stroke:#7a6a00,color:#333
    classDef kilde fill:#eee,stroke:#666,color:#222
    classDef nedlagt fill:#fff,stroke:#999,color:#999,stroke-dasharray:4 3
    min_by_land_og_transport["By-, Land- og Transportministeriet"]:::ministerium
    eu_dir_2018_1972["Direktiv (EU) 2018/1972 om oprettelse af en europæisk kodeks for elektronisk kommunikation"]:::eu
    eu_dir_2023_2413["Direktiv (EU) 2023/2413 om ændring af VE-direktivet (RED III)"]:::eu
    eu_dir_2024_1275["Direktiv (EU) 2024/1275 om bygningers energimæssige ydeevne (omarbejdning, EPBD)"]:::eu
    eu_dir_2011_92["Direktiv 2011/92/EU om vurdering af visse offentlige og private projekters indvirkning på miljøet (VVM)"]:::eu
    eu_dir_1992_43["Direktiv 92/43/EØF om bevaring af naturtyper samt vilde dyr og planter (habitatdirektivet)"]:::eu
    eu_dir_2005_36["Europa-Parlamentets og Rådets direktiv 2005/36/EF af 7. september 2005 om anerkendelse af erhvervsmæssige kvalifikationer"]:::eu
    eu_reg_2023_1804["Forordning (EU) 2023/1804 om etablering af infrastruktur for alternative drivmidler (AFIR)"]:::eu
    eu_dir_2009_147["Fuglebeskyttelsesdirektivet – direktiv 2009/147/EF af 30. november 2009"]:::eu
    eu_dir_2012_18["Seveso III-direktivet (direktiv 2012/18/EU om kontrol med risikoen for større uheld med farlige stoffer)"]:::eu
    sty_banedanmark["Banedanmark"]:::instans
    sty_bygningsstyrelsen["Bygningsstyrelsen"]:::instans
    org_dsb["DSB"]:::instans
    sty_erhvervsstyrelsen["Erhvervsstyrelsen"]:::instans
    sty_faerdselsstyrelsen["Færdselsstyrelsen"]:::instans
    sty_foedevarestyrelsen["Fødevarestyrelsen"]:::instans
    sty_havarikommissionen["Havarikommissionen for Civil Luftfart og Jernbane"]:::instans
    sty_kommissarius_jylland["Kommissarius ved Statens Ekspropriationer i Jylland"]:::instans
    sty_kommissarius_oeerne["Kommissarius ved Statens Ekspropriationer på Øerne"]:::instans
    kommune_alle["Kommunerne (98 kommunalbestyrelser)"]:::instans
    org_metroselskabet["Metroselskabet I/S"]:::instans
    org_naviair["Naviair"]:::instans
    sty_plan_og_landdistriktsstyrelsen["Plan- og Landdistriktsstyrelsen"]:::instans
    sty_social_og_boligstyrelsen["Social- og Boligstyrelsen"]:::instans
    org_sund_og_baelt_holding["Sund og Bælt Holding A/S"]:::instans
    org_trafikselskaber["Trafikselskaber (efter lov om trafikselskaber)"]:::instans
    sty_trafikstyrelsen["Trafikstyrelsen"]:::instans
    sty_vejdirektoratet["Vejdirektoratet"]:::instans
    org_visitdenmark["VisitDenmark"]:::instans
    kilde_kommissarius_jylland_protokoller["Besigtigelsesprotokoller fra Kommissarius i Jylland (kommissarius.dk)"]:::kilde
    kilde_komoe_protokoller["Besigtigelsesprotokoller fra Kommissarius på Øerne (komoe.dk)"]:::kilde
    kilde_havarikommissionen_undersoegelsesresultater["Havarikommissionens undersøgelsesresultater (luftfart og jernbane)"]:::kilde
    kilde_jernbanenaevnet_afgoerelser["Jernbanenævnets afgørelser, beretninger m.v."]:::kilde
    org_ladepunktsoperatoerer["Operatører af offentligt tilgængelige ladepunkter (ladepunktsoperatører)"]:::kilde
    org_parkeringsklagenaevnet["Parkeringsklagenævnet"]:::kilde
    kilde_plandata["Plandata.dk"]:::kilde
    kilde_pkn_afgoerelser["Planklagenævnets afgørelser"]:::kilde
    kilde_praksisportalen["Praksisportalen (kendelser og afgørelser om ekspropriation, taksation og minkerstatning)"]:::kilde
    org_raadet_for_sikker_trafik["Rådet for Sikker Trafik"]:::kilde
    org_skorstensfejere["Skorstensfejere (lovpligtigt skorstensfejerarbejde)"]:::kilde
    kilde_trafikstyrelsen_bl_bj["Trafikstyrelsens love og regler (BL, BJ og øvrige forskrifter)"]:::kilde
    org_chauffoeruddannelsescentre["Uddannelsescentre for erhvervschauffører (godkendt af Færdselsstyrelsen)"]:::kilde
    dom_domstolene["Domstolene (byret, landsret, Højesteret)"]:::klage
    naevn_ekspropriationskommissionerne["Ekspropriationskommissionerne og taksationskommissionerne (efter ekspropriationsprocesloven)"]:::klage
    naevn_mink_erstatningskommissioner["Erstatnings- og taksationskommissionerne (mink)"]:::klage
    naevn_havneklagenaevnet["Havneklagenævnet"]:::klage
    naevn_jernbanenaevnet["Jernbanenævnet"]:::klage
    naevn_miljoe_og_foedevareklagenaevnet["Miljø- og Fødevareklagenævnet"]:::klage
    naevn_mink_overerstatningskommissioner["Overerstatnings- og taksationskommissionerne (mink)"]:::klage
    naevn_planklagenaevnet["Planklagenævnet"]:::klage
    naevn_taksationsmyndighederne["Taksationskommissionerne og overtaksationskommissionerne (efter vejloven)"]:::klage
    min_erhverv["Erhvervsministeriet"]:::ministerium
    min_miljoe["Miljøministeriet"]:::ministerium
    sty_bolig_og_planstyrelsen["Bolig- og Planstyrelsen (nedlagt)"]:::nedlagt
    sty_by_og_landskabsstyrelsen["By- og Landskabsstyrelsen (nedlagt)"]:::nedlagt
    min_by_land_og_kirke["By-, Land- og Kirkeministeriet (nedlagt)"]:::nedlagt
    eu_dir_2010_31["Direktiv 2010/31/EU om bygningers energimæssige ydeevne (EPBD, som ændret ved 2018/844) (ophævet)"]:::nedlagt
    eu_dir_2012_27["Europa-Parlamentets og Rådets direktiv 2012/27/EU af 25. oktober 2012 om energieffektivitet (EED) (ophævet)"]:::nedlagt
    eu_dir_2014_94["Europa-Parlamentets og Rådets direktiv 2014/94/EU af 22. oktober 2014 om etablering af infrastruktur for alternative drivmidler (AFID) (ophævet)"]:::nedlagt
    sty_trafik_bygge_og_boligstyrelsen["Trafik-, Bygge- og Boligstyrelsen (omdøbt)"]:::nedlagt
    vejl_ab18["AB 18 – Almindelige betingelser for arbejder og leverancer i bygge- og anlægsvirksomhed"]:::retsakt
    vejl_abr18["ABR 18 – Almindelige betingelser for rådgivning og bistand i bygge- og anlægsvirksomhed"]:::retsakt
    vejl_abt18["ABT 18 – Almindelige betingelser for totalentreprise i bygge- og anlægsvirksomhed"]:::retsakt
    bek_banedanmark_opgaver["Bekendtgørelse om Banedanmarks opgaver og beføjelser (BEK nr. 855 af 2023)"]:::retsakt
    bek_faerdselsstyrelsen_opgaver["Bekendtgørelse om Færdselsstyrelsens opgaver og beføjelser samt klageadgang (BEK nr. 787 af 2025)"]:::retsakt
    bek_jernbanenaevnet["Bekendtgørelse om Jernbanenævnet (BEK nr. 2424 af 2021)"]:::retsakt
    bek_landbrugsstyrelsens_opgaver_og_befoejelser["Bekendtgørelse om Landbrugsstyrelsens opgaver og beføjelser"]:::retsakt
    bek_plandata["Bekendtgørelse om Plandata.dk (BEK nr. 508 af 16/05/2025)"]:::retsakt
    bek_trafikstyrelsen_opgaver["Bekendtgørelse om Trafikstyrelsens opgaver og beføjelser, klageadgang og kundgørelse af visse af Trafikstyrelsens forskrifter (BEK nr. 169 af 2026)"]:::retsakt
    bek_vd_opgaver["Bekendtgørelse om Vejdirektoratets opgaver og beføjelser (BEK nr. 845 af 2025)"]:::retsakt
    bek_planlov_habitat["Bekendtgørelse om administration af planloven i forbindelse med internationale naturbeskyttelsesområder samt beskyttelse af visse arter"]:::retsakt
    bek_br18["Bekendtgørelse om bygningsreglement 2018 (BR18)"]:::retsakt
    bek_delegation_miljoestyrelsen["Bekendtgørelse om delegation af opgaver og beføjelser til Miljøstyrelsen"]:::retsakt
    bek_mink_erstatningskommissioner["Bekendtgørelse om erstatnings- og taksationskommissioner, overerstatnings- og taksationskommissioner og øvrige kompetente myndigheder i sager om erstatning og kompensation til minkvirksomheder og visse følgeerhverv (BEK nr. 1214 af 10/10/2025)"]:::retsakt
    bek_projektbekendtgoerelsen["Bekendtgørelse om godkendelse af projekter for kollektive varmeforsyningsanlæg (projektbekendtgørelsen)"]:::retsakt
    bek_plst_henlaeggelse["Bekendtgørelse om henlæggelse af visse opgaver og beføjelser til Plan- og Landdistriktsstyrelsen (BEK nr. 470/2023)"]:::retsakt
    bek_chauffoerkvalifikation["Bekendtgørelse om kvalifikationskrav til visse chauffører i vejtransport"]:::retsakt
    bek_vindmoeller["Bekendtgørelse om planlægning for og tilladelse til opstilling af vindmøller (BEK nr. 923 af 06/09/2019)"]:::retsakt
    bek_planlaegning_risikovirksomheder["Bekendtgørelse om planlægning omkring risikovirksomheder"]:::retsakt
    bek_tilslutning_varme["Bekendtgørelse om pålagt tilslutning til kollektive varmeforsyningsanlæg og forbud mod visse opvarmningssystemer (tilslutningsbekendtgørelsen)"]:::retsakt
    bek_spildevand["Bekendtgørelse om spildevandsplanen og spildevandstilladelser m.v. efter miljøbeskyttelseslovens kapitel 3 og 4 (spildevandsbekendtgørelsen)"]:::retsakt
    bek_campingreglement["Bekendtgørelse om tilladelse til udlejning af arealer til campering og om indretning og benyttelse af campingpladser (campingreglementet) (BEK nr. 319 af 28/03/2019)"]:::retsakt
    bek_lag["Bekendtgørelse om tilskud til lokale aktionsgrupper – lokalt styret udvikling (LEADER) (BEK nr. 948 af 2025)"]:::retsakt
    bek_farligt_gods_vejtransport["Bekendtgørelse om vejtransport af farligt gods (BEK nr. 915 af 2025)"]:::retsakt
    lov_beredskabsloven["Beredskabsloven"]:::retsakt
    plan_fingerplan_2019["Fingerplan 2019 – Landsplandirektiv for hovedstadsområdets planlægning (BEK nr. 312/2019)"]:::retsakt
    lov_forvaltningsloven["Forvaltningsloven"]:::retsakt
    lov_faerdselsloven["Færdselsloven"]:::retsakt
    lov_jernbaneloven["Jernbaneloven"]:::retsakt
    plan_klimatilpasning["Kommunal klimatilpasningsplanlægning (fareområder og sikringsniveauer i kommune- og lokalplaner)"]:::retsakt
    reg_byggesagsgebyr["Kommunale gebyrer for byggesagsbehandling (gebyrinstruks/takstblad)"]:::retsakt
    plan_kommuneplan["Kommuneplan (inkl. kommuneplantillæg og planstrategi)"]:::retsakt
    plan_detailhandel_hovedstadsomraadet["Landsplandirektiv for detailhandel i hovedstadsområdet (bekendtgørelse af 11/12/2018, eli/lta/2018/1488)"]:::retsakt
    plan_kyst_sommerhusomraader_2025["Landsplandirektiv for udlægning og omplacering af sommerhusområder i kystnærhedszonen 2025 (BEK nr. 1152/2025)"]:::retsakt
    plan_kyst_udviklingsomraader_2025["Landsplandirektiv for udviklingsområder i kystnærhedszonen 2025 (BEK nr. 1153/2025)"]:::retsakt
    plan_lokalplan["Lokalplan (inkl. byplanvedtægter)"]:::retsakt
    vejl_lokalplaner_og_kulturarv["Lokalplaner og kulturarv – en guide (Slots- og Kulturstyrelsen)"]:::retsakt
    lov_dsb["Lov om DSB"]:::retsakt
    lov_landdistriktsfonden["Lov om Landdistriktsfonden (lov nr. 114 af 6. februar 2020)"]:::retsakt
    lov_metroselskabet["Lov om Metroselskabet I/S og Udviklingsselskabet By & Havn I/S"]:::retsakt
    lov_naviair["Lov om Naviair"]:::retsakt
    lov_visitdenmark["Lov om VisitDenmark"]:::retsakt
    lov_minkaflivningsloven["Lov om aflivning af og midlertidigt forbud mod hold af mink"]:::retsakt
    lov_buskoerselsloven["Lov om buskørsel"]:::retsakt
    lov_bygningsfredningsloven["Lov om bygningsfredning og bevaring af bygninger og bymiljøer"]:::retsakt
    lov_cityring["Lov om en Cityring"]:::retsakt
    lov_masteloven["Lov om etablering og fælles udnyttelse af master til radiokommunikationsformål m.v. (masteloven)"]:::retsakt
    lov_ekspropriationsprocesloven["Lov om fremgangsmåden ved ekspropriation vedrørende fast ejendom (ekspropriationsprocesloven)"]:::retsakt
    lov_godskoerselsloven["Lov om godskørsel"]:::retsakt
    lov_havneloven["Lov om havne (havneloven)"]:::retsakt
    lov_afi_loven["Lov om infrastruktur for alternative drivmidler til transport (AFI-loven)"]:::retsakt
    lov_kolonihaveloven["Lov om kolonihaver (kolonihaveloven)"]:::retsakt
    lov_miljoebeskyttelsesloven["Lov om miljøbeskyttelse (miljøbeskyttelsesloven)"]:::retsakt
    lov_miljoevurderingsloven["Lov om miljøvurderinger (miljøvurderingsloven, VVM/SMV)"]:::retsakt
    lov_vejloven["Lov om offentlige veje m.v. (vejloven)"]:::retsakt
    lov_offentlighedsloven["Lov om offentlighed i forvaltningen (offentlighedsloven)"]:::retsakt
    lov_planloven["Lov om planlægning (planloven)"]:::retsakt
    lov_privatvejsloven["Lov om private fællesveje (privatvejsloven)"]:::retsakt
    lov_produktloven["Lov om produkter og markedsovervågning (produktloven)"]:::retsakt
    lov_trafikselskabsloven["Lov om trafikselskaber"]:::retsakt
    lov_sommerhusloven["Lov om udlejning af fast ejendom til ferie- og fritidsformål m.v. og campering m.v. (sommerhusloven)"]:::retsakt
    lov_vejafgift["Lov om vejafgift"]:::retsakt
    lov_luftfartsloven["Luftfartsloven"]:::retsakt
    vejl_nationale_interesser["Oversigt over nationale interesser i kommuneplanlægning (1. oktober 2025)"]:::retsakt
    lov_postloven["Postloven"]:::retsakt
    bek_skorstensfejer["Skorstensfejerbekendtgørelsen (brandværnsforanstaltninger for aftrækssystemer og fyringsanlæg)"]:::retsakt
    lov_taxiloven["Taxiloven"]:::retsakt
    vejl_fingerplan_2019["Vejledning om Fingerplan 2019 (VEJ nr. 9281 af 27/03/2019)"]:::retsakt
    vejl_individuel_maaling["Vejledning om individuel måling (VEJ nr. 9880 af 03/12/2020)"]:::retsakt
    vejl_landzoneadministration["Vejledning om landzoneadministration – planlovens §§ 34-38 (16/10/2002)"]:::retsakt
    vejl_lokalplanlaegning["Vejledning om lokalplanlægning (VEJ nr. 9922 af 28/09/2009)"]:::retsakt
    vejl_vindmoeller["Vejledning om planlægning for og tilladelse til opstilling af vindmøller (VEJ nr. 9317, januar 2022)"]:::retsakt
    vejl_stoej_transformationsomraader["Vejledning om støj fra virksomheder i transformationsområder (tillæg til vejledning nr. 5/1984: Ekstern støj fra virksomheder)"]:::retsakt
    vejl_stoej_jernbaner["Vejledning om støj og vibrationer fra jernbaner (1997)"]:::retsakt
    vejl_bygherrevejledning_2019["Vejledning til offentlige bygherrer om byggeri (Bygherrevejledning 2019)"]:::retsakt
    vejl_planloven_vejledninger["Vejledninger til planloven (samling)"]:::retsakt
    min_by_land_og_transport -->|delegation| sty_faerdselsstyrelsen
    min_by_land_og_transport -->|delegation| sty_plan_og_landdistriktsstyrelsen
    min_by_land_og_transport -->|delegation| sty_vejdirektoratet
    bek_projektbekendtgoerelsen -->|henviser_til| kilde_plandata
    kilde_pkn_afgoerelser -->|henviser_til| lov_planloven
    lov_bygningsfredningsloven -->|henviser_til| lov_planloven
    lov_masteloven -->|henviser_til| lov_planloven
    lov_miljoevurderingsloven -->|henviser_til| lov_planloven
    lov_planloven -->|henviser_til| lov_vejloven
    plan_fingerplan_2019 -->|henviser_til| kommune_alle
    plan_klimatilpasning -->|henviser_til| plan_kommuneplan
    plan_lokalplan -->|henviser_til| plan_kommuneplan
    vejl_fingerplan_2019 -->|henviser_til| plan_fingerplan_2019
    vejl_landzoneadministration -->|henviser_til| lov_planloven
    vejl_lokalplaner_og_kulturarv -->|henviser_til| lov_planloven
    vejl_lokalplanlaegning -->|henviser_til| lov_planloven
    vejl_lokalplanlaegning -->|henviser_til| plan_lokalplan
    vejl_nationale_interesser -->|henviser_til| lov_planloven
    vejl_planloven_vejledninger -->|henviser_til| lov_planloven
    vejl_vindmoeller -->|henviser_til| bek_vindmoeller
    vejl_vindmoeller -->|henviser_til| lov_planloven
    bek_plandata -->|hjemmel_for| kilde_plandata
    lov_afi_loven -->|hjemmel_for| sty_faerdselsstyrelsen
    lov_ekspropriationsprocesloven -->|hjemmel_for| naevn_ekspropriationskommissionerne
    lov_kolonihaveloven -->|hjemmel_for| bek_plst_henlaeggelse
    lov_planloven -->|hjemmel_for| bek_plandata
    lov_planloven -->|hjemmel_for| bek_planlov_habitat
    lov_planloven -->|hjemmel_for| bek_plst_henlaeggelse
    lov_planloven -->|hjemmel_for| bek_vindmoeller
    lov_planloven -->|hjemmel_for| kilde_plandata
    lov_planloven -->|hjemmel_for| kommune_alle
    lov_planloven -->|hjemmel_for| naevn_planklagenaevnet
    lov_planloven -->|hjemmel_for| plan_detailhandel_hovedstadsomraadet
    lov_planloven -->|hjemmel_for| plan_fingerplan_2019
    lov_planloven -->|hjemmel_for| plan_klimatilpasning
    lov_planloven -->|hjemmel_for| plan_kommuneplan
    lov_planloven -->|hjemmel_for| plan_kyst_sommerhusomraader_2025
    lov_planloven -->|hjemmel_for| plan_kyst_udviklingsomraader_2025
    lov_planloven -->|hjemmel_for| plan_lokalplan
    lov_privatvejsloven -->|hjemmel_for| bek_vd_opgaver
    lov_privatvejsloven -->|hjemmel_for| kommune_alle
    lov_sommerhusloven -->|hjemmel_for| bek_plst_henlaeggelse
    lov_vejloven -->|hjemmel_for| naevn_taksationsmyndighederne
    bek_planlov_habitat -->|implementerer_EU| eu_dir_1992_43
    lov_afi_loven -->|implementerer_EU| eu_dir_2014_94
    lov_afi_loven -->|implementerer_EU| eu_reg_2023_1804
    lov_planloven -->|implementerer_EU| eu_dir_1992_43
    lov_planloven -->|implementerer_EU| eu_dir_2009_147
    min_by_land_og_transport -->|klageinstans| sty_vejdirektoratet
    naevn_miljoe_og_foedevareklagenaevnet -->|klageinstans| min_by_land_og_transport
    naevn_planklagenaevnet -->|klageinstans| sty_plan_og_landdistriktsstyrelsen
    naevn_taksationsmyndighederne -->|klageinstans| kommune_alle
    sty_vejdirektoratet -->|klageinstans| kommune_alle
    min_by_land_og_transport -->|ressortansvar| lov_afi_loven
    min_by_land_og_transport -->|ressortansvar| lov_ekspropriationsprocesloven
    min_by_land_og_transport -->|ressortansvar| lov_kolonihaveloven
    min_by_land_og_transport -.->|ressortansvar| lov_landdistriktsfonden
    min_by_land_og_transport -->|ressortansvar| lov_planloven
    min_by_land_og_transport -->|ressortansvar| lov_privatvejsloven
    min_by_land_og_transport -->|ressortansvar| lov_sommerhusloven
    min_by_land_og_transport -->|ressortansvar| lov_vejloven
    min_by_land_og_transport -->|ressortansvar| naevn_taksationsmyndighederne
    min_by_land_og_transport -->|ressortansvar| sty_faerdselsstyrelsen
    min_by_land_og_transport -->|ressortansvar| sty_plan_og_landdistriktsstyrelsen
    min_by_land_og_transport -->|ressortansvar| sty_vejdirektoratet
    min_by_land_og_transport -->|tilsyn| kommune_alle
    sty_faerdselsstyrelsen -->|tilsyn| eu_reg_2023_1804
    sty_faerdselsstyrelsen -->|tilsyn| org_ladepunktsoperatoerer
    sty_plan_og_landdistriktsstyrelsen -->|tilsyn| kommune_alle
    kommune_alle -->|udsteder| plan_klimatilpasning
    kommune_alle -->|udsteder| plan_kommuneplan
    kommune_alle -->|udsteder| plan_lokalplan
    min_by_land_og_kirke -->|udsteder| plan_kyst_sommerhusomraader_2025
    min_by_land_og_kirke -->|udsteder| plan_kyst_udviklingsomraader_2025
    min_erhverv -->|udsteder| plan_detailhandel_hovedstadsomraadet
    min_erhverv -->|udsteder| plan_fingerplan_2019
    min_erhverv -->|udsteder| vejl_fingerplan_2019
    min_miljoe -->|udsteder| vejl_lokalplanlaegning
    sty_bolig_og_planstyrelsen -->|udsteder| vejl_vindmoeller
    sty_by_og_landskabsstyrelsen -->|udsteder| vejl_planloven_vejledninger
    sty_erhvervsstyrelsen -->|udsteder| vejl_planloven_vejledninger
    sty_plan_og_landdistriktsstyrelsen -->|udsteder| kilde_plandata
    sty_plan_og_landdistriktsstyrelsen -->|udsteder| vejl_nationale_interesser
    sty_plan_og_landdistriktsstyrelsen -->|udsteder| vejl_planloven_vejledninger
    sty_trafik_bygge_og_boligstyrelsen -->|udsteder| bek_br18
    sty_trafik_bygge_og_boligstyrelsen -->|udsteder| vejl_individuel_maaling
    min_miljoe -->|udsteder| vejl_landzoneadministration
    min_by_land_og_kirke -->|udsteder| bek_plst_henlaeggelse
    min_by_land_og_transport -->|ressortansvar| sty_trafikstyrelsen
    min_by_land_og_transport -->|ressortansvar| sty_banedanmark
    min_by_land_og_transport -->|ressortansvar| naevn_jernbanenaevnet
    min_by_land_og_transport -->|ressortansvar| sty_havarikommissionen
    min_by_land_og_transport -->|ressortansvar| lov_jernbaneloven
    min_by_land_og_transport -->|ressortansvar| lov_luftfartsloven
    min_by_land_og_transport -->|ressortansvar| lov_faerdselsloven
    min_by_land_og_transport -->|ressortansvar| lov_taxiloven
    min_by_land_og_transport -->|ressortansvar| lov_godskoerselsloven
    min_by_land_og_transport -->|ressortansvar| lov_buskoerselsloven
    min_by_land_og_transport -->|ressortansvar| lov_trafikselskabsloven
    min_by_land_og_transport -->|ressortansvar| lov_postloven
    lov_jernbaneloven -->|hjemmel_for| sty_banedanmark
    lov_jernbaneloven -->|hjemmel_for| naevn_jernbanenaevnet
    lov_jernbaneloven -->|hjemmel_for| sty_havarikommissionen
    lov_jernbaneloven -->|hjemmel_for| sty_trafikstyrelsen
    lov_luftfartsloven -->|hjemmel_for| sty_trafikstyrelsen
    lov_vejloven -->|hjemmel_for| bek_trafikstyrelsen_opgaver
    lov_jernbaneloven -->|hjemmel_for| bek_trafikstyrelsen_opgaver
    bek_trafikstyrelsen_opgaver -->|hjemmel_for| sty_trafikstyrelsen
    lov_jernbaneloven -->|hjemmel_for| bek_banedanmark_opgaver
    bek_banedanmark_opgaver -->|hjemmel_for| sty_banedanmark
    lov_jernbaneloven -->|hjemmel_for| bek_jernbanenaevnet
    bek_jernbanenaevnet -->|hjemmel_for| naevn_jernbanenaevnet
    lov_faerdselsloven -->|hjemmel_for| bek_faerdselsstyrelsen_opgaver
    bek_faerdselsstyrelsen_opgaver -->|hjemmel_for| sty_faerdselsstyrelsen
    lov_faerdselsloven -->|hjemmel_for| bek_farligt_gods_vejtransport
    lov_godskoerselsloven -->|hjemmel_for| bek_farligt_gods_vejtransport
    naevn_jernbanenaevnet -->|klageinstans| sty_banedanmark
    min_by_land_og_transport -->|klageinstans| sty_faerdselsstyrelsen
    sty_trafikstyrelsen -->|tilsyn| sty_banedanmark
    sty_trafikstyrelsen -.->|udsteder| kilde_trafikstyrelsen_bl_bj
    naevn_jernbanenaevnet -->|udsteder| kilde_jernbanenaevnet_afgoerelser
    min_by_land_og_transport -->|klageinstans| sty_banedanmark
    lov_beredskabsloven -->|hjemmel_for| bek_campingreglement
    lov_miljoebeskyttelsesloven -->|hjemmel_for| bek_campingreglement
    lov_forvaltningsloven -->|hjemmel_for| bek_lag
    lov_landdistriktsfonden -->|hjemmel_for| bek_plst_henlaeggelse
    lov_jernbaneloven -->|hjemmel_for| bek_vd_opgaver
    lov_faerdselsloven -->|hjemmel_for| bek_vd_opgaver
    lov_afi_loven -->|hjemmel_for| bek_faerdselsstyrelsen_opgaver
    lov_produktloven -->|hjemmel_for| bek_faerdselsstyrelsen_opgaver
    lov_postloven -->|hjemmel_for| bek_trafikstyrelsen_opgaver
    lov_trafikselskabsloven -->|hjemmel_for| bek_trafikstyrelsen_opgaver
    lov_luftfartsloven -->|hjemmel_for| bek_trafikstyrelsen_opgaver
    lov_faerdselsloven -->|hjemmel_for| bek_trafikstyrelsen_opgaver
    lov_buskoerselsloven -->|hjemmel_for| bek_faerdselsstyrelsen_opgaver
    lov_godskoerselsloven -->|hjemmel_for| bek_faerdselsstyrelsen_opgaver
    lov_taxiloven -->|hjemmel_for| bek_faerdselsstyrelsen_opgaver
    lov_trafikselskabsloven -->|hjemmel_for| bek_faerdselsstyrelsen_opgaver
    lov_jernbaneloven -->|implementerer_EU| eu_dir_2011_92
    lov_sommerhusloven -->|hjemmel_for| bek_campingreglement
    lov_offentlighedsloven -->|hjemmel_for| bek_lag
    lov_vejloven -->|hjemmel_for| bek_vd_opgaver
    lov_vejloven -->|implementerer_EU| eu_dir_2011_92
    bek_faerdselsstyrelsen_opgaver -->|hjemmel_for| bek_farligt_gods_vejtransport
    min_by_land_og_transport -->|ressortansvar| org_sund_og_baelt_holding
    lov_miljoebeskyttelsesloven -->|hjemmel_for| org_sund_og_baelt_holding
    dom_domstolene -->|domstolsproevelse| min_by_land_og_transport
    dom_domstolene -->|domstolsproevelse| naevn_jernbanenaevnet
    sty_havarikommissionen -->|udsteder| kilde_havarikommissionen_undersoegelsesresultater
    lov_luftfartsloven -->|hjemmel_for| sty_havarikommissionen
    sty_trafikstyrelsen -->|klageinstans| sty_faerdselsstyrelsen
    sty_trafik_bygge_og_boligstyrelsen -->|udsteder| vejl_ab18
    sty_trafik_bygge_og_boligstyrelsen -->|udsteder| vejl_abr18
    sty_trafik_bygge_og_boligstyrelsen -->|udsteder| vejl_abt18
    bek_planlov_habitat -->|implementerer_EU| eu_dir_2009_147
    min_by_land_og_transport -->|ressortansvar| bek_planlov_habitat
    lov_landdistriktsfonden -->|hjemmel_for| bek_delegation_miljoestyrelsen
    bek_planlaegning_risikovirksomheder -->|implementerer_EU| eu_dir_2012_18
    lov_planloven -->|hjemmel_for| bek_planlaegning_risikovirksomheder
    min_by_land_og_transport -->|ressortansvar| bek_planlaegning_risikovirksomheder
    lov_vejafgift -->|hjemmel_for| org_sund_og_baelt_holding
    sty_vejdirektoratet -->|klageinstans| org_sund_og_baelt_holding
    min_by_land_og_transport -->|delegation| org_sund_og_baelt_holding
    vejl_stoej_transformationsomraader -->|henviser_til| lov_planloven
    min_by_land_og_transport -->|ressortansvar| lov_havneloven
    min_by_land_og_transport -->|ressortansvar| lov_minkaflivningsloven
    lov_minkaflivningsloven -->|hjemmel_for| bek_mink_erstatningskommissioner
    min_by_land_og_transport -->|ressortansvar| bek_mink_erstatningskommissioner
    min_by_land_og_transport -->|ressortansvar| lov_dsb
    min_by_land_og_transport -->|ressortansvar| lov_naviair
    min_by_land_og_transport -->|ressortansvar| lov_visitdenmark
    min_by_land_og_transport -->|ressortansvar| naevn_havneklagenaevnet
    lov_havneloven -->|hjemmel_for| naevn_havneklagenaevnet
    min_by_land_og_transport -->|ressortansvar| naevn_mink_erstatningskommissioner
    bek_mink_erstatningskommissioner -->|hjemmel_for| naevn_mink_erstatningskommissioner
    min_by_land_og_transport -->|ressortansvar| naevn_mink_overerstatningskommissioner
    bek_mink_erstatningskommissioner -->|hjemmel_for| naevn_mink_overerstatningskommissioner
    naevn_mink_overerstatningskommissioner -->|klageinstans| naevn_mink_erstatningskommissioner
    naevn_mink_overerstatningskommissioner -->|klageinstans| sty_foedevarestyrelsen
    naevn_mink_overerstatningskommissioner -->|klageinstans| sty_trafikstyrelsen
    dom_domstolene -->|domstolsproevelse| naevn_mink_overerstatningskommissioner
    min_by_land_og_transport -->|ressortansvar| sty_kommissarius_jylland
    lov_ekspropriationsprocesloven -->|hjemmel_for| sty_kommissarius_jylland
    min_by_land_og_transport -->|ressortansvar| sty_kommissarius_oeerne
    lov_ekspropriationsprocesloven -->|hjemmel_for| sty_kommissarius_oeerne
    sty_kommissarius_jylland -->|udsteder| kilde_kommissarius_jylland_protokoller
    sty_kommissarius_oeerne -->|udsteder| kilde_komoe_protokoller
    sty_trafikstyrelsen -->|udsteder| kilde_praksisportalen
    min_by_land_og_transport -->|ressortansvar| sty_bygningsstyrelsen
    min_by_land_og_transport -->|ressortansvar| org_dsb
    lov_dsb -->|hjemmel_for| org_dsb
    min_by_land_og_transport -->|ressortansvar| org_naviair
    lov_naviair -->|hjemmel_for| org_naviair
    min_by_land_og_transport -->|ressortansvar| org_visitdenmark
    lov_visitdenmark -->|hjemmel_for| org_visitdenmark
    min_by_land_og_transport -->|tilsyn| org_dsb
    min_by_land_og_transport -->|tilsyn| org_naviair
    min_by_land_og_transport -->|delegation| org_dsb
    lov_vejafgift -->|hjemmel_for| bek_vd_opgaver
    lov_havneloven -->|hjemmel_for| bek_trafikstyrelsen_opgaver
    kommune_alle -->|tilsyn| bek_campingreglement
    vejl_bygherrevejledning_2019 -->|henviser_til| vejl_ab18
    vejl_bygherrevejledning_2019 -->|henviser_til| vejl_abr18
    vejl_bygherrevejledning_2019 -->|henviser_til| vejl_abt18
    bek_spildevand -->|henviser_til| kilde_plandata
    bek_tilslutning_varme -->|henviser_til| kilde_plandata
    lov_faerdselsloven -->|hjemmel_for| org_parkeringsklagenaevnet
    min_by_land_og_transport -->|delegation| sty_trafikstyrelsen
    min_by_land_og_transport -->|delegation| sty_banedanmark
    lov_planloven -->|implementerer_EU| eu_dir_2018_1972
    lov_kolonihaveloven -->|hjemmel_for| naevn_planklagenaevnet
    lov_trafikselskabsloven -->|hjemmel_for| org_trafikselskaber
    lov_metroselskabet -->|hjemmel_for| org_metroselskabet
    min_by_land_og_transport -.->|ressortansvar| lov_metroselskabet
    min_by_land_og_transport -->|tilsyn| org_raadet_for_sikker_trafik
    min_by_land_og_transport -->|ressortansvar| bek_chauffoerkvalifikation
    sty_faerdselsstyrelsen -->|udsteder| bek_chauffoerkvalifikation
    lov_godskoerselsloven -->|hjemmel_for| bek_chauffoerkvalifikation
    lov_buskoerselsloven -->|hjemmel_for| bek_chauffoerkvalifikation
    bek_chauffoerkvalifikation -->|hjemmel_for| org_chauffoeruddannelsescentre
    sty_faerdselsstyrelsen -->|tilsyn| org_chauffoeruddannelsescentre
    sty_faerdselsstyrelsen -->|klageinstans| org_chauffoeruddannelsescentre
    lov_landdistriktsfonden -->|hjemmel_for| bek_landbrugsstyrelsens_opgaver_og_befoejelser
    lov_planloven -->|hjemmel_for| vejl_stoej_jernbaner
    lov_metroselskabet -->|hjemmel_for| bek_trafikstyrelsen_opgaver
    dom_domstolene -->|domstolsproevelse| naevn_ekspropriationskommissionerne
    org_dsb -->|klageinstans| sty_banedanmark
    vejl_fingerplan_2019 -->|henviser_til| plan_detailhandel_hovedstadsomraadet
    min_by_land_og_transport -->|klageinstans| sty_trafikstyrelsen
    min_by_land_og_kirke -->|udsteder| bek_plandata
    min_by_land_og_transport -->|ressortansvar| lov_cityring
    lov_cityring -->|hjemmel_for| bek_trafikstyrelsen_opgaver
    lov_cityring -->|hjemmel_for| sty_trafikstyrelsen
    lov_cityring -->|hjemmel_for| org_metroselskabet
    sty_trafik_bygge_og_boligstyrelsen -->|udsteder| bek_skorstensfejer
    bek_br18 -->|hjemmel_for| reg_byggesagsgebyr
    bek_skorstensfejer -->|hjemmel_for| kommune_alle
    bek_skorstensfejer -->|hjemmel_for| org_skorstensfejere
    bek_br18 -->|implementerer_EU| eu_dir_2010_31
    bek_br18 -.->|implementerer_EU| eu_dir_2024_1275
    bek_br18 -->|implementerer_EU| eu_dir_2012_27
    bek_skorstensfejer -->|implementerer_EU| eu_dir_2005_36
    bek_skorstensfejer -->|hjemmel_for| sty_social_og_boligstyrelsen
    bek_br18 -->|implementerer_EU| eu_dir_2023_2413
```

[← Overblik](oversigt.md)
