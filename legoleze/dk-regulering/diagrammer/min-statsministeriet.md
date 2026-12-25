# Statsministeriet

> Genereret af `scripts/build.py` fra `registry.yaml` (dato 2026-10-28). Redigér ikke i hånden.
> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. Grå stiplede bokse = nedlagt/omdøbt/ophævet.

Noder: 54 · kanter: 58

```mermaid
flowchart LR
    classDef ministerium fill:#1f3a5f,stroke:#0d1b2a,color:#fff
    classDef instans fill:#d7e3f4,stroke:#1f3a5f,color:#0d1b2a
    classDef klage fill:#f6dcc2,stroke:#8a4b08,color:#3b1f00
    classDef retsakt fill:#e6f2e6,stroke:#2e6b2e,color:#103010
    classDef eu fill:#fff3b0,stroke:#7a6a00,color:#333
    classDef kilde fill:#eee,stroke:#666,color:#222
    classDef nedlagt fill:#fff,stroke:#999,color:#999,stroke-dasharray:4 3
    min_statsministeriet["Statsministeriet"]:::ministerium
    sty_ankestyrelsen["Ankestyrelsen"]:::instans
    sty_civilstyrelsen["Civilstyrelsen"]:::instans
    raad_epidemiudvalget["Folketingets Epidemiudvalg"]:::instans
    raad_finansudvalget["Folketingets Finansudvalg"]:::instans
    raad_indfoedsretsudvalget["Folketingets Indfødsretsudvalg"]:::instans
    raad_udvalget_for_forretningsordenen["Folketingets Udvalg for Forretningsordenen"]:::instans
    raad_folketingets_praesidium["Folketingets formand og Præsidium"]:::instans
    raad_granskningsudvalget["Granskningsudvalget"]:::instans
    sty_rigsombudsmanden_i_groenland["Rigsombudsmanden i Grønland"]:::instans
    sty_rigsombudsmanden_paa_faeroeerne["Rigsombudsmanden på Færøerne"]:::instans
    tilsyn_paragraf_71_tilsynet["§ 71-tilsynet (Folketingets Tilsyn i henhold til grundlovens § 71)"]:::instans
    kilde_groenlandsk_lovregister["Grønlandsk Lovregister"]:::kilde
    kilde_kgl_res_2024_08_29["Kongelig resolution af 29. august 2024 (oprettelse af Ministeriet for Grøn Trepart)"]:::kilde
    kilde_kgl_res_2026_06_03["Kongelig resolution af 3. juni 2026 (ressortændringer ved dannelsen af S-SF-M-RV-regeringen)"]:::kilde
    kilde_lovregister_for_faeroeerne["Lovregister for Færøerne"]:::kilde
    kilde_retsforskrifter_paa_groenlandsk["Retsforskrifter på grønlandsk (rigsombudsmanden.gl)"]:::kilde
    ombud_folketingets_ombudsmand["Folketingets Ombudsmand"]:::klage
    naevn_procesbevillingsnaevnet["Procesbevillingsnævnet"]:::klage
    dom_rigsretten["Rigsretten"]:::klage
    min_erhverv["Erhvervsministeriet"]:::ministerium
    min_forskning_uddannelse_og_digitalisering["Forsknings-, Uddannelses- og Digitaliseringsministeriet"]:::ministerium
    min_justits["Justitsministeriet"]:::ministerium
    min_klima_energi_og_forsyning["Klima-, Energi- og Forsyningsministeriet"]:::ministerium
    min_miljoe["Miljøministeriet"]:::ministerium
    min_natur_og_dyrevelfaerd["Ministeriet for Natur og Dyrevelfærd"]:::ministerium
    min_social["Socialministeriet"]:::ministerium
    min_miljoe_og_ligestilling["Miljø- og Ligestillingsministeriet (2024-3/6/2026) (omdøbt)"]:::nedlagt
    min_groen_trepart["Ministeriet for Grøn Trepart (29/8/2024-3/6/2026) (omdøbt)"]:::nedlagt
    bek_faderskab_groenland["Bekendtgørelse for Grønland om Rigsombudsmandens behandling af sager om faderskab og medmoderskab (BEK nr. 318 af 27/03/2024)"]:::retsakt
    bek_adoption_groenland["Bekendtgørelse for Grønland om adoption (BEK nr. 555 af 25/03/2021)"]:::retsakt
    bek_br18["Bekendtgørelse om bygningsreglement 2018 (BR18)"]:::retsakt
    bek_ressortoverfoersel_2023_174["Bekendtgørelse om ændring i forretningernes fordeling mellem ministrene (BEK nr. 174 af 10. februar 2023)"]:::retsakt
    bek_ressortoverfoersel_bolig_2026["Bekendtgørelse om ændring i forretningernes fordeling mellem ministrene (BEK nr. 514 af 8. juni 2026)"]:::retsakt
    bek_ressortoverfoersel_bbr_2026["Bekendtgørelse om ændring i forretningernes fordeling mellem ministrene (BEK nr. 958 af 3. november 2026)"]:::retsakt
    lov_byggeloven["Byggeloven (lov om byggeri)"]:::retsakt
    lov_grundloven["Danmarks Riges Grundlov"]:::retsakt
    bek_folketingets_forretningsorden["Forretningsorden for Folketinget"]:::retsakt
    lov_faeroeernes_hjemmestyre["Lov om Færøernes Hjemmestyre (hjemmestyreloven)"]:::retsakt
    lov_groenlands_selvstyre["Lov om Grønlands Selvstyre (selvstyreloven)"]:::retsakt
    lov_almenboligloven["Lov om almene boliger m.v. (almenboligloven)"]:::retsakt
    lov_andelsboligloven["Lov om andelsboligforeninger og andre boligfællesskaber (andelsboligloven)"]:::retsakt
    lov_byfornyelsesloven["Lov om byfornyelse og udvikling af byer (byfornyelsesloven)"]:::retsakt
    lov_bbr_loven["Lov om bygnings- og boligregistrering (BBR-loven)"]:::retsakt
    lov_overtagelsesloven_faeroeerne["Lov om de færøske myndigheders overtagelse af sager og sagsområder (overtagelsesloven)"]:::retsakt
    lov_ejerlejlighedsloven["Lov om ejerlejligheder (ejerlejlighedsloven)"]:::retsakt
    lov_folketingsvalg_groenland["Lov om folketingsvalg i Grønland"]:::retsakt
    lov_folketingsvalg_faeroeerne["Lov om folketingsvalg på Færøerne"]:::retsakt
    lov_husdyrbrugloven["Lov om husdyrbrug og anvendelse af gødning m.v. (husdyrbrugloven; tidl. lov om miljøgodkendelse m.v. af husdyrbrug)"]:::retsakt
    lov_lejeloven["Lov om leje (lejeloven)"]:::retsakt
    lov_retsplejeloven_for_faeroeerne["Retsplejelov for Færøerne"]:::retsakt
    lov_retsplejeloven_for_groenland["Retsplejelov for Grønland"]:::retsakt
    vejl_sager_vedroerende_faeroeerne["Vejledning om ministeriers behandling af sager vedrørende Færøerne (Statsministeriet)"]:::retsakt
    vejl_sager_vedroerende_groenland["Vejledning om ministeriers behandling af sager vedrørende Grønland (Statsministeriet)"]:::retsakt
    bek_ressortoverfoersel_bolig_2026 -->|henviser_til| bek_br18
    bek_ressortoverfoersel_bolig_2026 -.->|henviser_til| lov_almenboligloven
    bek_ressortoverfoersel_bolig_2026 -.->|henviser_til| lov_byfornyelsesloven
    bek_ressortoverfoersel_bolig_2026 -->|henviser_til| lov_byggeloven
    bek_ressortoverfoersel_bolig_2026 -.->|henviser_til| lov_lejeloven
    kilde_kgl_res_2024_08_29 -.->|henviser_til| lov_husdyrbrugloven
    kilde_kgl_res_2024_08_29 -->|henviser_til| min_groen_trepart
    kilde_kgl_res_2026_06_03 -->|henviser_til| min_groen_trepart
    kilde_kgl_res_2026_06_03 -->|henviser_til| min_klima_energi_og_forsyning
    kilde_kgl_res_2026_06_03 -->|henviser_til| min_miljoe
    kilde_kgl_res_2026_06_03 -->|henviser_til| min_miljoe_og_ligestilling
    kilde_kgl_res_2026_06_03 -->|henviser_til| min_natur_og_dyrevelfaerd
    lov_grundloven -->|hjemmel_for| ombud_folketingets_ombudsmand
    min_statsministeriet -->|ressortansvar| lov_grundloven
    min_statsministeriet -->|udsteder| bek_ressortoverfoersel_bolig_2026
    bek_ressortoverfoersel_bolig_2026 -->|henviser_til| lov_andelsboligloven
    bek_ressortoverfoersel_bolig_2026 -->|henviser_til| lov_ejerlejlighedsloven
    lov_grundloven -->|hjemmel_for| dom_rigsretten
    min_statsministeriet -->|ressortansvar| sty_rigsombudsmanden_i_groenland
    min_statsministeriet -->|ressortansvar| sty_rigsombudsmanden_paa_faeroeerne
    min_statsministeriet -->|ressortansvar| lov_faeroeernes_hjemmestyre
    min_statsministeriet -->|ressortansvar| lov_groenlands_selvstyre
    min_statsministeriet -->|ressortansvar| lov_overtagelsesloven_faeroeerne
    lov_faeroeernes_hjemmestyre -->|hjemmel_for| sty_rigsombudsmanden_paa_faeroeerne
    lov_retsplejeloven_for_faeroeerne -->|hjemmel_for| sty_rigsombudsmanden_paa_faeroeerne
    lov_retsplejeloven_for_groenland -->|hjemmel_for| sty_rigsombudsmanden_i_groenland
    lov_folketingsvalg_groenland -->|hjemmel_for| sty_rigsombudsmanden_i_groenland
    lov_folketingsvalg_faeroeerne -->|hjemmel_for| sty_rigsombudsmanden_paa_faeroeerne
    bek_adoption_groenland -->|hjemmel_for| sty_rigsombudsmanden_i_groenland
    bek_faderskab_groenland -->|hjemmel_for| sty_rigsombudsmanden_i_groenland
    naevn_procesbevillingsnaevnet -->|klageinstans| sty_rigsombudsmanden_paa_faeroeerne
    min_forskning_uddannelse_og_digitalisering -.->|klageinstans| sty_rigsombudsmanden_paa_faeroeerne
    sty_ankestyrelsen -->|klageinstans| sty_rigsombudsmanden_i_groenland
    min_social -.->|klageinstans| sty_rigsombudsmanden_i_groenland
    sty_civilstyrelsen -->|klageinstans| sty_rigsombudsmanden_i_groenland
    min_justits -->|delegation| sty_rigsombudsmanden_i_groenland
    sty_rigsombudsmanden_i_groenland -->|udsteder| kilde_groenlandsk_lovregister
    sty_rigsombudsmanden_paa_faeroeerne -->|udsteder| kilde_lovregister_for_faeroeerne
    sty_rigsombudsmanden_i_groenland -.->|udsteder| kilde_retsforskrifter_paa_groenlandsk
    min_statsministeriet -->|udsteder| vejl_sager_vedroerende_groenland
    vejl_sager_vedroerende_groenland -->|henviser_til| lov_groenlands_selvstyre
    min_statsministeriet -->|udsteder| vejl_sager_vedroerende_faeroeerne
    vejl_sager_vedroerende_faeroeerne -->|henviser_til| lov_faeroeernes_hjemmestyre
    vejl_sager_vedroerende_faeroeerne -->|henviser_til| lov_overtagelsesloven_faeroeerne
    lov_grundloven -->|hjemmel_for| tilsyn_paragraf_71_tilsynet
    lov_grundloven -.->|hjemmel_for| bek_folketingets_forretningsorden
    min_statsministeriet -.->|ressortansvar| bek_ressortoverfoersel_2023_174
    min_statsministeriet -->|udsteder| bek_ressortoverfoersel_2023_174
    bek_ressortoverfoersel_2023_174 -->|hjemmel_for| min_erhverv
    min_statsministeriet -->|udsteder| bek_ressortoverfoersel_bbr_2026
    bek_ressortoverfoersel_bbr_2026 -->|henviser_til| lov_bbr_loven
    bek_folketingets_forretningsorden -->|hjemmel_for| tilsyn_paragraf_71_tilsynet
    bek_folketingets_forretningsorden -->|hjemmel_for| raad_udvalget_for_forretningsordenen
    bek_folketingets_forretningsorden -->|hjemmel_for| raad_folketingets_praesidium
    bek_folketingets_forretningsorden -->|hjemmel_for| raad_granskningsudvalget
    bek_folketingets_forretningsorden -->|hjemmel_for| raad_finansudvalget
    bek_folketingets_forretningsorden -->|hjemmel_for| raad_indfoedsretsudvalget
    bek_folketingets_forretningsorden -->|hjemmel_for| raad_epidemiudvalget
```

[← Overblik](oversigt.md)
