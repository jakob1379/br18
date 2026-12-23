# Finansministeriet

> Genereret af `scripts/build.py` fra `registry.yaml` (dato 2026-10-28). Redigér ikke i hånden.
> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. Grå stiplede bokse = nedlagt/omdøbt/ophævet.

Noder: 37 · kanter: 59

```mermaid
flowchart LR
    classDef ministerium fill:#1f3a5f,stroke:#0d1b2a,color:#fff
    classDef instans fill:#d7e3f4,stroke:#1f3a5f,color:#0d1b2a
    classDef klage fill:#f6dcc2,stroke:#8a4b08,color:#3b1f00
    classDef retsakt fill:#e6f2e6,stroke:#2e6b2e,color:#103010
    classDef eu fill:#fff3b0,stroke:#7a6a00,color:#333
    classDef kilde fill:#eee,stroke:#666,color:#222
    classDef nedlagt fill:#fff,stroke:#999,color:#999,stroke-dasharray:4 3
    min_finans["Finansministeriet"]:::ministerium
    org_dream["DREAM (Danish Research Institute for Economic Analysis and Modelling)"]:::instans
    sty_energistyrelsen["Energistyrelsen"]:::instans
    sty_erhvervsstyrelsen["Erhvervsstyrelsen"]:::instans
    org_evida["Evida"]:::instans
    raad_udvalget_for_forretningsordenen["Folketingets Udvalg for Forretningsordenen"]:::instans
    tilsyn_forsyningstilsynet["Forsyningstilsynet"]:::instans
    raad_loenningsraadet["Lønningsrådet"]:::instans
    sty_medarbejder_og_kompetencestyrelsen["Medarbejder- og Kompetencestyrelsen"]:::instans
    tilsyn_rigsrevisionen["Rigsrevisor (Rigsrevisionen)"]:::instans
    sty_statens_administration["Statens Administration"]:::instans
    sty_statens_it["Statens It"]:::instans
    raad_statens_it_raad["Statens It-råd"]:::instans
    tilsyn_statsrevisorerne["Statsrevisorerne"]:::instans
    sty_oekonomistyrelsen["Økonomistyrelsen"]:::instans
    kilde_medst_domme_og_kendelser["Domme og kendelser om ansættelsesforhold i staten (medst.dk)"]:::kilde
    kilde_pav["Personale Administrativ Vejledning (PAV)"]:::kilde
    kilde_medst_cirkulaerer["Regler, aftaler og cirkulærer på statens område (cirkulaere.medst.dk)"]:::kilde
    kilde_statens_it_raad_statusrapporter["Statens It-råds statusrapporter og publikationer"]:::kilde
    kilde_oeav["Økonomisk Administrativ Vejledning (ØAV)"]:::kilde
    naevn_helbredsnaevnet["Nævnet for Helbredsbedømmelser i Tjenestemandssager (Helbredsnævnet)"]:::klage
    dom_tjenestemandsretten["Tjenestemandsretten"]:::klage
    bek_barselsfonden["Bekendtgørelse om Barselsfonden (BEK nr. 2271 af 29/12/2020)"]:::retsakt
    bek_helbredsnaevnet["Bekendtgørelse om Nævnet for Helbredsbedømmelser i Tjenestemandssager (Helbredsnævnet) (BEK nr. 504 af 23/05/2024)"]:::retsakt
    bek_tjenestemandsrettens_kompetence["Bekendtgørelse om Tjenestemandsrettens kompetence (BEK nr. 942 af 04/07/2017)"]:::retsakt
    bek_statslig_fleksjobordning["Bekendtgørelse om den statslige fleksjobordning (BEK nr. 2270 af 29/12/2020)"]:::retsakt
    bek_instruks_for_rigsrevisor["Bekendtgørelse om instruks for rigsrevisor om Rigsrevisionens forhold til offentligheden samt sagsbehandling"]:::retsakt
    bek_leveringspligt_faellesstatslige_ydelser["Bekendtgørelse om leveringspligt for fællesstatslige ydelser og systemer (BEK nr. 990 af 20/08/2024)"]:::retsakt
    bek_statens_regnskabsvaesen["Bekendtgørelse om statens regnskabsvæsen mv. (regnskabsbekendtgørelsen, BEK nr. 830 af 25/09/2026)"]:::retsakt
    cirk_medarbejder_og_kompetencestyrelsen["Cirkulære om Medarbejder- og Kompetencestyrelsen (CIR1H nr. 9475 af 10/06/2023)"]:::retsakt
    cirk_statens_it_raad["Cirkulære om Statens It-råd (CIR1H nr. 10064 af 30/10/2025)"]:::retsakt
    bek_folketingets_forretningsorden["Forretningsorden for Folketinget"]:::retsakt
    lov_gassikkerhedsloven["Gassikkerhedsloven (lov om sikkerhed ved gasanlæg, gasinstallationer og rørledninger til gas)"]:::retsakt
    lov_rigsrevisorloven["Lov om revisionen af statens regnskaber m.m. (rigsrevisorloven)"]:::retsakt
    lov_statsregnskabsloven["Lov om statens regnskabsvæsen m.v. (statsregnskabsloven)"]:::retsakt
    lov_tjenestemandspensionsloven["Lov om tjenestemandspension (tjenestemandspensionsloven)"]:::retsakt
    lov_tjenestemandsloven["Lov om tjenestemænd (tjenestemandsloven)"]:::retsakt
    min_finans -.->|ressortansvar| lov_rigsrevisorloven
    lov_rigsrevisorloven -->|hjemmel_for| tilsyn_rigsrevisionen
    lov_rigsrevisorloven -->|hjemmel_for| tilsyn_statsrevisorerne
    lov_rigsrevisorloven -->|hjemmel_for| raad_udvalget_for_forretningsordenen
    lov_rigsrevisorloven -->|hjemmel_for| bek_instruks_for_rigsrevisor
    bek_folketingets_forretningsorden -->|henviser_til| lov_rigsrevisorloven
    min_finans -->|ressortansvar| sty_oekonomistyrelsen
    min_finans -->|tilsyn| sty_oekonomistyrelsen
    min_finans -->|ressortansvar| lov_statsregnskabsloven
    lov_statsregnskabsloven -->|hjemmel_for| bek_statens_regnskabsvaesen
    bek_statens_regnskabsvaesen -->|hjemmel_for| sty_oekonomistyrelsen
    min_finans -->|ressortansvar| bek_statens_regnskabsvaesen
    min_finans -->|udsteder| bek_statens_regnskabsvaesen
    sty_oekonomistyrelsen -->|udsteder| kilde_oeav
    min_finans -->|ressortansvar| sty_medarbejder_og_kompetencestyrelsen
    min_finans -->|delegation| sty_medarbejder_og_kompetencestyrelsen
    cirk_medarbejder_og_kompetencestyrelsen -->|hjemmel_for| sty_medarbejder_og_kompetencestyrelsen
    min_finans -->|udsteder| cirk_medarbejder_og_kompetencestyrelsen
    min_finans -->|tilsyn| sty_medarbejder_og_kompetencestyrelsen
    min_finans -->|ressortansvar| lov_tjenestemandsloven
    sty_medarbejder_og_kompetencestyrelsen -->|udsteder| kilde_pav
    sty_medarbejder_og_kompetencestyrelsen -->|udsteder| kilde_medst_cirkulaerer
    sty_medarbejder_og_kompetencestyrelsen -->|udsteder| kilde_medst_domme_og_kendelser
    lov_tjenestemandsloven -->|hjemmel_for| dom_tjenestemandsretten
    lov_tjenestemandsloven -->|hjemmel_for| bek_tjenestemandsrettens_kompetence
    bek_tjenestemandsrettens_kompetence -->|hjemmel_for| dom_tjenestemandsretten
    min_finans -->|udsteder| bek_tjenestemandsrettens_kompetence
    min_finans -->|ressortansvar| naevn_helbredsnaevnet
    bek_helbredsnaevnet -->|hjemmel_for| naevn_helbredsnaevnet
    min_finans -->|udsteder| bek_helbredsnaevnet
    min_finans -->|ressortansvar| lov_tjenestemandspensionsloven
    lov_tjenestemandspensionsloven -->|hjemmel_for| naevn_helbredsnaevnet
    lov_tjenestemandspensionsloven -->|hjemmel_for| bek_helbredsnaevnet
    min_finans -.->|ressortansvar| raad_loenningsraadet
    lov_tjenestemandsloven -->|hjemmel_for| raad_loenningsraadet
    min_finans -->|ressortansvar| raad_statens_it_raad
    cirk_statens_it_raad -->|hjemmel_for| raad_statens_it_raad
    min_finans -->|udsteder| cirk_statens_it_raad
    raad_statens_it_raad -->|udsteder| kilde_statens_it_raad_statusrapporter
    min_finans -->|udsteder| bek_leveringspligt_faellesstatslige_ydelser
    bek_leveringspligt_faellesstatslige_ydelser -->|hjemmel_for| sty_oekonomistyrelsen
    min_finans -->|ressortansvar| sty_statens_administration
    min_finans -->|tilsyn| sty_statens_administration
    bek_leveringspligt_faellesstatslige_ydelser -->|hjemmel_for| sty_statens_administration
    min_finans -->|udsteder| bek_statslig_fleksjobordning
    bek_statslig_fleksjobordning -->|hjemmel_for| sty_statens_administration
    min_finans -->|klageinstans| sty_statens_administration
    min_finans -->|udsteder| bek_barselsfonden
    bek_barselsfonden -->|hjemmel_for| sty_statens_administration
    min_finans -->|ressortansvar| sty_statens_it
    min_finans -->|tilsyn| sty_statens_it
    bek_leveringspligt_faellesstatslige_ydelser -->|hjemmel_for| sty_statens_it
    min_finans -->|ressortansvar| org_dream
    min_finans -->|ressortansvar| org_evida
    lov_gassikkerhedsloven -->|hjemmel_for| org_evida
    org_evida -->|tilsyn| lov_gassikkerhedsloven
    sty_erhvervsstyrelsen -->|klageinstans| org_evida
    tilsyn_forsyningstilsynet -->|tilsyn| org_evida
    sty_energistyrelsen -->|tilsyn| org_evida
```

[← Overblik](oversigt.md)
