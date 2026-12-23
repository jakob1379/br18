# Overblik: ministerium → instans

> Genereret af `scripts/build.py` fra `registry.yaml` (dato 2026-10-28). Redigér ikke i hånden.
> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. Grå stiplede bokse = nedlagt/omdøbt/ophævet.

```mermaid
flowchart LR
    classDef ministerium fill:#1f3a5f,stroke:#0d1b2a,color:#fff
    classDef instans fill:#d7e3f4,stroke:#1f3a5f,color:#0d1b2a
    classDef klage fill:#f6dcc2,stroke:#8a4b08,color:#3b1f00
    classDef retsakt fill:#e6f2e6,stroke:#2e6b2e,color:#103010
    classDef eu fill:#fff3b0,stroke:#7a6a00,color:#333
    classDef kilde fill:#eee,stroke:#666,color:#222
    classDef nedlagt fill:#fff,stroke:#999,color:#999,stroke-dasharray:4 3
    min_beskaeftigelse_og_ligestilling["Beskæftigelses- og Ligestillingsministeriet"]:::ministerium
    min_by_land_og_kirke["By-, Land- og Kirkeministeriet (nedlagt)"]:::nedlagt
    min_by_land_og_transport["By-, Land- og Transportministeriet"]:::ministerium
    min_boern_aeldre_og_bolig["Børne-, Ældre- og Boligministeriet"]:::ministerium
    min_erhverv["Erhvervsministeriet"]:::ministerium
    min_finans["Finansministeriet"]:::ministerium
    min_forskning_uddannelse_og_digitalisering["Forsknings-, Uddannelses- og Digitaliseringsministeriet"]:::ministerium
    min_forsvar["Forsvarsministeriet"]:::ministerium
    min_indenrigs_og_bolig["Indenrigs- og Boligministeriet (nedlagt)"]:::nedlagt
    min_justits["Justitsministeriet"]:::ministerium
    min_klima_energi_og_forsyning["Klima-, Energi- og Forsyningsministeriet"]:::ministerium
    min_kultur["Kulturministeriet"]:::ministerium
    min_miljoe_og_ligestilling["Miljø- og Ligestillingsministeriet (2024-3/6/2026) (omdøbt)"]:::nedlagt
    min_miljoe["Miljøministeriet"]:::ministerium
    min_natur_og_dyrevelfaerd["Ministeriet for Natur og Dyrevelfærd"]:::ministerium
    min_samfundssikkerhed_og_beredskab["Ministeriet for Samfundssikkerhed og Beredskab"]:::ministerium
    min_skat_og_vaekst["Skatte- og Vækstministeriet"]:::ministerium
    min_social["Socialministeriet"]:::ministerium
    min_statsministeriet["Statsministeriet"]:::ministerium
    min_sundhed_og_kirke["Sundheds- og Kirkeministeriet"]:::ministerium
    min_udenrigs["Udenrigsministeriet"]:::ministerium
    min_udlaendinge_og_integration["Udlændinge- og Integrationsministeriet"]:::ministerium
    min_undervisning["Undervisningsministeriet"]:::ministerium
    min_oekonomi_og_indenrigs["Økonomi- og Indenrigsministeriet"]:::ministerium
    naevn_abortankenaevnet["Abortankenævnet"]:::klage
    naevn_abortnaevnet["Abortnævnet"]:::klage
    sty_administrations_og_servicestyrelsen["Administrations- og Servicestyrelsen"]:::instans
    naevn_adoptionsnaevnet["Adoptionsnævnet"]:::klage
    naevn_adoptionssamraadet["Adoptionssamrådet"]:::klage
    raad_akkrediteringsraadet["Akkrediteringsrådet"]:::instans
    naevn_ankenaevn_atp["Ankenævnet for Arbejdsmarkedets Tillægspension"]:::klage
    naevn_ankenaevnet_for_besoegsrestriktioner["Ankenævnet for Besøgsrestriktioner"]:::klage
    naevn_ankenaevnet_patenter_varemaerker["Ankenævnet for Patenter og Varemærker"]:::klage
    naevn_ankenaevnet_for_patienterstatningen["Ankenævnet for Patienterstatningen"]:::klage
    naevn_ankenaevnet_for_su["Ankenævnet for Statens Uddannelsesstøtteordninger"]:::klage
    naevn_ankenaevnet_for_soefartsforhold["Ankenævnet for Søfartsforhold"]:::klage
    naevn_ankenaevnet_for_tilsynsafgoerelser["Ankenævnet for Tilsynsafgørelser"]:::klage
    naevn_ankenaevnet_disciplinaersager_redningsberedskabet["Ankenævnet for disciplinarsager i redningsberedskabet"]:::klage
    naevn_ankenaevn_oplaeringsvirksomheder["Ankenævnet vedrørende Oplæringsvirksomheder (tidl. Ankenævnet vedrørende Praktikvirksomheder)"]:::klage
    sty_ankestyrelsen["Ankestyrelsen"]:::instans
    org_anti_doping_danmark["Anti Doping Danmark"]:::instans
    org_arbejdsgivernes_uddannelsesbidrag["Arbejdsgivernes Uddannelsesbidrag (AUB)"]:::instans
    org_arbejdsmarkedets_erhvervssikring["Arbejdsmarkedets Erhvervssikring (AES)"]:::instans
    fond_arbejdsmarkedets_feriefond["Arbejdsmarkedets Feriefond"]:::instans
    fond_arbejdsmarkedets_fond_for_udstationerede["Arbejdsmarkedets Fond for Udstationerede (AFU)"]:::instans
    org_atp["Arbejdsmarkedets Tillægspension (ATP)"]:::instans
    raad_arbejdsmarkedsraadet["Arbejdsmarkedsrådet"]:::instans
    raad_strategiske_arbejdsmiljoeforskningsudvalg["Arbejdsmiljøforskningsfondens strategiske arbejdsmiljøforskningsudvalg (DSU)"]:::instans
    raad_udvalget_for_udvikling_og_udredning["Arbejdsmiljøforskningsfondens udvalg for udvikling og udredning (UUU)"]:::instans
    raad_videnskabelige_arbejdsmiljoeforskningsudvalg["Arbejdsmiljøforskningsfondens videnskabelige arbejdsmiljøforskningsudvalg (DVU)"]:::instans
    naevn_arbejdsmiljoeklagenaevnet["Arbejdsmiljøklagenævnet"]:::klage
    raad_arbejdsmiljoeraadet["Arbejdsmiljørådet (nedlagt)"]:::nedlagt
    sty_arbejdstilsynet["Arbejdstilsynet"]:::instans
    org_astra["Astra – nationalt naturfagscenter"]:::instans
    sty_auditoeren["Auditøren (Auditørkontoret)"]:::instans
    sty_banedanmark["Banedanmark"]:::instans
    naevn_beboerklagenaevn["Beboerklagenævn (kommunale)"]:::klage
    sty_beredskabsstyrelsen["Beredskabsstyrelsen"]:::instans
    naevn_eudp_bestyrelsen["Bestyrelsen for Energiteknologisk Udviklings- og Demonstrationsprogram (EUDP)"]:::klage
    naevn_mudp_bestyrelsen["Bestyrelsen for Miljøteknologisk Udviklings- og Demonstrationsprogram (MUDP-bestyrelsen)"]:::klage
    tilsyn_bevismiddeltilsynet["Bevismiddeltilsynet (Det Uafhængige Tilsyn med Bevismidler)"]:::instans
    naevn_bibeskaeftigelsesnaevnet["Bibeskæftigelsesnævnet"]:::klage
    naevn_biblioteksafgiftsnaevnet["Biblioteksafgiftsnævnet"]:::klage
    naevn_bierhvervsfiskernaevnet["Bierhvervsfiskernævnet"]:::klage
    tilsyn_biskopperne["Biskopperne"]:::instans
    sty_bolig_og_planstyrelsen["Bolig- og Planstyrelsen (nedlagt)"]:::nedlagt
    sty_by_og_landskabsstyrelsen["By- og Landskabsstyrelsen (nedlagt)"]:::nedlagt
    naevn_byfornyelsesnaevnet["Byfornyelsesnævnet (et nævn i hver region)"]:::klage
    naevn_byggeklageenheden["Byggeklageenheden"]:::klage
    fond_byggeskadefonden["Byggeskadefonden"]:::instans
    fond_byggeskadefonden_bygningsfornyelse["Byggeskadefonden vedrørende Bygningsfornyelse (nedlagt)"]:::nedlagt
    sty_bygningsstyrelsen["Bygningsstyrelsen"]:::instans
    raad_boerneraadet["Børnerådet"]:::instans
    sty_civilstyrelsen["Civilstyrelsen"]:::instans
    raad_cybersikkerhedsraadet["Cybersikkerhedsrådet"]:::instans
    sty_dmi_kort_og_grunddata["DMI, Kort og Grunddata"]:::instans
    org_dr["DR"]:::instans
    org_dream["DREAM (Danish Research Institute for Economic Analysis and Modelling)"]:::instans
    org_dsb["DSB"]:::instans
    org_danpilot["DanPilot"]:::instans
    org_danida_fellowship_centre["Danida Fellowship Centre (DFC)"]:::instans
    org_danmarks_eksport_og_investeringsfond["Danmarks Eksport- og Investeringsfond (EIFO)"]:::instans
    sty_eksportraadet["Danmarks Eksportråd (The Trade Council)"]:::instans
    raad_danmarks_erhvervsfremmebestyrelse["Danmarks Erhvervsfremmebestyrelse"]:::instans
    raad_dfir["Danmarks Forsknings- og Innovationspolitiske Råd (DFIR)"]:::instans
    fond_danmarks_frie_forskningsfond["Danmarks Frie Forskningsfond (DFF)"]:::instans
    sty_danmarks_faengsler["Danmarks Fængsler (Styrelsen for Danmarks Fængsler)"]:::instans
    fond_danmarks_grundforskningsfond["Danmarks Grundforskningsfond (DG)"]:::instans
    fond_danmarks_innovationsfond["Danmarks Innovationsfond"]:::instans
    org_danmarks_miljoeportal["Danmarks Miljøportal"]:::instans
    sty_danmarks_statistik["Danmarks Statistik"]:::instans
    org_dansk_dekommissionering["Dansk Dekommissionering"]:::instans
    org_diis["Dansk Institut for Internationale Studier (DIIS)"]:::instans
    org_dipd["Dansk Institut for Partier og Demokrati (DIPD)"]:::instans
    org_dansk_producentansvar["Dansk Producentansvar (DPA)"]:::kilde
    raad_dansk_sprognaevn["Dansk Sprognævn"]:::instans
    raad_dansk_tegnsprogsraad["Dansk Tegnsprogsråd"]:::instans
    raad_dataraadet["Datarådet"]:::instans
    tilsyn_datatilsynet["Datatilsynet"]:::instans
    org_geus["De Nationale Geologiske Undersøgelser for Danmark og Grønland (GEUS)"]:::instans
    naevn_videnskabsetiske_medicinske_komiteer["De Videnskabsetiske Medicinske Komitéer"]:::klage
    org_regionale_tv2_virksomheder["De regionale TV 2-virksomheder"]:::instans
    raad_regionale_beskaeftigelsesraad["De regionale beskæftigelsesråd"]:::instans
    raad_de_oekonomiske_raad["De Økonomiske Råd (Det Økonomiske Råd og Det Miljøøkonomiske Råd)"]:::instans
    fond_den_danske_klimaskovfond["Den Danske Klimaskovfond"]:::instans
    sty_den_maritime_havarikommission["Den Maritime Havarikommission"]:::instans
    fond_den_sociale_investeringsfond["Den Sociale Investeringsfond"]:::instans
    sty_politiklagemyndigheden["Den Uafhængige Politiklagemyndighed (Politiklagemyndigheden)"]:::instans
    org_dukh["Den Uvildige Konsulentordning på Handicapområdet (DUKH)"]:::kilde
    raad_unesco_nationalkommissionen["Den danske UNESCO-nationalkommission"]:::instans
    raad_det_centrale_handicapraad["Det Centrale Handicapråd"]:::instans
    org_det_danske_filminstitut["Det Danske Filminstitut"]:::instans
    raad_det_dyreetiske_raad["Det Dyreetiske Råd"]:::instans
    raad_det_etiske_raad["Det Etiske Råd"]:::instans
    org_det_forberedende_digital_sundhed_danmark["Det Forberedende Digital Sundhed Danmark"]:::instans
    raad_groenlandske_kriminalpraeventive_raad["Det Grønlandske Kriminalpræventive Råd (PiSiu)"]:::instans
    naevn_erstatningsnaevnet_groenland["Det Grønlandske Nævn vedrørende Erstatning fra Staten til Ofre for Forbrydelser"]:::klage
    org_det_kgl_bibliotek["Det Kgl. Bibliotek"]:::instans
    raad_kriminalpraeventive_raad["Det Kriminalpræventive Råd (DKR)"]:::instans
    org_nfa["Det Nationale Forskningscenter for Arbejdsmiljø (NFA)"]:::instans
    raad_det_nationale_integrationsraad["Det Nationale Integrationsråd (DNIR)"]:::instans
    naevn_det_psykiatriske_ankenaevn["Det Psykiatriske Ankenævn"]:::klage
    naevn_det_psykiatriske_patientklagenaevn["Det Psykiatriske Patientklagenævn"]:::klage
    raad_erhvervsfiskeriudvalget["Det Rådgivende Erhvervsfiskeriudvalg (Udvalget for Erhvervsfiskeri)"]:::instans
    raad_forskningsfagligt_udvalg_udviklingsforskning["Det Rådgivende Forskningsfaglige Udvalg for Udviklingsforskning (FFU)"]:::instans
    raad_raadgivende_udvalg_trossamfund["Det Rådgivende Udvalg vedrørende Trossamfund"]:::instans
    naevn_socialfaglige_naevn_magtanvendelse["Det Socialfaglige Nævn vedrørende Magtanvendelse over for Borgere med Handicap"]:::klage
    raad_det_systemiske_risikoraad["Det Systemiske Risikoråd"]:::instans
    raad_det_saerlige_bygningssyn["Det Særlige Bygningssyn"]:::instans
    raad_det_veterinaere_sundhedsraad["Det Veterinære Sundhedsråd"]:::instans
    raad_det_mellemkirkelige_raad["Det mellemkirkelige Råd"]:::instans
    raad_ruvu["Det rådgivende udvalg for vurdering af udbud af videregående uddannelser (RUVU)"]:::instans
    raad_havnaturfondens_raadgivende_udvalg["Det rådgivende udvalg til Havnaturfonden"]:::instans
    sty_digitaliseringsstyrelsen["Digitaliseringsstyrelsen"]:::instans
    naevn_disciplinarnaevnet["Disciplinarnævnet for militære disciplinarsager"]:::klage
    naevn_disciplinaernaevnet_redningsberedskabet["Disciplinarnævnet i redningsberedskabet"]:::klage
    naevn_bygningssagkyndige["Disciplinær- og klagenævnet for beskikkede bygningssagkyndige"]:::klage
    naevn_disciplinaernaevnet_ejendomsmaeglere["Disciplinærnævnet for Ejendomsmæglere"]:::klage
    raad_dommerudnaevnelsesraadet["Dommerudnævnelsesrådet"]:::instans
    sty_domstolsstyrelsen["Domstolsstyrelsen"]:::instans
    tilsyn_dyreforsoegstilsynet["Dyreforsøgstilsynet og Rådet for Dyreforsøg"]:::instans
    raad_eu_fiskeriudvalget["EU-fiskeriudvalget"]:::instans
    naevn_eksamensudvalget_revisorer["Eksamensudvalget (revisoreksamen og prøver i bæredygtighedsrapportering)"]:::klage
    naevn_eksportfremmebevillingsudvalget["Eksportfremmebevillingsudvalget (Trade Councils Bevillingsudvalg)"]:::klage
    raad_eksternt_fagligt_panel["Eksternt fagligt panel (udviklingssamarbejde)"]:::instans
    naevn_energiklagenaevnet["Energiklagenævnet"]:::klage
    org_energinet["Energinet"]:::instans
    sty_energistyrelsen["Energistyrelsen"]:::instans
    tilsyn_energitilsynet["Energitilsynet (nedlagt)"]:::nedlagt
    raad_epidemikommissionen["Epidemikommissionen"]:::instans
    org_erhvervsakademierne["Erhvervsakademierne"]:::instans
    naevn_erhvervsankenaevnet["Erhvervsankenævnet"]:::klage
    sty_erhvervsstyrelsen["Erhvervsstyrelsen"]:::instans
    raad_erhvervssygdomsudvalget["Erhvervssygdomsudvalget"]:::instans
    naevn_mink_erstatningskommissioner["Erstatnings- og taksationskommissionerne (mink)"]:::klage
    naevn_erstatningsnaevnet["Erstatningsnævnet"]:::klage
    sty_etablissement_og_terraenkommandoen["Etablissement- og Terrænkommandoen"]:::instans
    naevn_europa_naevnet["Europa-Nævnet (Nævnet for Fremme af Debat og Oplysning om Europa)"]:::klage
    org_evida["Evida"]:::instans
    sty_familieretshuset["Familieretshuset"]:::instans
    org_finansiel_stabilitet["Finansiel Stabilitet"]:::instans
    sty_finanstilsynet["Finanstilsynet"]:::instans
    naevn_flygtningenaevnet["Flygtningenævnet"]:::klage
    org_folkekirkens_enhed_for_middelalderkirker["Folkekirkens Enhed for Middelalderkirker (FEM)"]:::instans
    org_folkekirkens_uddannelses_og_videnscenter["Folkekirkens Uddannelses- og Videnscenter (FUV)"]:::instans
    org_folkekirkens_kirkemusikskoler["Folkekirkens kirkemusikskoler"]:::instans
    fond_blandede_byer["Fonden for blandede byer"]:::instans
    naevn_forbrugerklagenaevnet["Forbrugerklagenævnet"]:::klage
    ombud_forbrugerombudsmanden["Forbrugerombudsmanden"]:::klage
    org_fordelingssekretariatet["Fordelingssekretariatet for friskoler og private grundskoler"]:::instans
    sty_forsvarets_efterretningstjeneste["Forsvarets Efterretningstjeneste (FE)"]:::instans
    org_forsvarsakademiet["Forsvarsakademiet"]:::instans
    sty_forsvarskommandoen["Forsvarskommandoen (Forsvaret)"]:::instans
    sty_forsvarsministeriets_auditoerkorps["Forsvarsministeriets Auditørkorps"]:::instans
    sty_forsvarsministeriets_materiel_og_indkoebsstyrelse["Forsvarsministeriets Materiel- og Indkøbsstyrelse"]:::instans
    sty_forsvarsministeriets_regnskabsstyrelse["Forsvarsministeriets Regnskabsstyrelse"]:::instans
    tilsyn_forsyningstilsynet["Forsyningstilsynet"]:::instans
    naevn_fredningsnaevn["Fredningsnævnene"]:::klage
    sty_faerdselsstyrelsen["Færdselsstyrelsen"]:::instans
    sty_foedevarestyrelsen["Fødevarestyrelsen"]:::instans
    fond_garantifonden_for_skadesforsikringsselskaber["Garantifonden for skadesforsikringsselskaber"]:::instans
    sty_generalauditoeren["Generalauditøren (Generalauditoriatet)"]:::instans
    sty_geodatastyrelsen["Geodatastyrelsen"]:::instans
    fond_grundejernes_investeringsfond["Grundejernes Investeringsfond (GI)"]:::instans
    sty_gaeldsstyrelsen["Gældsstyrelsen"]:::instans
    sty_havarikommissionen["Havarikommissionen for Civil Luftfart og Jernbane"]:::instans
    naevn_havneklagenaevnet["Havneklagenævnet"]:::klage
    sty_hjemmevaernskommandoen["Hjemmeværnskommandoen (Hjemmeværnet)"]:::instans
    sty_hjemrejsestyrelsen["Hjemrejsestyrelsen"]:::instans
    naevn_huslejenaevn["Huslejenævn (kommunale)"]:::klage
    fond_impact_fund_denmark["Impact Fund Denmark (IFDK)"]:::instans
    naevn_indsamlingsnaevnet["Indsamlingsnævnet"]:::klage
    org_institut_for_menneskerettigheder["Institut for Menneskerettigheder – Danmarks Nationale Menneskerettighedsinstitution"]:::instans
    naevn_jernbanenaevnet["Jernbanenævnet"]:::klage
    naevn_jordfordelingskommissionerne["Jordfordelingskommissionerne"]:::klage
    naevn_jordkoebsnaevn["Jordkøbsnævnene"]:::klage
    naevn_kursusudvalget_advokatuddannelsen["Justitsministeriets Kursusudvalg for advokatuddannelsen"]:::klage
    raad_kemikalieforum["Kemikalieforum"]:::instans
    raad_kirkegaardsbestyrelser["Kirkegårdsbestyrelser"]:::instans
    naevn_klagenaevnet_specialundervisning["Klagenævnet for Specialundervisning"]:::klage
    naevn_tilstandsrapporter["Klagenævnet for Tilstandsrapporter"]:::klage
    naevn_klagenaevnet_for_udbud["Klagenævnet for Udbud"]:::klage
    sty_klimadatastyrelsen["Klimadatastyrelsen (nedlagt)"]:::nedlagt
    raad_klimaraadet["Klimarådet"]:::instans
    sty_kommissarius_jylland["Kommissarius ved Statens Ekspropriationer i Jylland"]:::instans
    sty_kommissarius_oeerne["Kommissarius ved Statens Ekspropriationer på Øerne"]:::instans
    naevn_kommunernes_loenningsnaevn["Kommunernes Lønningsnævn"]:::klage
    sty_konkurrence_og_forbrugerstyrelsen["Konkurrence- og Forbrugerstyrelsen"]:::instans
    naevn_konkurrenceankenaevnet["Konkurrenceankenævnet"]:::klage
    raad_konkursraadet["Konkursrådet"]:::instans
    raad_kosmetikraadet["Kosmetikrådet"]:::instans
    sty_kulturarvsstyrelsen["Kulturarvsstyrelsen (nedlagt)"]:::nedlagt
    sty_kulturstyrelsen["Kulturstyrelsen (nedlagt)"]:::nedlagt
    naevn_kulturvaerdiudvalget["Kulturværdiudvalget"]:::klage
    naevn_kvalifikationsnaevnet["Kvalifikationsnævnet"]:::klage
    sty_kystdirektoratet["Kystdirektoratet"]:::instans
    sty_landbrugsstyrelsen["Landbrugsstyrelsen (nedlagt)"]:::nedlagt
    naevn_landinspektoernaevnet["Landinspektørnævnet"]:::klage
    fond_landsbyggefonden["Landsbyggefonden"]:::instans
    naevn_landsskatteretten["Landsskatteretten"]:::klage
    naevn_ligebehandlingsnaevnet["Ligebehandlingsnævnet"]:::klage
    raad_laegemiddelnaevnet["Lægemiddelnævnet"]:::instans
    sty_laegemiddelstyrelsen["Lægemiddelstyrelsen"]:::instans
    fond_ld_fonde["Lønmodtagernes Dyrtidsfond (LD Fonde)"]:::instans
    fond_loenmodtagernes_feriemidler["Lønmodtagernes Fond for Tilgodehavende Feriemidler (Lønmodtagernes Feriemidler)"]:::instans
    fond_loenmodtagernes_garantifond["Lønmodtagernes Garantifond (LG)"]:::instans
    raad_loenningsraadet["Lønningsrådet"]:::instans
    sty_medarbejder_og_kompetencestyrelsen["Medarbejder- og Kompetencestyrelsen"]:::instans
    naevn_medicintilskudsnaevnet["Medicintilskudsnævnet"]:::klage
    naevn_medienaevnet["Medienævnet"]:::klage
    raad_medieraadet_boern_unge["Medierådet for Børn og Unge"]:::instans
    raad_menighedsraadene["Menighedsrådene"]:::instans
    naevn_miljoe_og_foedevareklagenaevnet["Miljø- og Fødevareklagenævnet"]:::klage
    naevn_miljoemaerkenaevnet["Miljømærkenævnet"]:::klage
    org_miljoemaerkning_danmark["Miljømærkning Danmark"]:::kilde
    raad_miljoeskadeudvalget["Miljøskadeudvalget"]:::instans
    sty_miljoestyrelsen["Miljøstyrelsen"]:::instans
    naevn_motorankenaevn["Motorankenævn"]:::klage
    sty_motorstyrelsen["Motorstyrelsen"]:::instans
    naevn_museumsnaevnet["Museumsnævnet"]:::klage
    raad_muslingeudvalget["Muslingeudvalget (Udvalget for Muslingeproduktion)"]:::instans
    naevn_maeglings_og_klageinstitutionen["Mæglings- og klageinstitutionen for ansvarlig virksomhedsadfærd"]:::klage
    naevn_national_videnskabsetisk_komite["National Videnskabsetisk Komité (NVK)"]:::klage
    org_nationalmuseet["Nationalmuseet"]:::instans
    sty_nationalt_id_center["Nationalt ID-center (NIDC)"]:::instans
    naevn_natur_og_miljoeklagenaevnet["Natur- og Miljøklagenævnet (nedlagt)"]:::nedlagt
    sty_naturstyrelsen["Naturstyrelsen"]:::instans
    org_naviair["Naviair"]:::instans
    fond_nordsoefonden["Nordsøfonden"]:::instans
    sty_naevnenes_hus["Nævnenes Hus"]:::instans
    naevn_helbredsnaevnet["Nævnet for Helbredsbedømmelser i Tjenestemandssager (Helbredsnævnet)"]:::klage
    naevn_videnskabelig_uredelighed["Nævnet for Videnskabelig Uredelighed (NVU)"]:::klage
    raad_offshoresikkerhedsraadet["Offshoresikkerhedsrådet"]:::instans
    naevn_ophavsretslicensnaevnet["Ophavsretslicensnævnet"]:::klage
    naevn_mink_overerstatningskommissioner["Overerstatnings- og taksationskommissionerne (mink)"]:::klage
    raad_partnerskab_for_global_udvikling["Partnerskab for Global Udvikling (PGU)"]:::instans
    sty_patent_og_varemaerkestyrelsen["Patent- og Varemærkestyrelsen"]:::instans
    org_patienterstatningen["Patienterstatningen"]:::kilde
    sty_personelkommandoen["Personelkommandoen"]:::instans
    sty_plan_og_landdistriktsstyrelsen["Plan- og Landdistriktsstyrelsen"]:::instans
    naevn_planklagenaevnet["Planklagenævnet"]:::klage
    sty_planstyrelsen["Planstyrelsen (nedlagt)"]:::nedlagt
    naevn_plantenyhedsnaevnet["Plantenyhedsnævnet"]:::klage
    sty_politiets_efterretningstjeneste["Politiets Efterretningstjeneste (PET)"]:::instans
    raad_politiklageraadet["Politiklagerådet"]:::instans
    sty_politikredsene["Politikredsene (politidirektørerne)"]:::instans
    naevn_pressenaevnet["Pressenævnet"]:::klage
    naevn_procesbevillingsnaevnet["Procesbevillingsnævnet"]:::klage
    org_professionshoejskolerne["Professionshøjskolerne"]:::instans
    tilsyn_provstiudvalgene["Provstiudvalgene"]:::instans
    naevn_radio_og_tv_naevnet["Radio- og tv-nævnet"]:::klage
    raad_retslaegeraadet["Retslægerådet"]:::instans
    raad_retsplejeraadet["Retsplejerådet"]:::instans
    naevn_revisornaevnet["Revisornævnet"]:::klage
    sty_rigsadvokaten["Rigsadvokaten"]:::instans
    org_rigsarkivet["Rigsarkivet"]:::instans
    sty_rigsombudsmanden_i_groenland["Rigsombudsmanden i Grønland"]:::instans
    sty_rigsombudsmanden_paa_faeroeerne["Rigsombudsmanden på Færøerne"]:::instans
    sty_rigspolitiet["Rigspolitiet"]:::instans
    raad_el_og_gasteknisk_sikkerhed["Rådet for El- og Gasteknisk Sikkerhed"]:::instans
    raad_groenlands_retsvaesen["Rådet for Grønlands Retsvæsen"]:::instans
    raad_for_menneskerettigheder["Rådet for Menneskerettigheder"]:::instans
    raad_offerfonden["Rådet for Offerfonden"]:::instans
    raad_socialt_udsatte["Rådet for Socialt Udsatte"]:::instans
    raad_voksen_og_efteruddannelse["Rådet for Voksen- og Efteruddannelse (VEU-rådet)"]:::instans
    raad_grundlaeggende_erhvervsrettede_uddannelser["Rådet for de Grundlæggende Erhvervsrettede Uddannelser (REU)"]:::instans
    raad_aldersvenligt_danmark["Rådet for et aldersvenligt Danmark"]:::instans
    org_seniorpensionsenheden["Seniorpensionsenheden"]:::instans
    sty_sikkerhedsstyrelsen["Sikkerhedsstyrelsen (nedlagt)"]:::nedlagt
    naevn_skatteankenaevn["Skatteankenævn"]:::klage
    sty_skatteankestyrelsen["Skatteankestyrelsen"]:::instans
    sty_skatteforvaltningen["Skatteforvaltningen"]:::instans
    raad_skatteraadet["Skatterådet"]:::instans
    sty_skattestyrelsen["Skattestyrelsen"]:::instans
    sty_skibsregistrator["Skibsregistrator (Det Digitale Skibsregister, Dansk Skibsregister og Dansk Internationalt Skibsregister)"]:::instans
    raad_skibstilsynsraadet["Skibstilsynsrådet"]:::instans
    raad_skovraadet["Skovrådet"]:::instans
    sty_slots_og_kulturstyrelsen["Slots- og Kulturstyrelsen"]:::instans
    sty_social_og_boligstyrelsen["Social- og Boligstyrelsen"]:::instans
    org_soroe_akademis_skole["Sorø Akademis Skole"]:::instans
    sty_spillemyndigheden["Spillemyndigheden"]:::instans
    sty_statens_administration["Statens Administration"]:::instans
    sty_statens_brandinspektion["Statens Brandinspektion (nedlagt)"]:::nedlagt
    sty_statens_it["Statens It"]:::instans
    raad_statens_it_raad["Statens It-råd"]:::instans
    fond_statens_kunstfond["Statens Kunstfond"]:::instans
    sty_statens_serum_institut["Statens Serum Institut"]:::instans
    sty_statsadvokaterne["Statsadvokaterne"]:::instans
    org_statsforvaltningen["Statsforvaltningen (nedlagt)"]:::nedlagt
    raad_stednavneudvalget["Stednavneudvalget"]:::instans
    raad_stiftsraadene["Stiftsrådene"]:::instans
    tilsyn_stiftsoevrighederne["Stiftsøvrighederne"]:::instans
    raad_straffelovraadet["Straffelovrådet"]:::instans
    raad_strafferetsplejeudvalget["Strafferetsplejeudvalget"]:::instans
    sty_studievalg_danmark["Studievalg Danmark"]:::instans
    sty_star["Styrelsen for Arbejdsmarked og Rekruttering (STAR)"]:::instans
    sty_styrelsen_for_forsyningssikkerhed["Styrelsen for Forsyningssikkerhed (nedlagt)"]:::nedlagt
    sty_groen_arealomlaegning_og_vandmiljoe["Styrelsen for Grøn Arealomlægning og Vandmiljø (SGAV)"]:::instans
    sty_siri["Styrelsen for International Rekruttering og Integration (SIRI)"]:::instans
    sty_stil["Styrelsen for It og Læring (STIL)"]:::instans
    sty_styrelsen_for_patientklager["Styrelsen for Patientklager"]:::instans
    sty_styrelsen_for_patientsikkerhed["Styrelsen for Patientsikkerhed"]:::instans
    sty_styrelsen_for_samfundssikkerhed["Styrelsen for Samfundssikkerhed"]:::instans
    sty_stuk["Styrelsen for Undervisning og Kvalitet (STUK)"]:::instans
    org_sund_og_baelt_holding["Sund og Bælt Holding A/S"]:::instans
    sty_sundhedsdatastyrelsen["Sundhedsdatastyrelsen"]:::instans
    sty_sundhedsstyrelsen["Sundhedsstyrelsen"]:::instans
    naevn_sundhedsvaesenets_disciplinaernaevn["Sundhedsvæsenets Disciplinærnævn"]:::klage
    naevn_sydslesvigudvalget["Sydslesvigudvalget"]:::klage
    sty_soefartsstyrelsen["Søfartsstyrelsen"]:::instans
    org_tv2_danmark["TV 2/DANMARK A/S"]:::instans
    naevn_taksationskommissionen["Taksationskommissionen (naturbeskyttelsesloven)"]:::klage
    naevn_taksationsmyndighederne["Taksationskommissionerne og overtaksationskommissionerne (efter vejloven)"]:::klage
    naevn_ve_taksationsmyndigheden["Taksationsmyndigheden (VE-lovens værditabs- og salgsoptionsordning)"]:::klage
    org_team_danmark["Team Danmark"]:::instans
    naevn_teleklagenaevnet["Teleklagenævnet"]:::klage
    raad_terrorforsikringsraadet["Terrorforsikringsrådet"]:::instans
    tilsyn_efterretningstjenesterne["Tilsynet med Efterretningstjenesterne (TET)"]:::instans
    tilsyn_it_tilsynet["Tilsynet med told- og skatteforvaltningens it-område (It-tilsynet)"]:::instans
    raad_tilsynsraadet["Tilsynsrådet (STAR) (nedlagt)"]:::nedlagt
    raad_tilsynsraadet_indsattes_beskaeftigelse["Tilsynsrådet vedrørende beskæftigelse af indsatte"]:::instans
    naevn_tipsungdomsnaevnet["Tipsungdomsnævnet"]:::klage
    sty_toldstyrelsen["Toldstyrelsen"]:::instans
    sty_trafikstyrelsen["Trafikstyrelsen"]:::instans
    naevn_tvangsbehandlingsnaevnet["Tvangsbehandlingsnævnet"]:::klage
    naevn_tvistighedsnaevnet["Tvistighedsnævnet"]:::klage
    org_udbetaling_danmark["Udbetaling Danmark"]:::instans
    sty_uddannelses_og_forskningsstyrelsen["Uddannelses- og Forskningsstyrelsen"]:::instans
    naevn_udlaendingenaevnet["Udlændingenævnet"]:::klage
    sty_udlaendingestyrelsen["Udlændingestyrelsen"]:::instans
    raad_udvalget_for_forsoegsdyr_og_alternativer["Udvalget for Forsøgsdyr og Alternativer"]:::instans
    sty_udviklings_og_forenklingsstyrelsen["Udviklings- og Forenklingsstyrelsen"]:::instans
    naevn_ungdomskriminalitetsnaevnet["Ungdomskriminalitetsnævnet"]:::klage
    org_universiteterne["Universiteterne (de otte danske universiteter)"]:::instans
    org_vive["VIVE – Det Nationale Forsknings- og Analysecenter for Velfærd"]:::instans
    naevn_valgnaevnet["Valgnævnet"]:::klage
    tilsyn_vandsektortilsynet["Vandsektortilsynet"]:::instans
    sty_vejdirektoratet["Vejdirektoratet"]:::instans
    org_veterancentret["Veterancentret"]:::instans
    raad_vildtforvaltningsraadet["Vildtforvaltningsrådet"]:::instans
    org_visitdenmark["VisitDenmark"]:::instans
    naevn_vurderingsankenaevn["Vurderingsankenævn"]:::klage
    sty_vurderingsstyrelsen["Vurderingsstyrelsen"]:::instans
    naevn_vaernepligtsnaevnet["Værnepligtsnævnet"]:::klage
    raad_paragraf_7_udvalget_fiskeri["§ 7-udvalget (Udvalget for Rekreativt Fiskeri, Ferskvandsfiskeri og Fiskepleje)"]:::instans
    raad_aeldreraad["Ældreråd (kommunale)"]:::instans
    tilsyn_aeldretilsynet["Ældretilsynet (tværkommunalt: Ældretilsyn Nord, Syd og Øst)"]:::instans
    sty_oekonomistyrelsen["Økonomistyrelsen"]:::instans
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| naevn_arbejdsmiljoeklagenaevnet
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| org_nfa
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| org_udbetaling_danmark
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| raad_arbejdsmarkedsraadet
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| raad_arbejdsmiljoeraadet
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| sty_arbejdstilsynet
    min_boern_aeldre_og_bolig -->|ressortansvar| fond_blandede_byer
    min_boern_aeldre_og_bolig -->|ressortansvar| fond_byggeskadefonden
    min_boern_aeldre_og_bolig -->|ressortansvar| fond_byggeskadefonden_bygningsfornyelse
    min_boern_aeldre_og_bolig -->|ressortansvar| fond_grundejernes_investeringsfond
    min_boern_aeldre_og_bolig -->|ressortansvar| fond_landsbyggefonden
    min_boern_aeldre_og_bolig -->|ressortansvar| naevn_beboerklagenaevn
    min_boern_aeldre_og_bolig -.->|ressortansvar| naevn_byggeklageenheden
    min_boern_aeldre_og_bolig -->|ressortansvar| naevn_huslejenaevn
    min_by_land_og_kirke -->|ressortansvar| sty_plan_og_landdistriktsstyrelsen
    min_by_land_og_transport -->|ressortansvar| naevn_taksationsmyndighederne
    min_by_land_og_transport -->|ressortansvar| sty_faerdselsstyrelsen
    min_by_land_og_transport -->|ressortansvar| sty_plan_og_landdistriktsstyrelsen
    min_by_land_og_transport -->|ressortansvar| sty_vejdirektoratet
    min_erhverv -->|ressortansvar| naevn_energiklagenaevnet
    min_erhverv -.->|ressortansvar| naevn_erhvervsankenaevnet
    min_erhverv -->|ressortansvar| naevn_klagenaevnet_for_udbud
    min_erhverv -.->|ressortansvar| naevn_konkurrenceankenaevnet
    min_erhverv -->|ressortansvar| naevn_miljoe_og_foedevareklagenaevnet
    min_erhverv -->|ressortansvar| naevn_planklagenaevnet
    min_erhverv -->|ressortansvar| raad_el_og_gasteknisk_sikkerhed
    min_erhverv -->|ressortansvar| sty_erhvervsstyrelsen
    min_erhverv -->|ressortansvar| sty_konkurrence_og_forbrugerstyrelsen
    min_erhverv -->|ressortansvar| sty_naevnenes_hus
    min_erhverv -->|ressortansvar| sty_sikkerhedsstyrelsen
    min_erhverv -->|ressortansvar| tilsyn_vandsektortilsynet
    min_forsvar -->|ressortansvar| sty_beredskabsstyrelsen
    min_indenrigs_og_bolig -->|ressortansvar| sty_bolig_og_planstyrelsen
    min_justits -->|ressortansvar| sty_civilstyrelsen
    min_justits -->|ressortansvar| sty_domstolsstyrelsen
    min_justits -->|ressortansvar| sty_rigsadvokaten
    min_klima_energi_og_forsyning -->|ressortansvar| naevn_landinspektoernaevnet
    min_klima_energi_og_forsyning -->|ressortansvar| org_energinet
    min_klima_energi_og_forsyning -->|ressortansvar| raad_klimaraadet
    min_klima_energi_og_forsyning -->|ressortansvar| sty_energistyrelsen
    min_klima_energi_og_forsyning -->|ressortansvar| sty_geodatastyrelsen
    min_klima_energi_og_forsyning -->|ressortansvar| sty_klimadatastyrelsen
    min_klima_energi_og_forsyning -->|ressortansvar| tilsyn_energitilsynet
    min_klima_energi_og_forsyning -->|ressortansvar| tilsyn_forsyningstilsynet
    min_kultur -->|ressortansvar| raad_det_saerlige_bygningssyn
    min_kultur -->|ressortansvar| sty_kulturarvsstyrelsen
    min_kultur -->|ressortansvar| sty_kulturstyrelsen
    min_kultur -->|ressortansvar| sty_slots_og_kulturstyrelsen
    min_miljoe -->|ressortansvar| naevn_natur_og_miljoeklagenaevnet
    min_miljoe -->|ressortansvar| sty_by_og_landskabsstyrelsen
    min_miljoe -->|ressortansvar| sty_kystdirektoratet
    min_miljoe -->|ressortansvar| sty_miljoestyrelsen
    min_miljoe -->|ressortansvar| sty_planstyrelsen
    min_miljoe_og_ligestilling -->|ressortansvar| sty_kystdirektoratet
    min_miljoe_og_ligestilling -->|ressortansvar| sty_miljoestyrelsen
    min_natur_og_dyrevelfaerd -->|ressortansvar| naevn_fredningsnaevn
    min_natur_og_dyrevelfaerd -->|ressortansvar| naevn_taksationskommissionen
    min_natur_og_dyrevelfaerd -->|ressortansvar| sty_groen_arealomlaegning_og_vandmiljoe
    min_natur_og_dyrevelfaerd -->|ressortansvar| sty_landbrugsstyrelsen
    min_natur_og_dyrevelfaerd -->|ressortansvar| sty_naturstyrelsen
    min_oekonomi_og_indenrigs -->|ressortansvar| org_statsforvaltningen
    min_samfundssikkerhed_og_beredskab -->|ressortansvar| sty_beredskabsstyrelsen
    min_samfundssikkerhed_og_beredskab -->|ressortansvar| sty_styrelsen_for_forsyningssikkerhed
    min_samfundssikkerhed_og_beredskab -->|ressortansvar| sty_styrelsen_for_samfundssikkerhed
    min_skat_og_vaekst -->|ressortansvar| sty_vurderingsstyrelsen
    min_social -->|ressortansvar| sty_ankestyrelsen
    min_social -->|ressortansvar| sty_social_og_boligstyrelsen
    min_skat_og_vaekst -->|ressortansvar| sty_skatteforvaltningen
    min_skat_og_vaekst -->|ressortansvar| sty_skattestyrelsen
    min_skat_og_vaekst -->|ressortansvar| sty_toldstyrelsen
    min_skat_og_vaekst -->|ressortansvar| sty_gaeldsstyrelsen
    min_skat_og_vaekst -->|ressortansvar| sty_motorstyrelsen
    min_skat_og_vaekst -->|ressortansvar| sty_udviklings_og_forenklingsstyrelsen
    min_skat_og_vaekst -->|ressortansvar| sty_administrations_og_servicestyrelsen
    min_skat_og_vaekst -->|ressortansvar| sty_skatteankestyrelsen
    min_skat_og_vaekst -->|ressortansvar| sty_spillemyndigheden
    min_skat_og_vaekst -->|ressortansvar| raad_skatteraadet
    min_skat_og_vaekst -->|ressortansvar| naevn_landsskatteretten
    min_skat_og_vaekst -->|ressortansvar| naevn_skatteankenaevn
    min_skat_og_vaekst -->|ressortansvar| naevn_vurderingsankenaevn
    min_skat_og_vaekst -->|ressortansvar| naevn_motorankenaevn
    min_skat_og_vaekst -->|ressortansvar| tilsyn_it_tilsynet
    min_sundhed_og_kirke -->|ressortansvar| sty_sundhedsstyrelsen
    min_sundhed_og_kirke -->|ressortansvar| sty_styrelsen_for_patientsikkerhed
    min_sundhed_og_kirke -->|ressortansvar| sty_styrelsen_for_patientklager
    min_sundhed_og_kirke -->|ressortansvar| sty_laegemiddelstyrelsen
    min_sundhed_og_kirke -->|ressortansvar| sty_sundhedsdatastyrelsen
    min_sundhed_og_kirke -->|ressortansvar| sty_statens_serum_institut
    min_sundhed_og_kirke -->|ressortansvar| naevn_sundhedsvaesenets_disciplinaernaevn
    min_sundhed_og_kirke -->|ressortansvar| naevn_ankenaevnet_for_patienterstatningen
    min_sundhed_og_kirke -->|ressortansvar| naevn_tvangsbehandlingsnaevnet
    min_sundhed_og_kirke -->|ressortansvar| naevn_ankenaevnet_for_tilsynsafgoerelser
    min_sundhed_og_kirke -->|ressortansvar| naevn_det_psykiatriske_ankenaevn
    min_sundhed_og_kirke -->|ressortansvar| naevn_det_psykiatriske_patientklagenaevn
    min_sundhed_og_kirke -->|ressortansvar| raad_laegemiddelnaevnet
    min_sundhed_og_kirke -->|ressortansvar| org_patienterstatningen
    min_skat_og_vaekst -->|ressortansvar| sty_finanstilsynet
    min_skat_og_vaekst -->|ressortansvar| org_finansiel_stabilitet
    min_skat_og_vaekst -->|ressortansvar| raad_det_systemiske_risikoraad
    min_udlaendinge_og_integration -->|ressortansvar| sty_udlaendingestyrelsen
    min_udlaendinge_og_integration -->|ressortansvar| sty_siri
    min_udlaendinge_og_integration -->|ressortansvar| sty_hjemrejsestyrelsen
    min_udlaendinge_og_integration -->|ressortansvar| naevn_udlaendingenaevnet
    min_udlaendinge_og_integration -->|ressortansvar| naevn_flygtningenaevnet
    min_social -.->|ressortansvar| naevn_socialfaglige_naevn_magtanvendelse
    min_social -->|ressortansvar| raad_boerneraadet
    min_social -->|ressortansvar| raad_det_centrale_handicapraad
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| sty_star
    min_beskaeftigelse_og_ligestilling -.->|ressortansvar| org_seniorpensionsenheden
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| org_arbejdsmarkedets_erhvervssikring
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| fond_loenmodtagernes_garantifond
    min_beskaeftigelse_og_ligestilling -.->|ressortansvar| org_atp
    min_beskaeftigelse_og_ligestilling -.->|ressortansvar| naevn_ankenaevn_atp
    min_beskaeftigelse_og_ligestilling -.->|ressortansvar| raad_tilsynsraadet
    min_by_land_og_transport -->|ressortansvar| sty_trafikstyrelsen
    min_by_land_og_transport -.->|ressortansvar| sty_banedanmark
    min_by_land_og_transport -->|ressortansvar| naevn_jernbanenaevnet
    min_by_land_og_transport -->|ressortansvar| sty_havarikommissionen
    min_erhverv -->|ressortansvar| sty_foedevarestyrelsen
    min_natur_og_dyrevelfaerd -.->|ressortansvar| raad_det_dyreetiske_raad
    min_natur_og_dyrevelfaerd -.->|ressortansvar| tilsyn_dyreforsoegstilsynet
    min_erhverv -->|ressortansvar| sty_soefartsstyrelsen
    min_erhverv -->|ressortansvar| naevn_ankenaevnet_for_soefartsforhold
    min_erhverv -->|ressortansvar| raad_skibstilsynsraadet
    min_erhverv -->|ressortansvar| sty_den_maritime_havarikommission
    min_justits -->|ressortansvar| tilsyn_datatilsynet
    min_justits -->|ressortansvar| raad_dataraadet
    min_justits -->|ressortansvar| sty_rigspolitiet
    min_justits -->|ressortansvar| sty_politikredsene
    min_justits -->|ressortansvar| sty_statsadvokaterne
    min_justits -->|ressortansvar| sty_politiklagemyndigheden
    min_justits -->|ressortansvar| sty_danmarks_faengsler
    min_justits -->|ressortansvar| naevn_erstatningsnaevnet
    min_justits -->|ressortansvar| naevn_ungdomskriminalitetsnaevnet
    min_erhverv -.->|ressortansvar| naevn_tvistighedsnaevnet
    min_social -->|ressortansvar| naevn_ligebehandlingsnaevnet
    min_erhverv -->|ressortansvar| ombud_forbrugerombudsmanden
    min_erhverv -.->|ressortansvar| naevn_forbrugerklagenaevnet
    min_erhverv -->|ressortansvar| sty_patent_og_varemaerkestyrelsen
    min_erhverv -.->|ressortansvar| naevn_ankenaevnet_patenter_varemaerker
    min_erhverv -.->|ressortansvar| naevn_revisornaevnet
    min_erhverv -.->|ressortansvar| naevn_disciplinaernaevnet_ejendomsmaeglere
    min_erhverv -.->|ressortansvar| naevn_bygningssagkyndige
    min_undervisning -->|ressortansvar| sty_stuk
    min_undervisning -->|ressortansvar| sty_stil
    min_undervisning -->|ressortansvar| naevn_klagenaevnet_specialundervisning
    min_erhverv -.->|ressortansvar| naevn_ankenaevn_oplaeringsvirksomheder
    min_social -->|ressortansvar| sty_familieretshuset
    min_social -->|ressortansvar| naevn_adoptionsnaevnet
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| sty_digitaliseringsstyrelsen
    min_erhverv -.->|ressortansvar| naevn_teleklagenaevnet
    min_justits -->|ressortansvar| naevn_indsamlingsnaevnet
    min_sundhed_og_kirke -->|ressortansvar| raad_menighedsraadene
    min_sundhed_og_kirke -.->|ressortansvar| raad_kirkegaardsbestyrelser
    min_sundhed_og_kirke -->|ressortansvar| tilsyn_biskopperne
    min_sundhed_og_kirke -->|ressortansvar| tilsyn_stiftsoevrighederne
    min_sundhed_og_kirke -->|ressortansvar| tilsyn_provstiudvalgene
    min_sundhed_og_kirke -->|ressortansvar| raad_raadgivende_udvalg_trossamfund
    min_justits -->|ressortansvar| naevn_pressenaevnet
    min_kultur -->|ressortansvar| naevn_radio_og_tv_naevnet
    min_kultur -->|ressortansvar| naevn_ophavsretslicensnaevnet
    min_kultur -->|ressortansvar| naevn_biblioteksafgiftsnaevnet
    min_kultur -->|ressortansvar| raad_dansk_sprognaevn
    min_sundhed_og_kirke -.->|ressortansvar| naevn_abortnaevnet
    min_sundhed_og_kirke -.->|ressortansvar| naevn_abortankenaevnet
    min_justits -.->|ressortansvar| tilsyn_bevismiddeltilsynet
    min_erhverv -.->|ressortansvar| naevn_byfornyelsesnaevnet
    min_sundhed_og_kirke -.->|ressortansvar| naevn_ankenaevnet_for_besoegsrestriktioner
    min_by_land_og_transport -->|ressortansvar| org_sund_og_baelt_holding
    min_kultur -->|ressortansvar| naevn_tipsungdomsnaevnet
    min_erhverv -->|ressortansvar| naevn_tilstandsrapporter
    min_klima_energi_og_forsyning -->|ressortansvar| naevn_ve_taksationsmyndigheden
    min_social -->|ressortansvar| naevn_adoptionssamraadet
    min_erhverv -.->|ressortansvar| sty_skibsregistrator
    min_natur_og_dyrevelfaerd -->|ressortansvar| org_danmarks_miljoeportal
    min_social -.->|ressortansvar| naevn_ankenaevnet_for_su
    min_klima_energi_og_forsyning -->|ressortansvar| sty_dmi_kort_og_grunddata
    min_justits -->|ressortansvar| raad_det_veterinaere_sundhedsraad
    min_undervisning -->|ressortansvar| org_arbejdsgivernes_uddannelsesbidrag
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| fond_loenmodtagernes_feriemidler
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| sty_uddannelses_og_forskningsstyrelsen
    min_klima_energi_og_forsyning -.->|ressortansvar| naevn_miljoemaerkenaevnet
    min_kultur -->|ressortansvar| naevn_museumsnaevnet
    min_justits -->|ressortansvar| raad_retslaegeraadet
    min_sundhed_og_kirke -.->|ressortansvar| org_det_forberedende_digital_sundhed_danmark
    min_justits -->|ressortansvar| naevn_bibeskaeftigelsesnaevnet
    min_justits -->|ressortansvar| raad_dommerudnaevnelsesraadet
    min_justits -->|ressortansvar| naevn_procesbevillingsnaevnet
    min_forskning_uddannelse_og_digitalisering -.->|ressortansvar| naevn_videnskabelig_uredelighed
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| raad_akkrediteringsraadet
    min_forskning_uddannelse_og_digitalisering -.->|ressortansvar| naevn_kvalifikationsnaevnet
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| org_universiteterne
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| org_erhvervsakademierne
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| org_professionshoejskolerne
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| sty_danmarks_statistik
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| fond_danmarks_frie_forskningsfond
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| raad_dfir
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| fond_danmarks_innovationsfond
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| fond_danmarks_grundforskningsfond
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| sty_studievalg_danmark
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| raad_ruvu
    min_forsvar -->|ressortansvar| sty_forsvarskommandoen
    min_forsvar -->|ressortansvar| sty_forsvarsministeriets_auditoerkorps
    min_forsvar -->|ressortansvar| sty_generalauditoeren
    min_forsvar -->|ressortansvar| sty_auditoeren
    min_forsvar -->|ressortansvar| sty_forsvarets_efterretningstjeneste
    min_justits -->|ressortansvar| tilsyn_efterretningstjenesterne
    min_forsvar -->|ressortansvar| sty_personelkommandoen
    min_forsvar -->|ressortansvar| org_forsvarsakademiet
    min_forsvar -->|ressortansvar| sty_etablissement_og_terraenkommandoen
    min_forsvar -->|ressortansvar| org_veterancentret
    min_forsvar -->|ressortansvar| sty_hjemmevaernskommandoen
    min_forsvar -->|ressortansvar| sty_forsvarsministeriets_materiel_og_indkoebsstyrelse
    min_forsvar -->|ressortansvar| sty_forsvarsministeriets_regnskabsstyrelse
    min_forsvar -.->|ressortansvar| naevn_disciplinarnaevnet
    min_forsvar -.->|ressortansvar| naevn_vaernepligtsnaevnet
    min_udenrigs -->|ressortansvar| sty_eksportraadet
    min_udenrigs -.->|ressortansvar| naevn_eksportfremmebevillingsudvalget
    min_udenrigs -.->|ressortansvar| fond_impact_fund_denmark
    min_udenrigs -.->|ressortansvar| org_institut_for_menneskerettigheder
    min_udenrigs -.->|ressortansvar| raad_for_menneskerettigheder
    min_udenrigs -.->|ressortansvar| org_diis
    min_udenrigs -.->|ressortansvar| org_dipd
    min_udenrigs -->|ressortansvar| raad_eksternt_fagligt_panel
    min_udenrigs -->|ressortansvar| raad_partnerskab_for_global_udvikling
    min_udenrigs -->|ressortansvar| org_danida_fellowship_centre
    min_udenrigs -.->|ressortansvar| raad_forskningsfagligt_udvalg_udviklingsforskning
    min_oekonomi_og_indenrigs -->|ressortansvar| naevn_valgnaevnet
    min_oekonomi_og_indenrigs -->|ressortansvar| naevn_kommunernes_loenningsnaevn
    min_oekonomi_og_indenrigs -->|ressortansvar| raad_de_oekonomiske_raad
    min_oekonomi_og_indenrigs -->|ressortansvar| org_vive
    min_sundhed_og_kirke -->|ressortansvar| naevn_national_videnskabsetisk_komite
    min_boern_aeldre_og_bolig -.->|ressortansvar| raad_aeldreraad
    min_boern_aeldre_og_bolig -.->|ressortansvar| tilsyn_aeldretilsynet
    min_boern_aeldre_og_bolig -->|ressortansvar| raad_aldersvenligt_danmark
    min_justits -.->|ressortansvar| raad_politiklageraadet
    min_justits -->|ressortansvar| raad_offerfonden
    min_justits -.->|ressortansvar| naevn_kursusudvalget_advokatuddannelsen
    min_justits -->|ressortansvar| naevn_erstatningsnaevnet_groenland
    min_justits -->|ressortansvar| raad_retsplejeraadet
    min_justits -->|ressortansvar| raad_straffelovraadet
    min_justits -->|ressortansvar| raad_strafferetsplejeudvalget
    min_justits -->|ressortansvar| raad_konkursraadet
    min_justits -->|ressortansvar| raad_tilsynsraadet_indsattes_beskaeftigelse
    min_justits -->|ressortansvar| raad_kriminalpraeventive_raad
    min_justits -->|ressortansvar| raad_groenlands_retsvaesen
    min_justits -->|ressortansvar| raad_groenlandske_kriminalpraeventive_raad
    min_justits -->|ressortansvar| sty_politiets_efterretningstjeneste
    min_sundhed_og_kirke -.->|ressortansvar| raad_det_etiske_raad
    min_statsministeriet -->|ressortansvar| sty_rigsombudsmanden_i_groenland
    min_statsministeriet -->|ressortansvar| sty_rigsombudsmanden_paa_faeroeerne
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| fond_arbejdsmarkedets_fond_for_udstationerede
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| fond_ld_fonde
    min_beskaeftigelse_og_ligestilling -.->|ressortansvar| fond_arbejdsmarkedets_feriefond
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| raad_erhvervssygdomsudvalget
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| raad_offshoresikkerhedsraadet
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| raad_regionale_beskaeftigelsesraad
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| raad_strategiske_arbejdsmiljoeforskningsudvalg
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| raad_udvalget_for_udvikling_og_udredning
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| raad_videnskabelige_arbejdsmiljoeforskningsudvalg
    min_by_land_og_transport -.->|ressortansvar| naevn_havneklagenaevnet
    min_by_land_og_transport -->|ressortansvar| naevn_mink_erstatningskommissioner
    min_by_land_og_transport -->|ressortansvar| naevn_mink_overerstatningskommissioner
    min_by_land_og_transport -->|ressortansvar| sty_kommissarius_jylland
    min_by_land_og_transport -->|ressortansvar| sty_kommissarius_oeerne
    min_by_land_og_transport -->|ressortansvar| sty_bygningsstyrelsen
    min_by_land_og_transport -->|ressortansvar| org_dsb
    min_by_land_og_transport -->|ressortansvar| org_naviair
    min_by_land_og_transport -->|ressortansvar| org_visitdenmark
    min_erhverv -->|ressortansvar| org_danmarks_eksport_og_investeringsfond
    min_erhverv -->|ressortansvar| fond_nordsoefonden
    min_erhverv -.->|ressortansvar| raad_danmarks_erhvervsfremmebestyrelse
    min_erhverv -.->|ressortansvar| naevn_maeglings_og_klageinstitutionen
    min_erhverv -.->|ressortansvar| naevn_eksamensudvalget_revisorer
    min_finans -->|ressortansvar| sty_oekonomistyrelsen
    min_finans -->|ressortansvar| sty_medarbejder_og_kompetencestyrelsen
    min_finans -->|ressortansvar| naevn_helbredsnaevnet
    min_finans -.->|ressortansvar| raad_loenningsraadet
    min_finans -->|ressortansvar| raad_statens_it_raad
    min_finans -->|ressortansvar| sty_statens_administration
    min_finans -->|ressortansvar| sty_statens_it
    min_finans -->|ressortansvar| org_dream
    min_klima_energi_og_forsyning -->|ressortansvar| org_dansk_producentansvar
    min_klima_energi_og_forsyning -->|ressortansvar| org_geus
    min_klima_energi_og_forsyning -.->|ressortansvar| org_miljoemaerkning_danmark
    min_klima_energi_og_forsyning -->|ressortansvar| naevn_eudp_bestyrelsen
    min_miljoe -->|ressortansvar| naevn_bierhvervsfiskernaevnet
    min_miljoe -->|ressortansvar| raad_erhvervsfiskeriudvalget
    min_miljoe -->|ressortansvar| raad_muslingeudvalget
    min_miljoe -->|ressortansvar| raad_paragraf_7_udvalget_fiskeri
    min_miljoe -->|ressortansvar| raad_eu_fiskeriudvalget
    min_miljoe -.->|ressortansvar| naevn_mudp_bestyrelsen
    min_miljoe -.->|ressortansvar| raad_havnaturfondens_raadgivende_udvalg
    min_miljoe -->|ressortansvar| raad_kemikalieforum
    min_miljoe -->|ressortansvar| raad_miljoeskadeudvalget
    min_miljoe -.->|ressortansvar| raad_kosmetikraadet
    min_natur_og_dyrevelfaerd -->|ressortansvar| raad_vildtforvaltningsraadet
    min_natur_og_dyrevelfaerd -->|ressortansvar| raad_skovraadet
    min_natur_og_dyrevelfaerd -->|ressortansvar| fond_den_danske_klimaskovfond
    min_natur_og_dyrevelfaerd -->|ressortansvar| naevn_jordfordelingskommissionerne
    min_natur_og_dyrevelfaerd -.->|ressortansvar| raad_udvalget_for_forsoegsdyr_og_alternativer
    min_samfundssikkerhed_og_beredskab -->|ressortansvar| org_danpilot
    min_samfundssikkerhed_og_beredskab -->|ressortansvar| org_dansk_dekommissionering
    min_samfundssikkerhed_og_beredskab -.->|ressortansvar| raad_cybersikkerhedsraadet
    min_samfundssikkerhed_og_beredskab -.->|ressortansvar| naevn_disciplinaernaevnet_redningsberedskabet
    min_samfundssikkerhed_og_beredskab -.->|ressortansvar| naevn_ankenaevnet_disciplinaersager_redningsberedskabet
    min_skat_og_vaekst -.->|ressortansvar| raad_terrorforsikringsraadet
    min_skat_og_vaekst -.->|ressortansvar| fond_garantifonden_for_skadesforsikringsselskaber
    min_social -->|ressortansvar| raad_socialt_udsatte
    min_social -->|ressortansvar| fond_den_sociale_investeringsfond
    min_udlaendinge_og_integration -->|ressortansvar| sty_nationalt_id_center
    min_udlaendinge_og_integration -.->|ressortansvar| raad_det_nationale_integrationsraad
    min_undervisning -->|ressortansvar| org_fordelingssekretariatet
    min_undervisning -->|ressortansvar| raad_grundlaeggende_erhvervsrettede_uddannelser
    min_undervisning -->|ressortansvar| raad_voksen_og_efteruddannelse
    min_undervisning -->|ressortansvar| org_soroe_akademis_skole
    min_undervisning -->|ressortansvar| org_astra
    min_undervisning -->|ressortansvar| raad_unesco_nationalkommissionen
    min_kultur -->|ressortansvar| org_rigsarkivet
    min_kultur -->|ressortansvar| naevn_medienaevnet
    min_kultur -->|ressortansvar| raad_medieraadet_boern_unge
    min_kultur -->|ressortansvar| org_det_danske_filminstitut
    min_kultur -->|ressortansvar| naevn_kulturvaerdiudvalget
    min_kultur -->|ressortansvar| fond_statens_kunstfond
    min_kultur -->|ressortansvar| raad_stednavneudvalget
    min_kultur -->|ressortansvar| org_dr
    min_kultur -->|ressortansvar| org_nationalmuseet
    min_kultur -->|ressortansvar| raad_dansk_tegnsprogsraad
    min_kultur -->|ressortansvar| org_anti_doping_danmark
    min_kultur -->|ressortansvar| org_det_kgl_bibliotek
    min_kultur -->|ressortansvar| org_team_danmark
    min_kultur -->|ressortansvar| naevn_sydslesvigudvalget
    min_kultur -->|ressortansvar| naevn_europa_naevnet
    min_sundhed_og_kirke -.->|ressortansvar| naevn_videnskabsetiske_medicinske_komiteer
    min_sundhed_og_kirke -.->|ressortansvar| naevn_medicintilskudsnaevnet
    min_sundhed_og_kirke -->|ressortansvar| raad_epidemikommissionen
    min_sundhed_og_kirke -->|ressortansvar| raad_stiftsraadene
    min_sundhed_og_kirke -->|ressortansvar| raad_det_mellemkirkelige_raad
    min_sundhed_og_kirke -->|ressortansvar| org_folkekirkens_uddannelses_og_videnscenter
    min_sundhed_og_kirke -->|ressortansvar| org_folkekirkens_enhed_for_middelalderkirker
    min_sundhed_og_kirke -->|ressortansvar| org_folkekirkens_kirkemusikskoler
    min_beskaeftigelse_og_ligestilling -->|ressortansvar| naevn_ligebehandlingsnaevnet
    min_justits -.->|ressortansvar| sty_statens_brandinspektion
    min_finans -->|ressortansvar| org_evida
    min_natur_og_dyrevelfaerd -.->|ressortansvar| naevn_plantenyhedsnaevnet
    min_natur_og_dyrevelfaerd -.->|ressortansvar| naevn_jordkoebsnaevn
    min_kultur -->|ressortansvar| org_tv2_danmark
    min_kultur -->|ressortansvar| org_regionale_tv2_virksomheder
    min_social -->|ressortansvar| org_dukh
```

## Ministerområder

- [Beskæftigelses- og Ligestillingsministeriet](min-beskaeftigelse-og-ligestilling.md)
- [By-, Land- og Kirkeministeriet](min-by-land-og-kirke.md)
- [By-, Land- og Transportministeriet](min-by-land-og-transport.md)
- [Børne-, Ældre- og Boligministeriet](min-boern-aeldre-og-bolig.md)
- [Erhvervsministeriet](min-erhverv.md)
- [Finansministeriet](min-finans.md)
- [Forsknings-, Uddannelses- og Digitaliseringsministeriet](min-forskning-uddannelse-og-digitalisering.md)
- [Forsvarsministeriet](min-forsvar.md)
- [Indenrigs- og Boligministeriet](min-indenrigs-og-bolig.md)
- [Justitsministeriet](min-justits.md)
- [Klima-, Energi- og Forsyningsministeriet](min-klima-energi-og-forsyning.md)
- [Kulturministeriet](min-kultur.md)
- [Miljø- og Ligestillingsministeriet (2024-3/6/2026)](min-miljoe-og-ligestilling.md)
- [Miljøministeriet](min-miljoe.md)
- [Ministeriet for Grøn Trepart (29/8/2024-3/6/2026)](min-groen-trepart.md)
- [Ministeriet for Natur og Dyrevelfærd](min-natur-og-dyrevelfaerd.md)
- [Ministeriet for Samfundssikkerhed og Beredskab](min-samfundssikkerhed-og-beredskab.md)
- [Skatte- og Vækstministeriet](min-skat-og-vaekst.md)
- [Socialministeriet](min-social.md)
- [Statsministeriet](min-statsministeriet.md)
- [Sundheds- og Kirkeministeriet](min-sundhed-og-kirke.md)
- [Udenrigsministeriet](min-udenrigs.md)
- [Udlændinge- og Integrationsministeriet](min-udlaendinge-og-integration.md)
- [Undervisningsministeriet](min-undervisning.md)
- [Økonomi- og Indenrigsministeriet](min-oekonomi-og-indenrigs.md)
