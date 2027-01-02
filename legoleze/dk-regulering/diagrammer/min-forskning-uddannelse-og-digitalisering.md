# Forsknings-, Uddannelses- og Digitaliseringsministeriet

> Genereret af `scripts/build.py` fra `registry.yaml` (dato 2026-10-28). Redigér ikke i hånden.
> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. Grå stiplede bokse = nedlagt/omdøbt/ophævet.

Noder: 68 · kanter: 128

```mermaid
flowchart LR
    classDef ministerium fill:#1f3a5f,stroke:#0d1b2a,color:#fff
    classDef instans fill:#d7e3f4,stroke:#1f3a5f,color:#0d1b2a
    classDef klage fill:#f6dcc2,stroke:#8a4b08,color:#3b1f00
    classDef retsakt fill:#e6f2e6,stroke:#2e6b2e,color:#103010
    classDef eu fill:#fff3b0,stroke:#7a6a00,color:#333
    classDef kilde fill:#eee,stroke:#666,color:#222
    classDef nedlagt fill:#fff,stroke:#999,color:#999,stroke-dasharray:4 3
    min_forskning_uddannelse_og_digitalisering["Forsknings-, Uddannelses- og Digitaliseringsministeriet"]:::ministerium
    eu_dir_2018_1972["Direktiv (EU) 2018/1972 om oprettelse af en europæisk kodeks for elektronisk kommunikation"]:::eu
    eu_dir_2019_1024["Direktiv (EU) 2019/1024 om åbne data og videreanvendelse af den offentlige sektors informationer"]:::eu
    eu_dir_2014_30["EMC-direktivet 2014/30/EU"]:::eu
    eu_reg_2024_1309["Forordning (EU) 2024/1309 om gigabitinfrastruktur"]:::eu
    eu_dir_2014_53["Radioudstyrsdirektivet 2014/53/EU (RED)"]:::eu
    raad_akkrediteringsraadet["Akkrediteringsrådet"]:::instans
    org_build_aau["BUILD – Institut for Byggeri, By og Miljø, Aalborg Universitet (tidl. SBi)"]:::instans
    raad_dfir["Danmarks Forsknings- og Innovationspolitiske Råd (DFIR)"]:::instans
    fond_danmarks_frie_forskningsfond["Danmarks Frie Forskningsfond (DFF)"]:::instans
    fond_danmarks_grundforskningsfond["Danmarks Grundforskningsfond (DG)"]:::instans
    fond_danmarks_innovationsfond["Danmarks Innovationsfond"]:::instans
    sty_danmarks_statistik["Danmarks Statistik"]:::instans
    raad_ruvu["Det rådgivende udvalg for vurdering af udbud af videregående uddannelser (RUVU)"]:::instans
    sty_digitaliseringsstyrelsen["Digitaliseringsstyrelsen"]:::instans
    org_erhvervsakademierne["Erhvervsakademierne"]:::instans
    sty_erhvervsstyrelsen["Erhvervsstyrelsen"]:::instans
    kommune_alle["Kommunerne (98 kommunalbestyrelser)"]:::instans
    org_professionshoejskolerne["Professionshøjskolerne"]:::instans
    sty_rigsombudsmanden_paa_faeroeerne["Rigsombudsmanden på Færøerne"]:::instans
    sty_studievalg_danmark["Studievalg Danmark"]:::instans
    sty_uddannelses_og_forskningsstyrelsen["Uddannelses- og Forskningsstyrelsen"]:::instans
    org_universiteterne["Universiteterne (de otte danske universiteter)"]:::instans
    kilde_nvu_afgoerelser["Afgørelser fra Nævnet for Videnskabelig Uredelighed og UVVU (ufsn.dk)"]:::kilde
    kilde_praekvalifikation_afgoerelser["Afgørelser om prækvalifikation af nye uddannelser og uddannelsesudbud (ufsn.dk og pkf.ufm.dk)"]:::kilde
    kilde_akkrediteringsraadet_afgoerelser["Akkrediteringsrådets database over afgørelser og akkrediteringsrapporter"]:::kilde
    org_dns_topdomaeneudbydere["DNS-tjenesteudbydere og topdomænenavneadministratorer"]:::kilde
    kilde_dff_bevillinger["Danmarks Frie Forskningsfonds oversigt over støttet forskning (dff.dk)"]:::kilde
    kilde_digst_frekvenstilladelser["Digitaliseringsstyrelsens side med frekvenstilladelser udstedt efter auktion eller udbud"]:::kilde
    kilde_frekvensregistret["Frekvensregistret"]:::kilde
    kilde_cpr_orienteringsbreve["Orienteringsbreve til kommunerne om folkeregistrering (cpr.dk)"]:::kilde
    bv_sbi_anvisninger["SBi-/BUILD-anvisninger"]:::kilde
    bv_tekniq_vejledninger["TEKNIQ's branchevejledninger (bl.a. om overtrædelse af autorisationsloven og elektronisk sameksistens/EMC)"]:::kilde
    org_teleudbydere["Udbydere af elektroniske kommunikationsnet og -tjenester (teleudbydere)"]:::kilde
    kilde_kvalifikationsnaevnet_beretninger["Årlig beretning om vurdering og anerkendelse af udenlandske uddannelseskvalifikationer (med Kvalifikationsnævnets klagesager)"]:::kilde
    naevn_ankenaevnet_for_su["Ankenævnet for Statens Uddannelsesstøtteordninger"]:::klage
    dom_domstolene["Domstolene (byret, landsret, Højesteret)"]:::klage
    naevn_kvalifikationsnaevnet["Kvalifikationsnævnet"]:::klage
    naevn_videnskabelig_uredelighed["Nævnet for Videnskabelig Uredelighed (NVU)"]:::klage
    naevn_planklagenaevnet["Planklagenævnet"]:::klage
    naevn_teleklagenaevnet["Teleklagenævnet"]:::klage
    sty_sikkerhedsstyrelsen["Sikkerhedsstyrelsen (nedlagt)"]:::nedlagt
    bek_kvalifikationsnaevnet["Bekendtgørelse om Kvalifikationsnævnet"]:::retsakt
    bek_teleklagenaevnets_virksomhed["Bekendtgørelse om Teleklagenævnets virksomhed"]:::retsakt
    bek_delegation_uddannelses_og_forskningsstyrelsen["Bekendtgørelse om delegation af uddannelses- og forskningsministerens beføjelser til Uddannelses- og Forskningsstyrelsen og om regulering af klageadgang"]:::retsakt
    bek_cookiebekendtgoerelsen["Bekendtgørelse om krav til information og samtykke ved lagring af eller adgang til oplysninger i slutbrugeres terminaludstyr (cookiebekendtgørelsen)"]:::retsakt
    bek_andelsbolig_oplysningspligt["Bekendtgørelse om oplysningspligt ved salg af andelsboliger m.v. (BEK nr. 336 af 20/03/2025) inkl. nøgleoplysningsskema og indberetning til andelsboliginfo.dk"]:::retsakt
    lov_dfir_og_dff["Lov om Danmarks Forsknings- og Innovationspolitiske Råd og Danmarks Frie Forskningsfond"]:::retsakt
    lov_danmarks_grundforskningsfond["Lov om Danmarks Grundforskningsfond"]:::retsakt
    lov_danmarks_innovationsfond["Lov om Danmarks Innovationsfond"]:::retsakt
    lov_danmarks_statistik["Lov om Danmarks Statistik"]:::retsakt
    lov_cpr_loven["Lov om Det Centrale Personregister (CPR-loven)"]:::retsakt
    lov_digital_post["Lov om Digital Post fra offentlige afsendere"]:::retsakt
    lov_mitid["Lov om MitID og NemLog-in"]:::retsakt
    lov_studievalg_danmark["Lov om Studievalg Danmark"]:::retsakt
    lov_akkrediteringsloven["Lov om akkreditering af videregående uddannelsesinstitutioner (akkrediteringsloven)"]:::retsakt
    lov_teleloven["Lov om elektroniske kommunikationsnet og -tjenester (teleloven)"]:::retsakt
    lov_erhvervsakademier["Lov om erhvervsakademier for videregående uddannelser"]:::retsakt
    lov_planloven["Lov om planlægning (planloven)"]:::retsakt
    lov_professionshoejskoler["Lov om professionshøjskoler for videregående uddannelser"]:::retsakt
    lov_radiofrekvenser["Lov om radiofrekvenser (frekvensloven)"]:::retsakt
    lov_radioudstyrsloven["Lov om radioudstyr og elektromagnetiske forhold"]:::retsakt
    lov_su_loven["Lov om statens uddannelsesstøtte (SU-loven), LBK nr 395 af 13/04/2023 med senere ændringer"]:::retsakt
    lov_videnskabelig_uredelighed["Lov om videnskabelig uredelighed m.v."]:::retsakt
    lov_videreanvendelsesloven["Lov om videreanvendelse af den offentlige sektors informationer (PSI-loven)"]:::retsakt
    lov_vurdering_af_udenlandske_uddannelseskvalifikationer["Lov om vurdering af udenlandske uddannelseskvalifikationer m.v."]:::retsakt
    lov_teleinfrastrukturloven["Teleinfrastrukturloven"]:::retsakt
    lov_universitetsloven["Universitetsloven"]:::retsakt
    bv_tekniq_vejledninger -->|henviser_til| lov_radioudstyrsloven
    lov_radioudstyrsloven -->|implementerer_EU| eu_dir_2014_30
    lov_radioudstyrsloven -->|implementerer_EU| eu_dir_2014_53
    lov_videreanvendelsesloven -->|implementerer_EU| eu_dir_2019_1024
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_videreanvendelsesloven
    org_build_aau -->|udsteder| bv_sbi_anvisninger
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| sty_digitaliseringsstyrelsen
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_teleloven
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_radiofrekvenser
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_radioudstyrsloven
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_mitid
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_digital_post
    lov_teleloven -->|hjemmel_for| naevn_teleklagenaevnet
    lov_teleloven -->|hjemmel_for| bek_teleklagenaevnets_virksomhed
    lov_teleloven -->|hjemmel_for| sty_digitaliseringsstyrelsen
    lov_radiofrekvenser -->|hjemmel_for| sty_digitaliseringsstyrelsen
    lov_mitid -->|hjemmel_for| sty_digitaliseringsstyrelsen
    lov_digital_post -->|hjemmel_for| sty_digitaliseringsstyrelsen
    sty_digitaliseringsstyrelsen -->|tilsyn| org_teleudbydere
    naevn_teleklagenaevnet -->|klageinstans| sty_digitaliseringsstyrelsen
    sty_digitaliseringsstyrelsen -->|tilsyn| org_dns_topdomaeneudbydere
    lov_teleloven -->|hjemmel_for| bek_cookiebekendtgoerelsen
    sty_digitaliseringsstyrelsen -->|tilsyn| bek_cookiebekendtgoerelsen
    naevn_ankenaevnet_for_su -->|klageinstans| sty_uddannelses_og_forskningsstyrelsen
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| sty_uddannelses_og_forskningsstyrelsen
    lov_radioudstyrsloven -->|hjemmel_for| sty_sikkerhedsstyrelsen
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_su_loven
    lov_su_loven -->|hjemmel_for| naevn_ankenaevnet_for_su
    lov_su_loven -->|hjemmel_for| sty_uddannelses_og_forskningsstyrelsen
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| bek_delegation_uddannelses_og_forskningsstyrelsen
    min_forskning_uddannelse_og_digitalisering -->|udsteder| bek_delegation_uddannelses_og_forskningsstyrelsen
    lov_universitetsloven -->|hjemmel_for| bek_delegation_uddannelses_og_forskningsstyrelsen
    bek_delegation_uddannelses_og_forskningsstyrelsen -->|hjemmel_for| sty_uddannelses_og_forskningsstyrelsen
    min_forskning_uddannelse_og_digitalisering -->|delegation| sty_uddannelses_og_forskningsstyrelsen
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_videnskabelig_uredelighed
    lov_videnskabelig_uredelighed -->|hjemmel_for| naevn_videnskabelig_uredelighed
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| naevn_videnskabelig_uredelighed
    min_forskning_uddannelse_og_digitalisering -->|tilsyn| naevn_videnskabelig_uredelighed
    naevn_videnskabelig_uredelighed -->|udsteder| kilde_nvu_afgoerelser
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_akkrediteringsloven
    lov_akkrediteringsloven -->|hjemmel_for| raad_akkrediteringsraadet
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| raad_akkrediteringsraadet
    min_forskning_uddannelse_og_digitalisering -.->|klageinstans| raad_akkrediteringsraadet
    raad_akkrediteringsraadet -->|udsteder| kilde_akkrediteringsraadet_afgoerelser
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_vurdering_af_udenlandske_uddannelseskvalifikationer
    lov_vurdering_af_udenlandske_uddannelseskvalifikationer -->|hjemmel_for| naevn_kvalifikationsnaevnet
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| naevn_kvalifikationsnaevnet
    sty_uddannelses_og_forskningsstyrelsen -->|udsteder| kilde_kvalifikationsnaevnet_beretninger
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_universitetsloven
    lov_universitetsloven -->|hjemmel_for| org_universiteterne
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| org_universiteterne
    sty_uddannelses_og_forskningsstyrelsen -->|tilsyn| org_universiteterne
    sty_uddannelses_og_forskningsstyrelsen -->|klageinstans| org_universiteterne
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_erhvervsakademier
    lov_erhvervsakademier -->|hjemmel_for| org_erhvervsakademierne
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| org_erhvervsakademierne
    sty_uddannelses_og_forskningsstyrelsen -->|tilsyn| org_erhvervsakademierne
    sty_uddannelses_og_forskningsstyrelsen -->|klageinstans| org_erhvervsakademierne
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_professionshoejskoler
    lov_professionshoejskoler -->|hjemmel_for| org_professionshoejskolerne
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| org_professionshoejskolerne
    sty_uddannelses_og_forskningsstyrelsen -->|tilsyn| org_professionshoejskolerne
    sty_uddannelses_og_forskningsstyrelsen -->|klageinstans| org_professionshoejskolerne
    naevn_kvalifikationsnaevnet -->|klageinstans| org_universiteterne
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_cpr_loven
    min_forskning_uddannelse_og_digitalisering -->|klageinstans| kommune_alle
    min_forskning_uddannelse_og_digitalisering -->|udsteder| kilde_cpr_orienteringsbreve
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_danmarks_statistik
    lov_danmarks_statistik -->|hjemmel_for| sty_danmarks_statistik
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| sty_danmarks_statistik
    min_forskning_uddannelse_og_digitalisering -->|tilsyn| sty_danmarks_statistik
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_dfir_og_dff
    lov_dfir_og_dff -->|hjemmel_for| fond_danmarks_frie_forskningsfond
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| fond_danmarks_frie_forskningsfond
    min_forskning_uddannelse_og_digitalisering -->|klageinstans| fond_danmarks_frie_forskningsfond
    min_forskning_uddannelse_og_digitalisering -->|tilsyn| fond_danmarks_frie_forskningsfond
    fond_danmarks_frie_forskningsfond -->|udsteder| kilde_dff_bevillinger
    lov_dfir_og_dff -->|hjemmel_for| raad_dfir
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| raad_dfir
    min_forskning_uddannelse_og_digitalisering -->|tilsyn| raad_dfir
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_danmarks_innovationsfond
    lov_danmarks_innovationsfond -->|hjemmel_for| fond_danmarks_innovationsfond
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| fond_danmarks_innovationsfond
    sty_uddannelses_og_forskningsstyrelsen -->|klageinstans| fond_danmarks_innovationsfond
    sty_uddannelses_og_forskningsstyrelsen -->|tilsyn| fond_danmarks_innovationsfond
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_danmarks_grundforskningsfond
    lov_danmarks_grundforskningsfond -->|hjemmel_for| fond_danmarks_grundforskningsfond
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| fond_danmarks_grundforskningsfond
    sty_uddannelses_og_forskningsstyrelsen -->|tilsyn| fond_danmarks_grundforskningsfond
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_studievalg_danmark
    lov_studievalg_danmark -->|hjemmel_for| sty_studievalg_danmark
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| sty_studievalg_danmark
    sty_uddannelses_og_forskningsstyrelsen -->|tilsyn| sty_studievalg_danmark
    lov_akkrediteringsloven -->|hjemmel_for| raad_ruvu
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| raad_ruvu
    sty_uddannelses_og_forskningsstyrelsen -->|udsteder| kilde_praekvalifikation_afgoerelser
    min_forskning_uddannelse_og_digitalisering -->|klageinstans| sty_rigsombudsmanden_paa_faeroeerne
    lov_danmarks_statistik -->|hjemmel_for| bek_andelsbolig_oplysningspligt
    lov_vurdering_af_udenlandske_uddannelseskvalifikationer -->|hjemmel_for| bek_delegation_uddannelses_og_forskningsstyrelsen
    lov_videnskabelig_uredelighed -->|hjemmel_for| bek_delegation_uddannelses_og_forskningsstyrelsen
    lov_professionshoejskoler -->|hjemmel_for| bek_delegation_uddannelses_og_forskningsstyrelsen
    lov_erhvervsakademier -->|hjemmel_for| bek_delegation_uddannelses_og_forskningsstyrelsen
    lov_dfir_og_dff -->|hjemmel_for| bek_delegation_uddannelses_og_forskningsstyrelsen
    lov_danmarks_innovationsfond -->|hjemmel_for| bek_delegation_uddannelses_og_forskningsstyrelsen
    lov_danmarks_grundforskningsfond -->|hjemmel_for| bek_delegation_uddannelses_og_forskningsstyrelsen
    lov_akkrediteringsloven -->|hjemmel_for| bek_delegation_uddannelses_og_forskningsstyrelsen
    sty_digitaliseringsstyrelsen -->|udsteder| kilde_digst_frekvenstilladelser
    sty_digitaliseringsstyrelsen -->|udsteder| kilde_frekvensregistret
    sty_digitaliseringsstyrelsen -->|klageinstans| kommune_alle
    min_forskning_uddannelse_og_digitalisering -->|klageinstans| sty_digitaliseringsstyrelsen
    lov_radioudstyrsloven -->|hjemmel_for| sty_digitaliseringsstyrelsen
    lov_radioudstyrsloven -->|hjemmel_for| sty_erhvervsstyrelsen
    sty_erhvervsstyrelsen -->|tilsyn| lov_radioudstyrsloven
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| bek_cookiebekendtgoerelsen
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| bek_kvalifikationsnaevnet
    lov_vurdering_af_udenlandske_uddannelseskvalifikationer -.->|hjemmel_for| bek_kvalifikationsnaevnet
    lov_teleloven -->|implementerer_EU| eu_dir_2018_1972
    lov_radiofrekvenser -->|implementerer_EU| eu_dir_2018_1972
    sty_uddannelses_og_forskningsstyrelsen -->|klageinstans| raad_akkrediteringsraadet
    dom_domstolene -->|domstolsproevelse| sty_digitaliseringsstyrelsen
    lov_teleinfrastrukturloven -->|henviser_til| lov_planloven
    lov_teleinfrastrukturloven -->|hjemmel_for| naevn_planklagenaevnet
    lov_teleinfrastrukturloven -->|hjemmel_for| naevn_teleklagenaevnet
    lov_teleinfrastrukturloven -->|hjemmel_for| sty_digitaliseringsstyrelsen
    lov_teleinfrastrukturloven -->|implementerer_EU| eu_dir_2018_1972
    min_forskning_uddannelse_og_digitalisering -->|ressortansvar| lov_teleinfrastrukturloven
    sty_digitaliseringsstyrelsen -->|tilsyn| lov_teleinfrastrukturloven
    lov_teleinfrastrukturloven -->|implementerer_EU| eu_reg_2024_1309
```

[← Overblik](oversigt.md)
