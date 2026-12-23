# Forsvarsministeriet

> Genereret af `scripts/build.py` fra `registry.yaml` (dato 2026-10-28). Redigér ikke i hånden.
> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. Grå stiplede bokse = nedlagt/omdøbt/ophævet.

Noder: 69 · kanter: 109

```mermaid
flowchart LR
    classDef ministerium fill:#1f3a5f,stroke:#0d1b2a,color:#fff
    classDef instans fill:#d7e3f4,stroke:#1f3a5f,color:#0d1b2a
    classDef klage fill:#f6dcc2,stroke:#8a4b08,color:#3b1f00
    classDef retsakt fill:#e6f2e6,stroke:#2e6b2e,color:#103010
    classDef eu fill:#fff3b0,stroke:#7a6a00,color:#333
    classDef kilde fill:#eee,stroke:#666,color:#222
    classDef nedlagt fill:#fff,stroke:#999,color:#999,stroke-dasharray:4 3
    min_forsvar["Forsvarsministeriet"]:::ministerium
    eu_dir_1999_92["Direktiv 1999/92/EF om minimumsforskrifter for sikkerhed og sundhed for arbejdstagere, som kan udsættes for risiko for eksplosiv atmosfære (ATEX-brugerdirektivet)"]:::eu
    eu_dir_2012_18["Seveso III-direktivet (direktiv 2012/18/EU om kontrol med risikoen for større uheld med farlige stoffer)"]:::eu
    sty_auditoeren["Auditøren (Auditørkontoret)"]:::instans
    sty_beredskabsstyrelsen["Beredskabsstyrelsen"]:::instans
    org_dansk_dekommissionering["Dansk Dekommissionering"]:::instans
    sty_etablissement_og_terraenkommandoen["Etablissement- og Terrænkommandoen"]:::instans
    sty_forsvarets_efterretningstjeneste["Forsvarets Efterretningstjeneste (FE)"]:::instans
    org_forsvarsakademiet["Forsvarsakademiet"]:::instans
    sty_forsvarskommandoen["Forsvarskommandoen (Forsvaret)"]:::instans
    sty_forsvarsministeriets_auditoerkorps["Forsvarsministeriets Auditørkorps"]:::instans
    sty_forsvarsministeriets_materiel_og_indkoebsstyrelse["Forsvarsministeriets Materiel- og Indkøbsstyrelse"]:::instans
    sty_forsvarsministeriets_regnskabsstyrelse["Forsvarsministeriets Regnskabsstyrelse"]:::instans
    kommune_redningsberedskaber["Fælleskommunale redningsberedskaber (§ 60-fællesskaber med fælles beredskabskommission)"]:::instans
    sty_generalauditoeren["Generalauditøren (Generalauditoriatet)"]:::instans
    sty_hjemmevaernskommandoen["Hjemmeværnskommandoen (Hjemmeværnet)"]:::instans
    kommune_alle["Kommunerne (98 kommunalbestyrelser)"]:::instans
    sty_personelkommandoen["Personelkommandoen"]:::instans
    sty_politikredsene["Politikredsene (politidirektørerne)"]:::instans
    sty_styrelsen_for_patientklager["Styrelsen for Patientklager"]:::instans
    sty_styrelsen_for_samfundssikkerhed["Styrelsen for Samfundssikkerhed"]:::instans
    tilsyn_efterretningstjenesterne["Tilsynet med Efterretningstjenesterne (TET)"]:::instans
    tilsyn_udvalget_vedroerende_efterretningstjenesterne["Udvalget vedrørende Efterretningstjenesterne"]:::instans
    org_veterancentret["Veterancentret"]:::instans
    kilde_auditoerkorpset_aarsberetninger["Auditørkorpsets årsberetninger"]:::kilde
    kilde_fe_produkter["FE's offentlige vurderinger og beretninger"]:::kilde
    kilde_forsvarsakademiet_studieordninger["Forsvarsakademiets studie- og uddannelsesordninger"]:::kilde
    kilde_generalauditoermeddelelser["Generalauditørmeddelelser"]:::kilde
    kilde_brs_dk["brs.dk (Beredskabsstyrelsen)"]:::kilde
    naevn_ankenaevnet_disciplinaersager_redningsberedskabet["Ankenævnet for disciplinarsager i redningsberedskabet"]:::klage
    naevn_disciplinarnaevnet["Disciplinarnævnet for militære disciplinarsager"]:::klage
    naevn_disciplinaernaevnet_redningsberedskabet["Disciplinarnævnet i redningsberedskabet"]:::klage
    dom_domstolene["Domstolene (byret, landsret, Højesteret)"]:::klage
    ombud_folketingets_ombudsmand["Folketingets Ombudsmand"]:::klage
    naevn_vaernepligtsnaevnet["Værnepligtsnævnet"]:::klage
    min_samfundssikkerhed_og_beredskab["Ministeriet for Samfundssikkerhed og Beredskab"]:::ministerium
    bek_brand_telte_campingomraader["Bekendtgørelse om brandværnsforanstaltninger for forsamlingstelte, salgsområder og campingområder, der ikke er omfattet af campingreglementet (BEK nr. 1382 af 15/12/2014), ophævet 1/7/2016 (ophævet)"]:::nedlagt
    bek_driftsmaessige_forskrifter["Driftsmæssige forskrifter for hoteller m.v., plejeinstitutioner, forsamlingslokaler, undervisningslokaler, daginstitutioner og butikker (BEK nr. 212 af 27/03/2008), ophævet 1/1/2022 (ophævet)"]:::nedlagt
    bek_forsvarets_dag["Bekendtgørelse om Forsvarets Dag, herunder session og indkaldelse til værnepligtstjeneste mv."]:::retsakt
    bek_vaernepligtsnaevnet["Bekendtgørelse om Værnepligtsnævnet"]:::retsakt
    bek_personoplysninger_forsvarets_internationale_virke["Bekendtgørelse om behandling af personoplysninger i forbindelse med Forsvarets internationale operative virke (BEK nr. 594 af 29/05/2018)"]:::retsakt
    tf_brandfarlige_vaesker["Bekendtgørelse om brandfarlige og brændbare væsker (BEK nr. 1639 af 06/12/2016), tidligere 'tekniske forskrifter for brandfarlige væsker'"]:::retsakt
    bek_br18["Bekendtgørelse om bygningsreglement 2018 (BR18)"]:::retsakt
    bek_disciplinarnaevn["Bekendtgørelse om disciplinarnævn"]:::retsakt
    bek_brs_henlaeggelse["Bekendtgørelse om henlæggelse af beføjelsen til at fastsætte regler til Beredskabsstyrelsen og om klageadgang (BEK nr. 1913 af 2015)"]:::retsakt
    bek_brs_soesikkerhed_henlaeggelse["Bekendtgørelse om henlæggelse af visse beføjelser efter lov om sikkerhed til søs til Beredskabsstyrelsen og om klageadgang (BEK nr. 634 af 06/06/2025)"]:::retsakt
    bek_eksplosionsfarlige_omraader["Bekendtgørelse om klassifikation af eksplosionsfarlige områder (BEK nr. 590 af 26/06/2003)"]:::retsakt
    bek_brs_ophaevelse_2021["Bekendtgørelse om ophævelse af visse bekendtgørelser på Beredskabsstyrelsens område (BEK nr 2340 af 2021)"]:::retsakt
    bek_risikobaseret_dimensionering["Bekendtgørelse om risikobaseret dimensionering og planer for det kommunale redningsberedskab (dimensioneringsbekendtgørelsen)"]:::retsakt
    tf_braendbare_faste_stoffer["Bekendtgørelse om tekniske forskrifter for brændbare faste stoffer (BEK nr. 1070 af 29/06/2020)"]:::retsakt
    tf_gasser["Bekendtgørelse om tekniske forskrifter for gasser (BEK nr. 1444 af 15/12/2010), herunder F-gas (flaskegas)"]:::retsakt
    bek_campingreglement["Bekendtgørelse om tilladelse til udlejning af arealer til campering og om indretning og benyttelse af campingpladser (campingreglementet) (BEK nr. 319 af 28/03/2019)"]:::retsakt
    bek_brs_tilsyn_henlaeggelse["Bekendtgørelse om tilsynet med det kommunale redningsberedskab og om henlæggelse af visse opgaver og beføjelser til Beredskabsstyrelsen (BEK nr. 27 af 14/01/1994)"]:::retsakt
    lov_beredskabsloven["Beredskabsloven"]:::retsakt
    vejl_brs_vejledninger["Beredskabsstyrelsens vejledninger og meddelelser (bl.a. om brandsyn, tekniske forskrifter, eksplosionsfarlige områder og risikobaseret dimensionering)"]:::retsakt
    bek_brandsyn["Brandsynsbekendtgørelsen (bekendtgørelse om brandsyn), BEK nr. 2341 af 09/12/2021"]:::retsakt
    cirk_hjemmevaernets_inddeling["Cirkulære om Hjemmeværnets inddeling"]:::retsakt
    lov_databeskyttelsesloven["Databeskyttelsesloven"]:::retsakt
    lov_fe_loven["FE-loven (bekendtgørelse af lov om Forsvarets Efterretningstjeneste)"]:::retsakt
    lov_forsvarsloven["Forsvarsloven (bekendtgørelse af lov om forsvarets formål, opgaver og organisation m.v.)"]:::retsakt
    lov_hjemmevaernsloven["Hjemmeværnsloven (bekendtgørelse af lov om hjemmeværnet)"]:::retsakt
    lov_lodsloven["Lodsloven (Bekendtgørelse af lodslov)"]:::retsakt
    lov_militaer_disciplinarlov["Militær disciplinarlov"]:::retsakt
    lov_militaer_retsplejelov["Militær retsplejelov"]:::retsakt
    lov_forsvarets_personel["Personelloven (bekendtgørelse af lov om forsvarets personel)"]:::retsakt
    plan_risikobaseret_dimensionering["Plan for risikobaseret dimensionering af det kommunale redningsberedskab"]:::retsakt
    lov_retsplejeloven["Retsplejeloven"]:::retsakt
    bek_risiko["Risikobekendtgørelsen (bekendtgørelse om kontrol med risikoen for større uheld med farlige stoffer)"]:::retsakt
    lov_vaernepligtsloven["Værnepligtsloven (bekendtgørelse af værnepligtsloven)"]:::retsakt
    min_samfundssikkerhed_og_beredskab -->|delegation| sty_beredskabsstyrelsen
    bek_br18 -->|henviser_til| lov_beredskabsloven
    bek_risiko -->|henviser_til| lov_beredskabsloven
    bek_brs_henlaeggelse -->|hjemmel_for| sty_beredskabsstyrelsen
    lov_beredskabsloven -->|hjemmel_for| bek_brandsyn
    lov_beredskabsloven -->|hjemmel_for| bek_brs_henlaeggelse
    lov_beredskabsloven -.->|hjemmel_for| bek_brs_ophaevelse_2021
    lov_beredskabsloven -.->|hjemmel_for| bek_driftsmaessige_forskrifter
    lov_beredskabsloven -->|hjemmel_for| bek_eksplosionsfarlige_omraader
    lov_beredskabsloven -->|hjemmel_for| bek_risiko
    lov_beredskabsloven -->|hjemmel_for| bek_risikobaseret_dimensionering
    lov_beredskabsloven -->|hjemmel_for| kommune_alle
    lov_beredskabsloven -->|hjemmel_for| kommune_redningsberedskaber
    lov_beredskabsloven -->|hjemmel_for| sty_beredskabsstyrelsen
    lov_beredskabsloven -->|hjemmel_for| tf_braendbare_faste_stoffer
    lov_beredskabsloven -->|hjemmel_for| tf_brandfarlige_vaesker
    lov_beredskabsloven -->|hjemmel_for| tf_gasser
    min_forsvar -.->|ressortansvar| lov_beredskabsloven
    min_forsvar -->|ressortansvar| sty_beredskabsstyrelsen
    ombud_folketingets_ombudsmand -->|tilsyn| sty_beredskabsstyrelsen
    sty_beredskabsstyrelsen -->|tilsyn| kommune_alle
    sty_beredskabsstyrelsen -->|tilsyn| kommune_redningsberedskaber
    sty_beredskabsstyrelsen -->|udsteder| bek_brandsyn
    sty_beredskabsstyrelsen -->|udsteder| bek_brs_ophaevelse_2021
    sty_beredskabsstyrelsen -->|udsteder| bek_driftsmaessige_forskrifter
    sty_beredskabsstyrelsen -->|udsteder| kilde_brs_dk
    sty_beredskabsstyrelsen -->|udsteder| tf_braendbare_faste_stoffer
    sty_beredskabsstyrelsen -->|udsteder| tf_brandfarlige_vaesker
    sty_beredskabsstyrelsen -->|udsteder| tf_gasser
    sty_beredskabsstyrelsen -->|udsteder| vejl_brs_vejledninger
    lov_beredskabsloven -->|hjemmel_for| bek_campingreglement
    lov_beredskabsloven -->|hjemmel_for| sty_politikredsene
    min_forsvar -.->|ressortansvar| lov_forsvarsloven
    min_forsvar -.->|ressortansvar| lov_fe_loven
    min_forsvar -.->|ressortansvar| lov_hjemmevaernsloven
    min_forsvar -.->|ressortansvar| lov_militaer_retsplejelov
    lov_militaer_retsplejelov -->|henviser_til| lov_retsplejeloven
    min_forsvar -.->|ressortansvar| lov_militaer_disciplinarlov
    min_forsvar -->|ressortansvar| sty_forsvarskommandoen
    min_forsvar -->|ressortansvar| sty_forsvarsministeriets_auditoerkorps
    lov_militaer_retsplejelov -->|hjemmel_for| sty_forsvarsministeriets_auditoerkorps
    min_forsvar -->|ressortansvar| sty_generalauditoeren
    min_forsvar -->|tilsyn| sty_generalauditoeren
    lov_militaer_retsplejelov -->|hjemmel_for| sty_generalauditoeren
    min_forsvar -->|ressortansvar| sty_auditoeren
    min_forsvar -->|tilsyn| sty_auditoeren
    lov_militaer_retsplejelov -->|hjemmel_for| sty_auditoeren
    sty_generalauditoeren -->|klageinstans| sty_auditoeren
    sty_generalauditoeren -->|tilsyn| sty_auditoeren
    sty_generalauditoeren -->|udsteder| kilde_generalauditoermeddelelser
    sty_forsvarsministeriets_auditoerkorps -->|udsteder| kilde_auditoerkorpset_aarsberetninger
    min_forsvar -->|ressortansvar| sty_forsvarets_efterretningstjeneste
    lov_fe_loven -->|hjemmel_for| sty_forsvarets_efterretningstjeneste
    lov_fe_loven -->|hjemmel_for| tilsyn_efterretningstjenesterne
    tilsyn_efterretningstjenesterne -->|tilsyn| sty_forsvarets_efterretningstjeneste
    sty_forsvarets_efterretningstjeneste -->|udsteder| kilde_fe_produkter
    min_forsvar -->|ressortansvar| sty_personelkommandoen
    lov_forsvarsloven -->|hjemmel_for| sty_personelkommandoen
    min_forsvar -->|ressortansvar| org_forsvarsakademiet
    sty_personelkommandoen -->|klageinstans| org_forsvarsakademiet
    org_forsvarsakademiet -->|udsteder| kilde_forsvarsakademiet_studieordninger
    min_forsvar -->|ressortansvar| sty_etablissement_og_terraenkommandoen
    min_forsvar -->|ressortansvar| org_veterancentret
    sty_styrelsen_for_patientklager -->|klageinstans| org_veterancentret
    min_forsvar -->|ressortansvar| sty_hjemmevaernskommandoen
    lov_hjemmevaernsloven -.->|hjemmel_for| sty_hjemmevaernskommandoen
    min_forsvar -.->|ressortansvar| cirk_hjemmevaernets_inddeling
    lov_hjemmevaernsloven -->|hjemmel_for| cirk_hjemmevaernets_inddeling
    cirk_hjemmevaernets_inddeling -->|hjemmel_for| sty_hjemmevaernskommandoen
    min_forsvar -->|ressortansvar| sty_forsvarsministeriets_materiel_og_indkoebsstyrelse
    min_forsvar -->|ressortansvar| sty_forsvarsministeriets_regnskabsstyrelse
    min_forsvar -.->|ressortansvar| naevn_disciplinarnaevnet
    lov_militaer_disciplinarlov -->|hjemmel_for| naevn_disciplinarnaevnet
    dom_domstolene -->|domstolsproevelse| naevn_disciplinarnaevnet
    min_forsvar -.->|ressortansvar| bek_disciplinarnaevn
    lov_militaer_disciplinarlov -->|hjemmel_for| bek_disciplinarnaevn
    bek_disciplinarnaevn -->|hjemmel_for| naevn_disciplinarnaevnet
    min_forsvar -.->|ressortansvar| lov_vaernepligtsloven
    min_forsvar -.->|ressortansvar| naevn_vaernepligtsnaevnet
    lov_vaernepligtsloven -->|hjemmel_for| bek_vaernepligtsnaevnet
    min_forsvar -.->|ressortansvar| bek_vaernepligtsnaevnet
    bek_vaernepligtsnaevnet -->|hjemmel_for| naevn_vaernepligtsnaevnet
    min_forsvar -.->|ressortansvar| bek_forsvarets_dag
    lov_vaernepligtsloven -->|hjemmel_for| bek_forsvarets_dag
    bek_forsvarets_dag -->|hjemmel_for| sty_personelkommandoen
    naevn_vaernepligtsnaevnet -->|klageinstans| sty_personelkommandoen
    min_forsvar -.->|ressortansvar| lov_forsvarets_personel
    lov_forsvarets_personel -->|hjemmel_for| sty_personelkommandoen
    lov_beredskabsloven -->|hjemmel_for| naevn_disciplinaernaevnet_redningsberedskabet
    lov_beredskabsloven -->|hjemmel_for| naevn_ankenaevnet_disciplinaersager_redningsberedskabet
    sty_beredskabsstyrelsen -->|tilsyn| org_dansk_dekommissionering
    tilsyn_udvalget_vedroerende_efterretningstjenesterne -->|tilsyn| sty_forsvarets_efterretningstjeneste
    lov_beredskabsloven -->|hjemmel_for| bek_brs_tilsyn_henlaeggelse
    bek_brs_tilsyn_henlaeggelse -->|hjemmel_for| sty_beredskabsstyrelsen
    bek_brs_soesikkerhed_henlaeggelse -->|hjemmel_for| sty_beredskabsstyrelsen
    bek_risiko -->|hjemmel_for| sty_beredskabsstyrelsen
    sty_beredskabsstyrelsen -->|tilsyn| bek_risiko
    lov_beredskabsloven -->|hjemmel_for| sty_styrelsen_for_samfundssikkerhed
    lov_beredskabsloven -->|hjemmel_for| bek_brand_telte_campingomraader
    sty_beredskabsstyrelsen -->|udsteder| bek_brand_telte_campingomraader
    min_forsvar -.->|ressortansvar| bek_personoplysninger_forsvarets_internationale_virke
    lov_databeskyttelsesloven -->|hjemmel_for| bek_personoplysninger_forsvarets_internationale_virke
    lov_lodsloven -.->|hjemmel_for| sty_beredskabsstyrelsen
    bek_brandsyn -->|hjemmel_for| kommune_alle
    bek_risikobaseret_dimensionering -->|hjemmel_for| plan_risikobaseret_dimensionering
    bek_eksplosionsfarlige_omraader -->|implementerer_EU| eu_dir_1999_92
    bek_risiko -->|implementerer_EU| eu_dir_2012_18
    bek_risiko -->|hjemmel_for| sty_politikredsene
    bek_risiko -->|hjemmel_for| kommune_alle
```

[← Overblik](oversigt.md)
