# Forsvarsministeriet

> Genereret af `scripts/build.py` fra `registry.yaml` (dato 2026-10-28). Redigér ikke i hånden.
> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. Grå stiplede bokse = nedlagt/omdøbt/ophævet.

Noder: 58 · kanter: 82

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
    sty_styrelsen_for_patientklager["Styrelsen for Patientklager"]:::instans
    tilsyn_efterretningstjenesterne["Tilsynet med Efterretningstjenesterne (TET)"]:::instans
    tilsyn_udvalget_vedroerende_efterretningstjenesterne["Udvalget vedrørende Efterretningstjenesterne"]:::instans
    org_veterancentret["Veterancentret"]:::instans
    kilde_auditoerkorpset_aarsberetninger["Auditørkorpsets årsberetninger"]:::kilde
    kilde_fe_produkter["FE's offentlige vurderinger og beretninger"]:::kilde
    kilde_forsvarsakademiet_studieordninger["Forsvarsakademiets studie- og uddannelsesordninger"]:::kilde
    kilde_generalauditoermeddelelser["Generalauditørmeddelelser"]:::kilde
    kilde_brs_dk["brs.dk (Beredskabsstyrelsen)"]:::kilde
    naevn_disciplinarnaevnet["Disciplinarnævnet for militære disciplinarsager"]:::klage
    dom_domstolene["Domstolene (byret, landsret, Højesteret)"]:::klage
    ombud_folketingets_ombudsmand["Folketingets Ombudsmand"]:::klage
    naevn_vaernepligtsnaevnet["Værnepligtsnævnet"]:::klage
    min_samfundssikkerhed_og_beredskab["Ministeriet for Samfundssikkerhed og Beredskab"]:::ministerium
    bek_driftsmaessige_forskrifter["Driftsmæssige forskrifter for hoteller m.v., plejeinstitutioner, forsamlingslokaler, undervisningslokaler, daginstitutioner og butikker (BEK nr. 212 af 27/03/2008), ophævet 1/1/2022 (ophævet)"]:::nedlagt
    bek_forsvarets_dag["Bekendtgørelse om Forsvarets Dag, herunder session og indkaldelse til værnepligtstjeneste mv."]:::retsakt
    bek_vaernepligtsnaevnet["Bekendtgørelse om Værnepligtsnævnet"]:::retsakt
    bek_personoplysninger_forsvarets_internationale_virke["Bekendtgørelse om behandling af personoplysninger i forbindelse med Forsvarets internationale operative virke (BEK nr. 594 af 29/05/2018)"]:::retsakt
    tf_brandfarlige_vaesker["Bekendtgørelse om brandfarlige og brændbare væsker (BEK nr. 1639 af 06/12/2016), tidligere 'tekniske forskrifter for brandfarlige væsker'"]:::retsakt
    bek_disciplinarnaevn["Bekendtgørelse om disciplinarnævn"]:::retsakt
    bek_brs_henlaeggelse["Bekendtgørelse om henlæggelse af beføjelsen til at fastsætte regler til Beredskabsstyrelsen og om klageadgang (BEK nr. 1913 af 2015)"]:::retsakt
    bek_brs_soesikkerhed_henlaeggelse["Bekendtgørelse om henlæggelse af visse beføjelser efter lov om sikkerhed til søs til Beredskabsstyrelsen og om klageadgang (BEK nr. 634 af 06/06/2025)"]:::retsakt
    bek_brs_ophaevelse_2021["Bekendtgørelse om ophævelse af visse bekendtgørelser på Beredskabsstyrelsens område (BEK nr 2340 af 2021)"]:::retsakt
    tf_braendbare_faste_stoffer["Bekendtgørelse om tekniske forskrifter for brændbare faste stoffer (BEK nr. 1070 af 29/06/2020)"]:::retsakt
    tf_gasser["Bekendtgørelse om tekniske forskrifter for gasser (BEK nr. 1444 af 15/12/2010), herunder F-gas (flaskegas)"]:::retsakt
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
    lov_center_for_cybersikkerhed["Lov om Center for Cybersikkerhed"]:::retsakt
    lov_militaer_disciplinarlov["Militær disciplinarlov"]:::retsakt
    lov_militaer_retsplejelov["Militær retsplejelov"]:::retsakt
    lov_forsvarets_personel["Personelloven (bekendtgørelse af lov om forsvarets personel)"]:::retsakt
    lov_retsplejeloven["Retsplejeloven"]:::retsakt
    bek_risiko["Risikobekendtgørelsen (bekendtgørelse om kontrol med risikoen for større uheld med farlige stoffer)"]:::retsakt
    lov_vaernepligtsloven["Værnepligtsloven (bekendtgørelse af værnepligtsloven)"]:::retsakt
    min_samfundssikkerhed_og_beredskab -->|delegation| sty_beredskabsstyrelsen
    bek_brs_henlaeggelse -->|hjemmel_for| sty_beredskabsstyrelsen
    lov_beredskabsloven -->|hjemmel_for| sty_beredskabsstyrelsen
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
    sty_beredskabsstyrelsen -->|tilsyn| org_dansk_dekommissionering
    tilsyn_udvalget_vedroerende_efterretningstjenesterne -->|tilsyn| sty_forsvarets_efterretningstjeneste
    bek_brs_tilsyn_henlaeggelse -->|hjemmel_for| sty_beredskabsstyrelsen
    bek_brs_soesikkerhed_henlaeggelse -->|hjemmel_for| sty_beredskabsstyrelsen
    bek_risiko -->|hjemmel_for| sty_beredskabsstyrelsen
    sty_beredskabsstyrelsen -->|tilsyn| bek_risiko
    min_forsvar -.->|ressortansvar| bek_personoplysninger_forsvarets_internationale_virke
    lov_databeskyttelsesloven -->|hjemmel_for| bek_personoplysninger_forsvarets_internationale_virke
    lov_lodsloven -.->|hjemmel_for| sty_beredskabsstyrelsen
    min_forsvar -.->|ressortansvar| lov_center_for_cybersikkerhed
    bek_brandsyn -->|hjemmel_for| kommune_alle
```

[← Overblik](oversigt.md)
