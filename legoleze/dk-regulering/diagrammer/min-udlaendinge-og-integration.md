# Udlændinge- og Integrationsministeriet

> Genereret af `scripts/build.py` fra `registry.yaml` (dato 2026-10-28). Redigér ikke i hånden.
> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. Grå stiplede bokse = nedlagt/omdøbt/ophævet.

Noder: 34 · kanter: 59

```mermaid
flowchart LR
    classDef ministerium fill:#1f3a5f,stroke:#0d1b2a,color:#fff
    classDef instans fill:#d7e3f4,stroke:#1f3a5f,color:#0d1b2a
    classDef klage fill:#f6dcc2,stroke:#8a4b08,color:#3b1f00
    classDef retsakt fill:#e6f2e6,stroke:#2e6b2e,color:#103010
    classDef eu fill:#fff3b0,stroke:#7a6a00,color:#333
    classDef kilde fill:#eee,stroke:#666,color:#222
    classDef nedlagt fill:#fff,stroke:#999,color:#999,stroke-dasharray:4 3
    min_udlaendinge_og_integration["Udlændinge- og Integrationsministeriet"]:::ministerium
    sty_ankestyrelsen["Ankestyrelsen"]:::instans
    raad_det_nationale_integrationsraad["Det Nationale Integrationsråd (DNIR)"]:::instans
    sty_hjemrejsestyrelsen["Hjemrejsestyrelsen"]:::instans
    sty_nationalt_id_center["Nationalt ID-center (NIDC)"]:::instans
    sty_politikredsene["Politikredsene (politidirektørerne)"]:::instans
    sty_siri["Styrelsen for International Rekruttering og Integration (SIRI)"]:::instans
    sty_udlaendingestyrelsen["Udlændingestyrelsen"]:::instans
    kilde_cde_landerapporter["CDE's udgivelser (landerapporter)"]:::kilde
    kilde_us_sanktionsliste_forkyndere["Den nationale sanktionsliste over religiøse forkyndere"]:::kilde
    kilde_fln_baggrundsmateriale["Flygtningenævnets baggrundsmateriale"]:::kilde
    kilde_fln_beretninger["Flygtningenævnets beretninger"]:::kilde
    kilde_fln_praksis["Flygtningenævnets praksis (resuméer)"]:::kilde
    kilde_fln_aarsrapporter["Flygtningenævnets årsrapporter"]:::kilde
    kilde_cde_forbudsliste["Forbudslisten mod modtagelse af donationer"]:::kilde
    kilde_maerk_publikationer["MÆRKs publikationer og materialer"]:::kilde
    kilde_nidc_landenotater["Nationalt ID-centers landespecifikke notater"]:::kilde
    kilde_nidc_aarsberetninger["Nationalt ID-centers årsberetninger"]:::kilde
    kilde_nyidanmark["Nyidanmark.dk (Udlændingestyrelsen og SIRI)"]:::kilde
    kilde_udln_praksis["Udlændingenævnets praksis (udln.dk)"]:::kilde
    kilde_udln_aarsberetninger["Udlændingenævnets årsberetninger"]:::kilde
    dom_byretterne["Byretterne"]:::klage
    naevn_flygtningenaevnet["Flygtningenævnet"]:::klage
    ombud_folketingets_ombudsmand["Folketingets Ombudsmand"]:::klage
    naevn_udlaendingenaevnet["Udlændingenævnet"]:::klage
    bek_forretningsorden_flygtningenaevnet["Bekendtgørelse om forretningsorden for Flygtningenævnet"]:::retsakt
    bek_forretningsorden_udlaendingenaevnet["Bekendtgørelse om forretningsorden for Udlændingenævnet"]:::retsakt
    bek_nidc_myndigheder["Bekendtgørelse om offentlige myndigheder, som Nationalt ID-center skal kunne betjene (BEK nr. 1212 af 13/10/2025)"]:::retsakt
    lov_hjemrejseloven["Hjemrejseloven (lov om hjemrejse for udlændinge uden lovligt ophold)"]:::retsakt
    lov_indfoedsretsloven["Indfødsretsloven (lov om dansk indfødsret)"]:::retsakt
    lov_integrationsloven["Integrationsloven (lov om integration af udlændinge i Danmark)"]:::retsakt
    lov_forbudsliste_donationer["Lov om forbud mod modtagelse af donationer fra visse fysiske og juridiske personer"]:::retsakt
    lov_repatrieringsloven["Repatrieringsloven"]:::retsakt
    lov_udlaendingeloven["Udlændingeloven"]:::retsakt
    min_udlaendinge_og_integration -->|ressortansvar| sty_udlaendingestyrelsen
    min_udlaendinge_og_integration -->|ressortansvar| sty_siri
    min_udlaendinge_og_integration -->|ressortansvar| sty_hjemrejsestyrelsen
    min_udlaendinge_og_integration -->|ressortansvar| naevn_udlaendingenaevnet
    min_udlaendinge_og_integration -->|ressortansvar| naevn_flygtningenaevnet
    min_udlaendinge_og_integration -->|ressortansvar| lov_udlaendingeloven
    min_udlaendinge_og_integration -->|ressortansvar| lov_hjemrejseloven
    min_udlaendinge_og_integration -->|ressortansvar| bek_forretningsorden_udlaendingenaevnet
    min_udlaendinge_og_integration -->|ressortansvar| bek_forretningsorden_flygtningenaevnet
    lov_udlaendingeloven -->|hjemmel_for| naevn_udlaendingenaevnet
    lov_udlaendingeloven -->|hjemmel_for| naevn_flygtningenaevnet
    lov_udlaendingeloven -->|hjemmel_for| bek_forretningsorden_udlaendingenaevnet
    lov_udlaendingeloven -->|hjemmel_for| bek_forretningsorden_flygtningenaevnet
    lov_udlaendingeloven -->|hjemmel_for| sty_udlaendingestyrelsen
    lov_udlaendingeloven -->|hjemmel_for| sty_siri
    lov_hjemrejseloven -->|hjemmel_for| sty_hjemrejsestyrelsen
    naevn_udlaendingenaevnet -->|klageinstans| sty_udlaendingestyrelsen
    naevn_udlaendingenaevnet -->|klageinstans| sty_siri
    naevn_udlaendingenaevnet -->|klageinstans| sty_hjemrejsestyrelsen
    naevn_flygtningenaevnet -->|klageinstans| sty_udlaendingestyrelsen
    sty_ankestyrelsen -->|klageinstans| sty_udlaendingestyrelsen
    dom_byretterne -->|domstolsproevelse| naevn_udlaendingenaevnet
    ombud_folketingets_ombudsmand -->|tilsyn| sty_hjemrejsestyrelsen
    naevn_udlaendingenaevnet -->|udsteder| kilde_udln_praksis
    naevn_udlaendingenaevnet -->|udsteder| kilde_udln_aarsberetninger
    naevn_flygtningenaevnet -->|udsteder| kilde_fln_praksis
    naevn_flygtningenaevnet -->|udsteder| kilde_fln_baggrundsmateriale
    sty_udlaendingestyrelsen -->|udsteder| kilde_nyidanmark
    sty_siri -->|udsteder| kilde_nyidanmark
    min_udlaendinge_og_integration -.->|ressortansvar| lov_integrationsloven
    naevn_flygtningenaevnet -->|udsteder| kilde_fln_beretninger
    naevn_flygtningenaevnet -->|udsteder| kilde_fln_aarsrapporter
    dom_byretterne -->|domstolsproevelse| lov_udlaendingeloven
    naevn_flygtningenaevnet -->|udsteder| bek_forretningsorden_flygtningenaevnet
    naevn_udlaendingenaevnet -->|udsteder| bek_forretningsorden_udlaendingenaevnet
    bek_forretningsorden_flygtningenaevnet -->|hjemmel_for| kilde_fln_baggrundsmateriale
    bek_forretningsorden_flygtningenaevnet -->|hjemmel_for| kilde_fln_beretninger
    bek_forretningsorden_udlaendingenaevnet -->|hjemmel_for| kilde_udln_aarsberetninger
    min_udlaendinge_og_integration -->|ressortansvar| sty_nationalt_id_center
    lov_udlaendingeloven -->|hjemmel_for| sty_nationalt_id_center
    lov_udlaendingeloven -->|hjemmel_for| bek_nidc_myndigheder
    bek_nidc_myndigheder -->|hjemmel_for| sty_nationalt_id_center
    min_udlaendinge_og_integration -->|ressortansvar| bek_nidc_myndigheder
    min_udlaendinge_og_integration -->|udsteder| bek_nidc_myndigheder
    sty_nationalt_id_center -->|udsteder| kilde_nidc_aarsberetninger
    sty_nationalt_id_center -->|udsteder| kilde_nidc_landenotater
    sty_udlaendingestyrelsen -->|udsteder| kilde_cde_landerapporter
    sty_udlaendingestyrelsen -->|udsteder| kilde_cde_forbudsliste
    sty_udlaendingestyrelsen -->|udsteder| kilde_us_sanktionsliste_forkyndere
    min_udlaendinge_og_integration -->|ressortansvar| lov_forbudsliste_donationer
    lov_forbudsliste_donationer -->|hjemmel_for| sty_udlaendingestyrelsen
    sty_siri -->|udsteder| kilde_maerk_publikationer
    min_udlaendinge_og_integration -.->|ressortansvar| raad_det_nationale_integrationsraad
    lov_integrationsloven -->|hjemmel_for| raad_det_nationale_integrationsraad
    naevn_udlaendingenaevnet -->|klageinstans| sty_politikredsene
    min_udlaendinge_og_integration -->|ressortansvar| lov_repatrieringsloven
    lov_repatrieringsloven -->|hjemmel_for| sty_ankestyrelsen
    min_udlaendinge_og_integration -->|ressortansvar| lov_indfoedsretsloven
    dom_byretterne -->|domstolsproevelse| lov_indfoedsretsloven
```

[← Overblik](oversigt.md)
