# Udenrigsministeriet

> Genereret af `scripts/build.py` fra `registry.yaml` (dato 2026-10-28). Redigér ikke i hånden.
> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. Grå stiplede bokse = nedlagt/omdøbt/ophævet.

Noder: 24 · kanter: 41

```mermaid
flowchart LR
    classDef ministerium fill:#1f3a5f,stroke:#0d1b2a,color:#fff
    classDef instans fill:#d7e3f4,stroke:#1f3a5f,color:#0d1b2a
    classDef klage fill:#f6dcc2,stroke:#8a4b08,color:#3b1f00
    classDef retsakt fill:#e6f2e6,stroke:#2e6b2e,color:#103010
    classDef eu fill:#fff3b0,stroke:#7a6a00,color:#333
    classDef kilde fill:#eee,stroke:#666,color:#222
    classDef nedlagt fill:#fff,stroke:#999,color:#999,stroke-dasharray:4 3
    min_udenrigs["Udenrigsministeriet"]:::ministerium
    org_danida_fellowship_centre["Danida Fellowship Centre (DFC)"]:::instans
    sty_eksportraadet["Danmarks Eksportråd (The Trade Council)"]:::instans
    org_diis["Dansk Institut for Internationale Studier (DIIS)"]:::instans
    org_dipd["Dansk Institut for Partier og Demokrati (DIPD)"]:::instans
    raad_forskningsfagligt_udvalg_udviklingsforskning["Det Rådgivende Forskningsfaglige Udvalg for Udviklingsforskning (FFU)"]:::instans
    raad_eksternt_fagligt_panel["Eksternt fagligt panel (udviklingssamarbejde)"]:::instans
    fond_impact_fund_denmark["Impact Fund Denmark (IFDK)"]:::instans
    org_institut_for_menneskerettigheder["Institut for Menneskerettigheder – Danmarks Nationale Menneskerettighedsinstitution"]:::instans
    raad_partnerskab_for_global_udvikling["Partnerskab for Global Udvikling (PGU)"]:::instans
    tilsyn_rigsrevisionen["Rigsrevisor (Rigsrevisionen)"]:::instans
    raad_for_menneskerettigheder["Rådet for Menneskerettigheder"]:::instans
    kilde_imr_afgoerelsesdatabasen["Afgørelsesdatabasen (Institut for Menneskerettigheder): EMD-domme og FN-udtalelser i sager mod Danmark"]:::kilde
    kilde_danida_transparency["Danida Transparency (Udenrigsministeriet)"]:::kilde
    kilde_imr_hoeringssvar["Høringssvar fra Institut for Menneskerettigheder"]:::kilde
    kilde_faelles_erhvervsfremstoed_retningslinjer["Retningslinjer og betingelser for fælles erhvervsfremstød (Trade Council)"]:::kilde
    naevn_eksportfremmebevillingsudvalget["Eksportfremmebevillingsudvalget (Trade Councils Bevillingsudvalg)"]:::klage
    bek_aabenhed_udviklingssamarbejde["Bekendtgørelse om åbenhed og inddragelse i forvaltningen af udviklingssamarbejdet"]:::retsakt
    lov_diis["Lov om Dansk Institut for Internationale Studier"]:::retsakt
    lov_institut_for_menneskerettigheder["Lov om Institut for Menneskerettigheder – Danmarks Nationale Menneskerettighedsinstitution"]:::retsakt
    lov_flerpartisamarbejde["Lov om etablering af Institut for Flerpartisamarbejde"]:::retsakt
    lov_udviklingssamarbejde["Lov om internationalt udviklingssamarbejde"]:::retsakt
    lov_udenrigstjenesten["Lov om udenrigstjenesten"]:::retsakt
    lov_eksportraadet["Lov om visse aspekter af Danmarks Eksportråds virke"]:::retsakt
    min_udenrigs -->|ressortansvar| lov_udenrigstjenesten
    min_udenrigs -->|ressortansvar| lov_udviklingssamarbejde
    min_udenrigs -->|ressortansvar| lov_eksportraadet
    min_udenrigs -.->|ressortansvar| lov_institut_for_menneskerettigheder
    min_udenrigs -.->|ressortansvar| lov_diis
    min_udenrigs -.->|ressortansvar| lov_flerpartisamarbejde
    min_udenrigs -.->|ressortansvar| bek_aabenhed_udviklingssamarbejde
    min_udenrigs -->|ressortansvar| sty_eksportraadet
    min_udenrigs -.->|ressortansvar| naevn_eksportfremmebevillingsudvalget
    min_udenrigs -.->|ressortansvar| fond_impact_fund_denmark
    min_udenrigs -.->|ressortansvar| org_institut_for_menneskerettigheder
    min_udenrigs -.->|ressortansvar| raad_for_menneskerettigheder
    min_udenrigs -->|ressortansvar| org_diis
    min_udenrigs -.->|ressortansvar| org_dipd
    min_udenrigs -->|ressortansvar| raad_eksternt_fagligt_panel
    min_udenrigs -->|ressortansvar| raad_partnerskab_for_global_udvikling
    min_udenrigs -->|ressortansvar| org_danida_fellowship_centre
    min_udenrigs -.->|ressortansvar| raad_forskningsfagligt_udvalg_udviklingsforskning
    lov_udviklingssamarbejde -->|hjemmel_for| bek_aabenhed_udviklingssamarbejde
    lov_udviklingssamarbejde -->|hjemmel_for| fond_impact_fund_denmark
    bek_aabenhed_udviklingssamarbejde -->|hjemmel_for| raad_eksternt_fagligt_panel
    bek_aabenhed_udviklingssamarbejde -->|hjemmel_for| raad_partnerskab_for_global_udvikling
    bek_aabenhed_udviklingssamarbejde -->|hjemmel_for| kilde_danida_transparency
    lov_eksportraadet -->|hjemmel_for| sty_eksportraadet
    lov_eksportraadet -->|hjemmel_for| naevn_eksportfremmebevillingsudvalget
    lov_eksportraadet -->|hjemmel_for| kilde_faelles_erhvervsfremstoed_retningslinjer
    lov_institut_for_menneskerettigheder -->|hjemmel_for| org_institut_for_menneskerettigheder
    lov_institut_for_menneskerettigheder -->|hjemmel_for| raad_for_menneskerettigheder
    lov_diis -->|hjemmel_for| org_diis
    lov_flerpartisamarbejde -->|hjemmel_for| org_dipd
    naevn_eksportfremmebevillingsudvalget -->|klageinstans| sty_eksportraadet
    min_udenrigs -->|tilsyn| fond_impact_fund_denmark
    min_udenrigs -->|tilsyn| org_danida_fellowship_centre
    tilsyn_rigsrevisionen -->|tilsyn| org_institut_for_menneskerettigheder
    tilsyn_rigsrevisionen -->|tilsyn| org_diis
    tilsyn_rigsrevisionen -->|tilsyn| org_dipd
    min_udenrigs -->|udsteder| bek_aabenhed_udviklingssamarbejde
    min_udenrigs -->|udsteder| kilde_danida_transparency
    sty_eksportraadet -->|udsteder| kilde_faelles_erhvervsfremstoed_retningslinjer
    org_institut_for_menneskerettigheder -->|udsteder| kilde_imr_afgoerelsesdatabasen
    org_institut_for_menneskerettigheder -->|udsteder| kilde_imr_hoeringssvar
```

[← Overblik](oversigt.md)
