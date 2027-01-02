# Ministeriet for Natur og Dyrevelfærd

> Genereret af `scripts/build.py` fra `registry.yaml` (dato 2026-10-28). Redigér ikke i hånden.
> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. Grå stiplede bokse = nedlagt/omdøbt/ophævet.

Noder: 142 · kanter: 275

```mermaid
flowchart LR
    classDef ministerium fill:#1f3a5f,stroke:#0d1b2a,color:#fff
    classDef instans fill:#d7e3f4,stroke:#1f3a5f,color:#0d1b2a
    classDef klage fill:#f6dcc2,stroke:#8a4b08,color:#3b1f00
    classDef retsakt fill:#e6f2e6,stroke:#2e6b2e,color:#103010
    classDef eu fill:#fff3b0,stroke:#7a6a00,color:#333
    classDef kilde fill:#eee,stroke:#666,color:#222
    classDef nedlagt fill:#fff,stroke:#999,color:#999,stroke-dasharray:4 3
    min_natur_og_dyrevelfaerd["Ministeriet for Natur og Dyrevelfærd"]:::ministerium
    eu_dir_2024_1785["Direktiv (EU) 2024/1785 om ændring af IE-direktivet"]:::eu
    eu_dir_2001_42["Direktiv 2001/42/EF om vurdering af bestemte planers og programmers indvirkning på miljøet (SMV)"]:::eu
    eu_dir_2003_4["Direktiv 2003/4/EF om offentlig adgang til miljøoplysninger"]:::eu
    eu_dir_2004_35["Direktiv 2004/35/EF om miljøansvar (miljøansvarsdirektivet)"]:::eu
    eu_dir_2010_75["Direktiv 2010/75/EU om industrielle emissioner (IED)"]:::eu
    eu_dir_2011_92["Direktiv 2011/92/EU om vurdering af visse offentlige og private projekters indvirkning på miljøet (VVM)"]:::eu
    eu_dir_2014_52["Direktiv 2014/52/EU om ændring af VVM-direktivet"]:::eu
    eu_dir_1991_676["Direktiv 91/676/EØF om beskyttelse af vand mod forurening forårsaget af nitrater, der stammer fra landbruget"]:::eu
    eu_dir_1992_43["Direktiv 92/43/EØF om bevaring af naturtyper samt vilde dyr og planter (habitatdirektivet)"]:::eu
    eu_dir_2008_105["Direktivet om miljøkvalitetskrav – direktiv 2008/105/EF af 16. december 2008"]:::eu
    eu_reg_2006_1907["Forordning (EF) nr. 1907/2006 (REACH)"]:::eu
    eu_dir_2009_147["Fuglebeskyttelsesdirektivet – direktiv 2009/147/EF af 30. november 2009"]:::eu
    eu_dir_2006_118["Grundvandsdirektivet – direktiv 2006/118/EF af 12. december 2006 om beskyttelse af grundvandet mod forurening og forringelse"]:::eu
    eu_reg_2024_1991["Naturgenopretningsforordningen – forordning (EU) 2024/1991 af 24. juni 2024"]:::eu
    eu_dir_2000_60["Vandrammedirektivet – direktiv 2000/60/EF af 23. oktober 2000"]:::eu
    fond_danak["DANAK (nationalt akkrediteringsorgan)"]:::instans
    org_danmarks_miljoeportal["Danmarks Miljøportal"]:::instans
    fond_den_danske_klimaskovfond["Den Danske Klimaskovfond"]:::instans
    raad_det_dyreetiske_raad["Det Dyreetiske Råd"]:::instans
    tilsyn_dyreforsoegstilsynet["Dyreforsøgstilsynet og Rådet for Dyreforsøg"]:::instans
    sty_energistyrelsen["Energistyrelsen"]:::instans
    kommune_alle["Kommunerne (98 kommunalbestyrelser)"]:::instans
    sty_kystdirektoratet["Kystdirektoratet"]:::instans
    sty_miljoestyrelsen["Miljøstyrelsen"]:::instans
    sty_naturstyrelsen["Naturstyrelsen"]:::instans
    sty_politikredsene["Politikredsene (politidirektørerne)"]:::instans
    raad_skovraadet["Skovrådet"]:::instans
    sty_groen_arealomlaegning_og_vandmiljoe["Styrelsen for Grøn Arealomlægning og Vandmiljø (SGAV)"]:::instans
    raad_udvalget_for_forsoegsdyr_og_alternativer["Udvalget for Forsøgsdyr og Alternativer"]:::instans
    raad_vildtforvaltningsraadet["Vildtforvaltningsrådet"]:::instans
    kilde_dk_jord["DK-Jord (kortlægning af jordforurening, V1/V2)"]:::kilde
    kilde_miljoeportal["Danmarks Miljøportal (miljoeportal.dk, DKjord, Danmarks Arealinformation)"]:::kilde
    kilde_dma["Digital MiljøAdministration (DMA, dma.mst.dk)"]:::kilde
    kilde_kgl_res_2024_08_29["Kongelig resolution af 29. august 2024 (oprettelse af Ministeriet for Grøn Trepart)"]:::kilde
    kilde_kgl_res_2026_06_03["Kongelig resolution af 3. juni 2026 (ressortændringer ved dannelsen af S-SF-M-RV-regeringen)"]:::kilde
    kilde_mfkn_afgoerelser["MFKN afgørelsesportal (mfkn.naevneneshus.dk)"]:::kilde
    kilde_mst_delegationsbreve["Miljøstyrelsens delegationsbreve og delegationsbekendtgørelse"]:::kilde
    kilde_mst_bref["Miljøstyrelsens liste over BREF-dokumenter og BAT-konklusioner"]:::kilde
    kilde_mst_stoejvejledninger["Miljøstyrelsens oversigt over støjvejledninger og støjbekendtgørelser"]:::kilde
    kilde_pkn_afgoerelser["Planklagenævnets afgørelser"]:::kilde
    kilde_fredningsregister["Register over fredningsafgørelser (fredningskendelser)"]:::kilde
    kilde_skovraadet_udtalelser["Skovrådets udtalelser og referater"]:::kilde
    kilde_udvalget_forsoegsdyr_udtalelser["Udtalelser og rapporter fra Udvalget for Forsøgsdyr og Alternativer"]:::kilde
    kilde_vildtforvaltningsraadet_referater["Vildtforvaltningsrådets referater og mødematerialer"]:::kilde
    kilde_mst_dk["mst.dk (Miljøstyrelsens hjemmeside)"]:::kilde
    dom_domstolene["Domstolene (byret, landsret, Højesteret)"]:::klage
    ombud_folketingets_ombudsmand["Folketingets Ombudsmand"]:::klage
    naevn_fredningsnaevn["Fredningsnævnene"]:::klage
    naevn_hegnsyn["Hegnsyn (kommunale)"]:::klage
    naevn_jordfordelingskommissionerne["Jordfordelingskommissionerne"]:::klage
    naevn_jordkoebsnaevn["Jordkøbsnævnene"]:::klage
    naevn_miljoe_og_foedevareklagenaevnet["Miljø- og Fødevareklagenævnet"]:::klage
    naevn_planklagenaevnet["Planklagenævnet"]:::klage
    naevn_plantenyhedsnaevnet["Plantenyhedsnævnet"]:::klage
    naevn_taksationskommissionen["Taksationskommissionen (naturbeskyttelsesloven)"]:::klage
    min_miljoe["Miljøministeriet"]:::ministerium
    sty_landbrugsstyrelsen["Landbrugsstyrelsen (nedlagt)"]:::nedlagt
    bek_ens_opgaver["Bekendtgørelse om Energistyrelsens opgaver og beføjelser"]:::retsakt
    bek_landbrugsstyrelsens_opgaver_og_befoejelser["Bekendtgørelse om Landbrugsstyrelsens opgaver og beføjelser"]:::retsakt
    bek_affaldstilsyn["Bekendtgørelse om affaldstilsyn (affaldstilsynsbekendtgørelsen)"]:::retsakt
    bek_brugerbetaling_miljoe["Bekendtgørelse om brugerbetaling for godkendelse, tilsyn m.v. (brugerbetalingsbekendtgørelsen)"]:::retsakt
    bek_gas_certificering_tredjelande["Bekendtgørelse om certificering af transmissionsselskaber, som kontrolleres af en eller flere fysiske eller juridiske personer fra et eller flere lande udenfor EU"]:::retsakt
    bek_delegation_miljoestyrelsen["Bekendtgørelse om delegation af opgaver og beføjelser til Miljøstyrelsen"]:::retsakt
    bek_energioplysning["Bekendtgørelse om energivirksomheder og bygningsejeres oplysningsforpligtelser overfor slutkunder og slutbrugere om energiforbrug og fakturering m.v. (energioplysningsbekendtgørelsen)"]:::retsakt
    bek_miljoemaal["Bekendtgørelse om fastlæggelse af miljømål for vandløb, søer, overgangsvande, kystvande og grundvand (miljømålsbekendtgørelsen), 2025"]:::retsakt
    bek_forretningsorden_udvalget_forsoegsdyr["Bekendtgørelse om forretningsorden for Udvalget for Forsøgsdyr og Alternativer (BEK nr. 556 af 30/05/2013)"]:::retsakt
    bek_fredningsnaevn_forretningsorden["Bekendtgørelse om forretningsorden for fredningsnævn"]:::retsakt
    bek_co2_forskningslagring["Bekendtgørelse om geologisk lagring af CO2 på under 100 kt til forsknings-, udviklings- eller afprøvningsformål (BEK nr 1263 af 04/12/2026)"]:::retsakt
    bek_husdyrgodkendelse["Bekendtgørelse om godkendelse og tilladelse m.v. af husdyrbrug (husdyrgodkendelsesbekendtgørelsen)"]:::retsakt
    bek_delegation_naturstyrelsen["Bekendtgørelse om henlæggelse af opgaver og beføjelser til Naturstyrelsen, herunder Kystdirektoratet"]:::retsakt
    bek_selektiv_nedrivning["Bekendtgørelse om håndtering af affald og materialer fra bygge- og nedrivningsarbejde (selektiv nedrivning)"]:::retsakt
    bek_import_af_planter["Bekendtgørelse om import, transit og omladning af sendinger af planter og planteprodukter m.v."]:::retsakt
    bek_olietanke["Bekendtgørelse om indretning, etablering og drift af olietanke, rørsystemer og pipelines (olietankbekendtgørelsen)"]:::retsakt
    bek_indsatsprogrammer["Bekendtgørelse om indsatsprogrammer for vandområdedistrikter"]:::retsakt
    bek_udledning_forurenende_stoffer["Bekendtgørelse om krav til udledning af visse forurenende stoffer til vandløb, søer, overgangsvande, kystvande og havområder (BEK nr. 1433 af 21/11/2017)"]:::retsakt
    bek_miljoemaal_overfladevand_grundvand["Bekendtgørelse om miljømål for overfladevandområder og grundvandsforekomster (BEK nr. 1670 af 08/12/2025)"]:::retsakt
    bek_miljoetilsyn["Bekendtgørelse om miljøtilsyn (miljøtilsynsbekendtgørelsen)"]:::retsakt
    bek_miljoevurdering["Bekendtgørelse om miljøvurdering af planer og programmer og af konkrete projekter (miljøvurderingsbekendtgørelsen)"]:::retsakt
    bek_skovloven_digital_selvbetjening["Bekendtgørelse om obligatorisk anvendelse af digital selvbetjening ved meddelelser, ansøgninger og anmeldelser efter skovloven (BEK nr. 770 af 20/06/2025)"]:::retsakt
    bek_energisyn["Bekendtgørelse om obligatoriske energiledelsessystemer og energisyn og klimasyn i visse virksomheder (energisynsbekendtgørelsen)"]:::retsakt
    bek_affaldsvarmeprisloft["Bekendtgørelse om prisloft for affaldsvarme (affaldsvarmeprisloftbekendtgørelsen), BEK nr 1131 af 01/12/2026"]:::retsakt
    bek_gas_intern_overvaagning["Bekendtgørelse om program for intern overvågning af gasdistributions- og brintdistributionsselskaber samt lagerselskaber og Energinet i henhold til lov om gasforsyning"]:::retsakt
    bek_vandloebsregulativer["Bekendtgørelse om regulativer for offentlige vandløb (BEK nr. 919 af 27/06/2016)"]:::retsakt
    bek_spildevand["Bekendtgørelse om spildevandsplanen og spildevandstilladelser m.v. efter miljøbeskyttelseslovens kapitel 3 og 4 (spildevandsbekendtgørelsen)"]:::retsakt
    bek_gasforordningen_supplerende["Bekendtgørelse om supplerende regler til gasforordningen"]:::retsakt
    bek_naturgenopretningsplan["Bekendtgørelse om tilvejebringelse af og klage over den nationale naturgenopretningsplan efter EU-forordning 2024/1991 om naturgenopretning"]:::retsakt
    bek_vaaben_og_ammunition["Bekendtgørelse om våben og ammunition mv. (BEK nr. 2531 af 2021)"]:::retsakt
    vejl_stoej_virksomheder_1984["Ekstern støj fra virksomheder (Miljøstyrelsens vejledning nr. 5/1984)"]:::retsakt
    bek_habitat["Habitatbekendtgørelsen (bekendtgørelse om udpegning og administration af internationale naturbeskyttelsesområder samt beskyttelse af visse arter)"]:::retsakt
    vejl_habitatvejledning["Habitatvejledningen (VEJ nr. 9925 af 11/11/2020)"]:::retsakt
    lov_hegnsloven["Hegnsloven (bekendtgørelse af lov om hegn)"]:::retsakt
    plan_affaldsplan["Kommunal affaldsplan (fx Affaldsplan 2025-2036)"]:::retsakt
    reg_vandloebsregulativer["Kommunale vandløbsregulativer"]:::retsakt
    lov_den_danske_klimaskovfond["Lov om Den Danske Klimaskovfond"]:::retsakt
    lov_landdistriktsfonden["Lov om Landdistriktsfonden (lov nr. 114 af 6. februar 2020)"]:::retsakt
    lov_landbrugsstoetteloven["Lov om administration af EU-forordninger om den fælles landbrugspolitik (landbrugsstøtteloven)"]:::retsakt
    lov_havmiljoeloven["Lov om beskyttelse af havmiljøet (havmiljøloven)"]:::retsakt
    lov_goedskningsloven["Lov om bæredygtig forvaltning af næringsstoffer og drivhusgasser m.v. i land- og skovbruget (gødskningsloven)"]:::retsakt
    lov_dyreforsoegsloven["Lov om dyreforsøg"]:::retsakt
    lov_dyrevelfaerdsloven["Lov om dyrevelfærd (dyrevelfærdsloven)"]:::retsakt
    lov_fiskeriloven["Lov om fiskeri og fiskeopdræt (fiskeriloven)"]:::retsakt
    lov_foedevareloven["Lov om fødevarer (fødevareloven)"]:::retsakt
    lov_hold_af_dyr["Lov om hold af dyr"]:::retsakt
    lov_husdyrbrugloven["Lov om husdyrbrug m.v. (husdyrbrugloven; tidl. lov om miljøgodkendelse m.v. af husdyrbrug)"]:::retsakt
    lov_jagtloven["Lov om jagt og vildtforvaltning (jagt- og vildtforvaltningsloven)"]:::retsakt
    lov_jordfordelingsloven["Lov om jordfordeling og offentligt køb og salg af fast ejendom til jordbrugsmæssige formål m.m. (jordfordelingsloven)"]:::retsakt
    lov_kemikalieloven["Lov om kemikalier (kemikalieloven)"]:::retsakt
    lov_kystbeskyttelsesloven["Lov om kystbeskyttelse (kystbeskyttelsesloven)"]:::retsakt
    lov_landbrugsejendomme["Lov om landbrugsejendomme"]:::retsakt
    lov_miljoebeskyttelsesloven["Lov om miljøbeskyttelse (miljøbeskyttelsesloven)"]:::retsakt
    lov_miljoemaalsloven["Lov om miljømål m.v. for internationale naturbeskyttelsesområder (miljømålsloven)"]:::retsakt
    lov_miljoevurderingsloven["Lov om miljøvurderinger (miljøvurderingsloven, VVM/SMV)"]:::retsakt
    lov_nationalparkloven["Lov om nationalparker (nationalparkloven)"]:::retsakt
    lov_naturbeskyttelsesloven["Lov om naturbeskyttelse (naturbeskyttelsesloven)"]:::retsakt
    lov_planloven["Lov om planlægning (planloven)"]:::retsakt
    lov_plantesundhedsloven["Lov om planter og plantesundhed m.v."]:::retsakt
    lov_raastofloven["Lov om råstoffer (råstofloven)"]:::retsakt
    lov_skovloven["Lov om skove (skovloven)"]:::retsakt
    lov_vandforsyningsloven["Lov om vandforsyning m.v. (vandforsyningsloven)"]:::retsakt
    lov_vandloebsloven["Lov om vandløb (vandløbsloven)"]:::retsakt
    lov_vandplanlaegningsloven["Lov om vandplanlægning"]:::retsakt
    lov_oversvoemmelsesloven["Lov om vurdering og styring af oversvømmelsesrisikoen fra vandløb og søer (oversvømmelsesloven)"]:::retsakt
    vejl_kystbeskyttelsessager_manual["Manual til behandling af kystbeskyttelsessager (april 2018, opdateret juni 2021)"]:::retsakt
    vejl_mst_vejledninger["Miljøstyrelsens vejledninger (samling: godkendelse, tilsyn, støj, midlertidige aktiviteter, jord m.m.)"]:::retsakt
    plan_natura2000_planer["Natura 2000-planer (3. planperiode 2022-2027)"]:::retsakt
    bek_risiko["Risikobekendtgørelsen (bekendtgørelse om kontrol med risikoen for større uheld med farlige stoffer)"]:::retsakt
    plan_spildevandsplan["Spildevandsplan (inkl. tillæg)"]:::retsakt
    plan_vandomraadeplaner["Vandområdeplaner (3. planperiode 2021-2027)"]:::retsakt
    vejl_miljoeoplysningsloven["Vejledning om aktindsigt i miljøoplysninger (VEJ nr. 10564 af 2006)"]:::retsakt
    vejl_stoej_beregning_virksomheder["Vejledning om beregning af ekstern støj fra virksomheder (1993)"]:::retsakt
    vejl_fredningsbestemmelser_2004["Vejledning om de nye fredningsbestemmelser i naturbeskyttelsesloven (2004)"]:::retsakt
    vejl_kystbeskyttelse_fravigelse["Vejledning om fravigelsesprocessen ved vurdering af kystbeskyttelsesprojekters påvirkninger af Natura 2000-områder og bilag IV-arter"]:::retsakt
    vejl_groedeskaering["Vejledning om grødeskæring i danske vandløb (Miljøstyrelsens vejledning nr. 25, december 2017)"]:::retsakt
    vejl_bygge_anlaegsaffald_2019["Vejledning om håndtering af bygge- og anlægsaffald"]:::retsakt
    vejl_miljoevurdering_planer["Vejledning om miljøvurdering af planer og programmer"]:::retsakt
    vejl_stoej_vindmoeller["Vejledning om støj fra vindmøller (vejledning nr. 84/2026)"]:::retsakt
    vejl_stoej_transformationsomraader["Vejledning om støj fra virksomheder i transformationsområder (tillæg til vejledning nr. 5/1984: Ekstern støj fra virksomheder)"]:::retsakt
    vejl_stoej_jernbaner["Vejledning om støj og vibrationer fra jernbaner (1997)"]:::retsakt
    vejl_indsatsprogrammer["Vejledning til bekendtgørelse om indsatsprogrammer for vandområdedistrikter (VEJ nr. 10254 af 18/12/2025)"]:::retsakt
    vejl_spildevand["Vejledning til bekendtgørelse om spildevandstilladelser m.v. efter miljøbeskyttelseslovens kapitel 3 og 4 (spildevandsvejledningen)"]:::retsakt
    vejl_naturbeskyttelse_vejledninger["Vejledninger efter naturbeskyttelsesloven (§ 3-natur, byggelinjer, fredning m.v.)"]:::retsakt
    min_miljoe -->|delegation| sty_miljoestyrelsen
    min_natur_og_dyrevelfaerd -->|delegation| sty_groen_arealomlaegning_og_vandmiljoe
    min_natur_og_dyrevelfaerd -->|delegation| sty_naturstyrelsen
    bek_fredningsnaevn_forretningsorden -->|henviser_til| naevn_fredningsnaevn
    bek_indsatsprogrammer -->|henviser_til| plan_vandomraadeplaner
    bek_udledning_forurenende_stoffer -->|henviser_til| bek_miljoemaal
    kilde_kgl_res_2024_08_29 -.->|henviser_til| lov_husdyrbrugloven
    kilde_kgl_res_2026_06_03 -->|henviser_til| min_natur_og_dyrevelfaerd
    kilde_mfkn_afgoerelser -->|henviser_til| lov_miljoevurderingsloven
    kilde_mfkn_afgoerelser -->|henviser_til| lov_naturbeskyttelsesloven
    kilde_mfkn_afgoerelser -->|henviser_til| lov_vandloebsloven
    kilde_miljoeportal -->|henviser_til| lov_naturbeskyttelsesloven
    kilde_pkn_afgoerelser -->|henviser_til| lov_miljoevurderingsloven
    lov_kystbeskyttelsesloven -->|henviser_til| lov_naturbeskyttelsesloven
    lov_miljoevurderingsloven -->|henviser_til| lov_planloven
    plan_affaldsplan -->|henviser_til| lov_miljoevurderingsloven
    plan_natura2000_planer -->|henviser_til| eu_dir_1992_43
    plan_natura2000_planer -->|henviser_til| eu_dir_2009_147
    plan_spildevandsplan -->|henviser_til| lov_miljoevurderingsloven
    vejl_habitatvejledning -->|henviser_til| bek_habitat
    vejl_indsatsprogrammer -->|henviser_til| bek_indsatsprogrammer
    vejl_indsatsprogrammer -->|henviser_til| bek_miljoemaal
    vejl_miljoevurdering_planer -->|henviser_til| lov_miljoevurderingsloven
    vejl_naturbeskyttelse_vejledninger -->|henviser_til| lov_naturbeskyttelsesloven
    bek_vandloebsregulativer -->|hjemmel_for| reg_vandloebsregulativer
    lov_husdyrbrugloven -->|hjemmel_for| bek_husdyrgodkendelse
    lov_husdyrbrugloven -->|hjemmel_for| kommune_alle
    lov_kemikalieloven -->|hjemmel_for| sty_miljoestyrelsen
    lov_miljoebeskyttelsesloven -->|hjemmel_for| sty_miljoestyrelsen
    lov_miljoemaalsloven -->|hjemmel_for| plan_natura2000_planer
    lov_miljoevurderingsloven -->|hjemmel_for| bek_miljoevurdering
    lov_miljoevurderingsloven -->|hjemmel_for| kommune_alle
    lov_miljoevurderingsloven -->|hjemmel_for| naevn_planklagenaevnet
    lov_miljoevurderingsloven -->|hjemmel_for| sty_energistyrelsen
    lov_miljoevurderingsloven -->|hjemmel_for| sty_miljoestyrelsen
    lov_naturbeskyttelsesloven -->|hjemmel_for| bek_fredningsnaevn_forretningsorden
    lov_naturbeskyttelsesloven -->|hjemmel_for| bek_habitat
    lov_naturbeskyttelsesloven -->|hjemmel_for| kommune_alle
    lov_naturbeskyttelsesloven -->|hjemmel_for| naevn_fredningsnaevn
    lov_naturbeskyttelsesloven -->|hjemmel_for| naevn_taksationskommissionen
    lov_naturbeskyttelsesloven -->|hjemmel_for| sty_groen_arealomlaegning_og_vandmiljoe
    lov_naturbeskyttelsesloven -->|hjemmel_for| sty_kystdirektoratet
    lov_naturbeskyttelsesloven -->|hjemmel_for| sty_miljoestyrelsen
    lov_raastofloven -->|hjemmel_for| bek_habitat
    lov_skovloven -->|hjemmel_for| bek_habitat
    lov_skovloven -->|hjemmel_for| plan_natura2000_planer
    lov_vandloebsloven -->|hjemmel_for| bek_vandloebsregulativer
    lov_vandloebsloven -->|hjemmel_for| kommune_alle
    lov_vandloebsloven -->|hjemmel_for| reg_vandloebsregulativer
    lov_vandplanlaegningsloven -->|hjemmel_for| bek_indsatsprogrammer
    lov_vandplanlaegningsloven -->|hjemmel_for| bek_miljoemaal
    lov_vandplanlaegningsloven -->|hjemmel_for| plan_vandomraadeplaner
    bek_habitat -->|implementerer_EU| eu_dir_1992_43
    bek_habitat -->|implementerer_EU| eu_dir_2009_147
    bek_miljoemaal -->|implementerer_EU| eu_dir_2000_60
    bek_miljoevurdering -->|implementerer_EU| eu_dir_2011_92
    lov_jagtloven -->|implementerer_EU| eu_dir_2009_147
    lov_miljoemaalsloven -->|implementerer_EU| eu_dir_1992_43
    lov_miljoemaalsloven -->|implementerer_EU| eu_dir_2009_147
    lov_miljoevurderingsloven -->|implementerer_EU| eu_dir_2001_42
    lov_miljoevurderingsloven -->|implementerer_EU| eu_dir_2011_92
    lov_miljoevurderingsloven -->|implementerer_EU| eu_dir_2014_52
    lov_naturbeskyttelsesloven -->|implementerer_EU| eu_dir_1992_43
    lov_naturbeskyttelsesloven -->|implementerer_EU| eu_dir_2009_147
    lov_vandplanlaegningsloven -->|implementerer_EU| eu_dir_2000_60
    plan_vandomraadeplaner -->|implementerer_EU| eu_dir_2000_60
    naevn_miljoe_og_foedevareklagenaevnet -->|klageinstans| naevn_fredningsnaevn
    naevn_miljoe_og_foedevareklagenaevnet -->|klageinstans| sty_groen_arealomlaegning_og_vandmiljoe
    naevn_miljoe_og_foedevareklagenaevnet -->|klageinstans| sty_miljoestyrelsen
    naevn_taksationskommissionen -->|klageinstans| naevn_miljoe_og_foedevareklagenaevnet
    min_natur_og_dyrevelfaerd -->|ressortansvar| bek_miljoemaal
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_husdyrbrugloven
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_miljoemaalsloven
    min_natur_og_dyrevelfaerd -.->|ressortansvar| lov_miljoevurderingsloven
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_naturbeskyttelsesloven
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_skovloven
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_vandloebsloven
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_vandplanlaegningsloven
    min_natur_og_dyrevelfaerd -->|ressortansvar| naevn_fredningsnaevn
    min_natur_og_dyrevelfaerd -->|ressortansvar| naevn_taksationskommissionen
    min_natur_og_dyrevelfaerd -->|ressortansvar| sty_groen_arealomlaegning_og_vandmiljoe
    min_natur_og_dyrevelfaerd -->|ressortansvar| sty_landbrugsstyrelsen
    min_natur_og_dyrevelfaerd -->|ressortansvar| sty_naturstyrelsen
    ombud_folketingets_ombudsmand -->|tilsyn| sty_miljoestyrelsen
    sty_miljoestyrelsen -->|tilsyn| eu_reg_2006_1907
    sty_miljoestyrelsen -->|tilsyn| kommune_alle
    kommune_alle -->|udsteder| reg_vandloebsregulativer
    min_natur_og_dyrevelfaerd -->|udsteder| bek_miljoevurdering
    min_natur_og_dyrevelfaerd -->|udsteder| plan_vandomraadeplaner
    org_danmarks_miljoeportal -->|udsteder| kilde_dk_jord
    org_danmarks_miljoeportal -->|udsteder| kilde_miljoeportal
    sty_miljoestyrelsen -->|udsteder| kilde_dma
    sty_miljoestyrelsen -->|udsteder| kilde_mst_dk
    sty_miljoestyrelsen -->|udsteder| vejl_habitatvejledning
    sty_miljoestyrelsen -->|udsteder| vejl_miljoeoplysningsloven
    sty_miljoestyrelsen -->|udsteder| vejl_mst_vejledninger
    sty_miljoestyrelsen -->|udsteder| vejl_naturbeskyttelse_vejledninger
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_dyrevelfaerdsloven
    min_natur_og_dyrevelfaerd -->|ressortansvar| raad_det_dyreetiske_raad
    min_natur_og_dyrevelfaerd -->|ressortansvar| tilsyn_dyreforsoegstilsynet
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_dyreforsoegsloven
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_landbrugsstoetteloven
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_landbrugsejendomme
    lov_dyrevelfaerdsloven -->|hjemmel_for| raad_det_dyreetiske_raad
    lov_dyreforsoegsloven -->|hjemmel_for| tilsyn_dyreforsoegstilsynet
    lov_husdyrbrugloven -->|hjemmel_for| bek_brugerbetaling_miljoe
    bek_miljoevurdering -->|implementerer_EU| eu_dir_2001_42
    bek_vandloebsregulativer -->|implementerer_EU| eu_dir_1992_43
    lov_husdyrbrugloven -->|implementerer_EU| eu_dir_1992_43
    lov_husdyrbrugloven -->|implementerer_EU| eu_dir_2004_35
    lov_husdyrbrugloven -->|implementerer_EU| eu_dir_2010_75
    lov_husdyrbrugloven -->|implementerer_EU| eu_dir_2011_92
    lov_jagtloven -->|implementerer_EU| eu_dir_1992_43
    lov_jagtloven -->|implementerer_EU| eu_dir_2004_35
    lov_naturbeskyttelsesloven -->|implementerer_EU| eu_dir_2004_35
    lov_skovloven -->|implementerer_EU| eu_dir_1992_43
    lov_skovloven -->|implementerer_EU| eu_dir_2004_35
    lov_vandplanlaegningsloven -->|implementerer_EU| eu_dir_1992_43
    lov_vandloebsloven -->|hjemmel_for| bek_ens_opgaver
    lov_miljoevurderingsloven -->|hjemmel_for| bek_ens_opgaver
    lov_vandloebsloven -->|hjemmel_for| bek_habitat
    lov_miljoevurderingsloven -->|hjemmel_for| bek_habitat
    lov_jagtloven -->|hjemmel_for| bek_habitat
    lov_miljoemaalsloven -->|hjemmel_for| bek_habitat
    lov_havmiljoeloven -->|hjemmel_for| bek_habitat
    lov_vandforsyningsloven -->|hjemmel_for| bek_habitat
    lov_husdyrbrugloven -->|hjemmel_for| bek_habitat
    lov_miljoebeskyttelsesloven -->|hjemmel_for| bek_habitat
    lov_husdyrbrugloven -->|hjemmel_for| bek_miljoetilsyn
    lov_vandloebsloven -->|implementerer_EU| eu_dir_1992_43
    lov_vandloebsloven -->|implementerer_EU| eu_dir_2004_35
    min_miljoe -->|klageinstans| sty_miljoestyrelsen
    naevn_miljoe_og_foedevareklagenaevnet -->|klageinstans| sty_naturstyrelsen
    sty_miljoestyrelsen -->|klageinstans| fond_danak
    dom_domstolene -->|domstolsproevelse| sty_miljoestyrelsen
    sty_miljoestyrelsen -->|tilsyn| bek_risiko
    sty_miljoestyrelsen -->|tilsyn| bek_olietanke
    min_natur_og_dyrevelfaerd -->|ressortansvar| bek_miljoevurdering
    sty_miljoestyrelsen -->|udsteder| vejl_bygge_anlaegsaffald_2019
    min_natur_og_dyrevelfaerd -->|ressortansvar| bek_delegation_naturstyrelsen
    sty_miljoestyrelsen -->|udsteder| vejl_stoej_transformationsomraader
    min_natur_og_dyrevelfaerd -->|ressortansvar| bek_skovloven_digital_selvbetjening
    lov_skovloven -->|hjemmel_for| bek_skovloven_digital_selvbetjening
    bek_skovloven_digital_selvbetjening -->|hjemmel_for| sty_groen_arealomlaegning_og_vandmiljoe
    lov_vandplanlaegningsloven -->|implementerer_EU| eu_dir_2008_105
    bek_habitat -->|hjemmel_for| vejl_habitatvejledning
    bek_indsatsprogrammer -->|implementerer_EU| eu_dir_2008_105
    bek_miljoemaal -->|implementerer_EU| eu_dir_2008_105
    lov_husdyrbrugloven -->|hjemmel_for| bek_delegation_miljoestyrelsen
    lov_jagtloven -->|hjemmel_for| bek_vaaben_og_ammunition
    lov_jagtloven -->|hjemmel_for| bek_delegation_miljoestyrelsen
    lov_jagtloven -->|hjemmel_for| bek_delegation_naturstyrelsen
    lov_kystbeskyttelsesloven -->|hjemmel_for| bek_delegation_naturstyrelsen
    lov_miljoemaalsloven -->|hjemmel_for| bek_delegation_miljoestyrelsen
    lov_miljoevurderingsloven -->|hjemmel_for| bek_delegation_miljoestyrelsen
    lov_miljoevurderingsloven -->|hjemmel_for| bek_delegation_naturstyrelsen
    lov_nationalparkloven -->|hjemmel_for| bek_delegation_naturstyrelsen
    lov_naturbeskyttelsesloven -->|hjemmel_for| bek_delegation_miljoestyrelsen
    lov_naturbeskyttelsesloven -->|hjemmel_for| bek_delegation_naturstyrelsen
    lov_oversvoemmelsesloven -->|hjemmel_for| bek_delegation_naturstyrelsen
    lov_skovloven -->|hjemmel_for| bek_delegation_miljoestyrelsen
    lov_vandloebsloven -->|hjemmel_for| bek_delegation_miljoestyrelsen
    lov_vandplanlaegningsloven -->|hjemmel_for| bek_delegation_miljoestyrelsen
    vejl_habitatvejledning -->|implementerer_EU| eu_dir_1992_43
    min_natur_og_dyrevelfaerd -->|ressortansvar| org_danmarks_miljoeportal
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_jagtloven
    lov_naturbeskyttelsesloven -->|hjemmel_for| bek_naturgenopretningsplan
    min_natur_og_dyrevelfaerd -->|ressortansvar| bek_naturgenopretningsplan
    bek_naturgenopretningsplan -->|henviser_til| eu_reg_2024_1991
    min_natur_og_dyrevelfaerd -->|ressortansvar| bek_miljoemaal_overfladevand_grundvand
    lov_vandplanlaegningsloven -->|hjemmel_for| bek_miljoemaal_overfladevand_grundvand
    lov_vandforsyningsloven -->|hjemmel_for| bek_miljoemaal_overfladevand_grundvand
    plan_vandomraadeplaner -->|henviser_til| bek_miljoemaal_overfladevand_grundvand
    plan_vandomraadeplaner -->|henviser_til| bek_miljoemaal
    sty_groen_arealomlaegning_og_vandmiljoe -->|udsteder| vejl_indsatsprogrammer
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_hegnsloven
    lov_hegnsloven -->|hjemmel_for| naevn_hegnsyn
    min_natur_og_dyrevelfaerd -->|ressortansvar| raad_vildtforvaltningsraadet
    lov_jagtloven -->|hjemmel_for| raad_vildtforvaltningsraadet
    min_natur_og_dyrevelfaerd -->|ressortansvar| raad_skovraadet
    lov_skovloven -->|hjemmel_for| raad_skovraadet
    min_natur_og_dyrevelfaerd -->|ressortansvar| fond_den_danske_klimaskovfond
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_den_danske_klimaskovfond
    lov_den_danske_klimaskovfond -->|hjemmel_for| fond_den_danske_klimaskovfond
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_jordfordelingsloven
    min_natur_og_dyrevelfaerd -->|ressortansvar| naevn_jordfordelingskommissionerne
    lov_jordfordelingsloven -->|hjemmel_for| naevn_jordfordelingskommissionerne
    min_natur_og_dyrevelfaerd -.->|ressortansvar| raad_udvalget_for_forsoegsdyr_og_alternativer
    lov_dyreforsoegsloven -->|hjemmel_for| bek_forretningsorden_udvalget_forsoegsdyr
    bek_forretningsorden_udvalget_forsoegsdyr -->|hjemmel_for| raad_udvalget_for_forsoegsdyr_og_alternativer
    raad_vildtforvaltningsraadet -->|udsteder| kilde_vildtforvaltningsraadet_referater
    raad_skovraadet -->|udsteder| kilde_skovraadet_udtalelser
    raad_udvalget_for_forsoegsdyr_og_alternativer -->|udsteder| kilde_udvalget_forsoegsdyr_udtalelser
    bek_indsatsprogrammer -->|hjemmel_for| vejl_indsatsprogrammer
    lov_miljoevurderingsloven -->|hjemmel_for| vejl_miljoevurdering_planer
    vejl_miljoevurdering_planer -->|implementerer_EU| eu_dir_2001_42
    lov_den_danske_klimaskovfond -.->|hjemmel_for| bek_delegation_miljoestyrelsen
    bek_miljoemaal_overfladevand_grundvand -->|implementerer_EU| eu_dir_2008_105
    min_natur_og_dyrevelfaerd -->|ressortansvar| bek_landbrugsstyrelsens_opgaver_og_befoejelser
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_plantesundhedsloven
    min_natur_og_dyrevelfaerd -.->|ressortansvar| bek_import_af_planter
    lov_landbrugsstoetteloven -->|hjemmel_for| bek_landbrugsstyrelsens_opgaver_og_befoejelser
    lov_plantesundhedsloven -->|hjemmel_for| bek_import_af_planter
    min_natur_og_dyrevelfaerd -->|ressortansvar| naevn_plantenyhedsnaevnet
    naevn_miljoe_og_foedevareklagenaevnet -->|klageinstans| naevn_plantenyhedsnaevnet
    min_natur_og_dyrevelfaerd -.->|ressortansvar| naevn_jordkoebsnaevn
    kommune_alle -->|tilsyn| naevn_jordkoebsnaevn
    lov_naturbeskyttelsesloven -->|hjemmel_for| naevn_miljoe_og_foedevareklagenaevnet
    bek_selektiv_nedrivning -->|hjemmel_for| sty_miljoestyrelsen
    bek_affaldstilsyn -->|hjemmel_for| sty_miljoestyrelsen
    bek_husdyrgodkendelse -->|implementerer_EU| eu_dir_2024_1785
    min_natur_og_dyrevelfaerd -->|delegation| sty_miljoestyrelsen
    sty_groen_arealomlaegning_og_vandmiljoe -->|delegation| kommune_alle
    sty_miljoestyrelsen -->|udsteder| kilde_mst_bref
    sty_miljoestyrelsen -->|udsteder| kilde_mst_delegationsbreve
    bek_miljoevurdering -->|hjemmel_for| sty_groen_arealomlaegning_og_vandmiljoe
    bek_miljoevurdering -->|hjemmel_for| sty_kystdirektoratet
    sty_miljoestyrelsen -->|udsteder| kilde_mst_stoejvejledninger
    sty_miljoestyrelsen -->|udsteder| vejl_stoej_beregning_virksomheder
    sty_miljoestyrelsen -->|udsteder| vejl_stoej_jernbaner
    sty_miljoestyrelsen -->|udsteder| vejl_stoej_virksomheder_1984
    sty_miljoestyrelsen -->|udsteder| vejl_stoej_vindmoeller
    lov_naturbeskyttelsesloven -->|hjemmel_for| sty_naturstyrelsen
    kommune_alle -->|tilsyn| lov_naturbeskyttelsesloven
    sty_groen_arealomlaegning_og_vandmiljoe -.->|tilsyn| lov_naturbeskyttelsesloven
    bek_miljoemaal -->|implementerer_EU| eu_dir_2006_118
    bek_miljoemaal_overfladevand_grundvand -->|implementerer_EU| eu_dir_2006_118
    sty_groen_arealomlaegning_og_vandmiljoe -.->|udsteder| kilde_fredningsregister
    vejl_fredningsbestemmelser_2004 -->|henviser_til| lov_naturbeskyttelsesloven
    sty_miljoestyrelsen -->|udsteder| vejl_groedeskaering
    vejl_groedeskaering -->|henviser_til| lov_vandloebsloven
    sty_miljoestyrelsen -->|udsteder| vejl_spildevand
    vejl_kystbeskyttelsessager_manual -->|henviser_til| lov_miljoevurderingsloven
    vejl_kystbeskyttelse_fravigelse -->|henviser_til| vejl_habitatvejledning
    lov_miljoevurderingsloven -->|henviser_til| lov_kystbeskyttelsesloven
    lov_miljoevurderingsloven -->|hjemmel_for| naevn_miljoe_og_foedevareklagenaevnet
    bek_miljoevurdering -->|henviser_til| lov_kystbeskyttelsesloven
    bek_spildevand -->|henviser_til| bek_miljoevurdering
    sty_miljoestyrelsen -->|tilsyn| lov_fiskeriloven
    min_miljoe -->|delegation| sty_naturstyrelsen
    bek_indsatsprogrammer -->|implementerer_EU| eu_dir_2006_118
    lov_husdyrbrugloven -->|hjemmel_for| bek_landbrugsstyrelsens_opgaver_og_befoejelser
    lov_landdistriktsfonden -->|hjemmel_for| bek_landbrugsstyrelsens_opgaver_og_befoejelser
    lov_foedevareloven -->|hjemmel_for| bek_landbrugsstyrelsens_opgaver_og_befoejelser
    lov_landbrugsejendomme -->|hjemmel_for| bek_landbrugsstyrelsens_opgaver_og_befoejelser
    lov_jordfordelingsloven -->|hjemmel_for| bek_landbrugsstyrelsens_opgaver_og_befoejelser
    lov_plantesundhedsloven -.->|hjemmel_for| bek_landbrugsstyrelsens_opgaver_og_befoejelser
    lov_hold_af_dyr -->|hjemmel_for| bek_landbrugsstyrelsens_opgaver_og_befoejelser
    min_miljoe -->|udsteder| bek_habitat
    min_natur_og_dyrevelfaerd -->|ressortansvar| bek_habitat
    sty_miljoestyrelsen -->|udsteder| plan_natura2000_planer
    lov_husdyrbrugloven -->|implementerer_EU| eu_dir_1991_676
    lov_husdyrbrugloven -->|implementerer_EU| eu_dir_2024_1785
    sty_groen_arealomlaegning_og_vandmiljoe -->|udsteder| bek_import_af_planter
    sty_groen_arealomlaegning_og_vandmiljoe -->|tilsyn| bek_import_af_planter
    min_natur_og_dyrevelfaerd -->|ressortansvar| lov_goedskningsloven
    lov_goedskningsloven -->|henviser_til| lov_husdyrbrugloven
    lov_goedskningsloven -->|henviser_til| lov_miljoebeskyttelsesloven
    lov_goedskningsloven -->|hjemmel_for| naevn_miljoe_og_foedevareklagenaevnet
    lov_goedskningsloven -->|hjemmel_for| kommune_alle
    lov_goedskningsloven -->|implementerer_EU| eu_dir_2010_75
    lov_goedskningsloven -->|implementerer_EU| eu_dir_2024_1785
    lov_goedskningsloven -->|implementerer_EU| eu_dir_1991_676
    bek_miljoetilsyn -->|hjemmel_for| kilde_dma
    bek_miljoetilsyn -->|implementerer_EU| eu_dir_2010_75
    bek_miljoetilsyn -->|implementerer_EU| eu_dir_2003_4
    bek_ens_opgaver -->|hjemmel_for| bek_affaldsvarmeprisloft
    bek_ens_opgaver -->|hjemmel_for| bek_energisyn
    bek_vaaben_og_ammunition -->|hjemmel_for| sty_politikredsene
    bek_ens_opgaver -->|hjemmel_for| bek_co2_forskningslagring
    bek_ens_opgaver -->|hjemmel_for| sty_energistyrelsen
    bek_ens_opgaver -->|hjemmel_for| bek_gas_certificering_tredjelande
    bek_ens_opgaver -->|hjemmel_for| bek_gasforordningen_supplerende
    bek_ens_opgaver -->|hjemmel_for| bek_gas_intern_overvaagning
    bek_ens_opgaver -->|hjemmel_for| bek_energioplysning
```

[← Overblik](oversigt.md)
