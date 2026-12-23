# Økonomi- og Indenrigsministeriet

> Genereret af `scripts/build.py` fra `registry.yaml` (dato 2026-10-28). Redigér ikke i hånden.
> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. Grå stiplede bokse = nedlagt/omdøbt/ophævet.

Noder: 39 · kanter: 57

```mermaid
flowchart LR
    classDef ministerium fill:#1f3a5f,stroke:#0d1b2a,color:#fff
    classDef instans fill:#d7e3f4,stroke:#1f3a5f,color:#0d1b2a
    classDef klage fill:#f6dcc2,stroke:#8a4b08,color:#3b1f00
    classDef retsakt fill:#e6f2e6,stroke:#2e6b2e,color:#103010
    classDef eu fill:#fff3b0,stroke:#7a6a00,color:#333
    classDef kilde fill:#eee,stroke:#666,color:#222
    classDef nedlagt fill:#fff,stroke:#999,color:#999,stroke-dasharray:4 3
    min_oekonomi_og_indenrigs["Økonomi- og Indenrigsministeriet"]:::ministerium
    sty_ankestyrelsen["Ankestyrelsen"]:::instans
    tilsyn_borgerraadgivere["Borgerrådgivere (kommunale borgerrådgiverfunktioner)"]:::instans
    raad_de_oekonomiske_raad["De Økonomiske Råd (Det Økonomiske Råd og Det Miljøøkonomiske Råd)"]:::instans
    kommune_redningsberedskaber["Fælleskommunale redningsberedskaber (§ 60-fællesskaber med fælles beredskabskommission)"]:::instans
    kommune_alle["Kommunerne (98 kommunalbestyrelser)"]:::instans
    region_alle["Regionerne (5 regionsråd)"]:::instans
    sty_rigsombudsmanden_i_groenland["Rigsombudsmanden i Grønland"]:::instans
    sty_rigsombudsmanden_paa_faeroeerne["Rigsombudsmanden på Færøerne"]:::instans
    org_vive["VIVE – Det Nationale Forsknings- og Analysecenter for Velfærd"]:::instans
    kilde_ast_principmeddelelser["Ankestyrelsens principmeddelelser og tilsynsudtalelser"]:::kilde
    kilde_ast_tilsynsudtalelser["Ankestyrelsens udtalelsesdatabase (kommunaltilsynet)"]:::kilde
    kilde_dors_rapporter["De Økonomiske Råds vismandsrapporter"]:::kilde
    org_kl["KL (Kommunernes Landsforening)"]:::kilde
    kilde_kommunale_dagsordener["Kommunale og regionale dagsordener og referater (beslutningsprotokoller)"]:::kilde
    kilde_kommunernes_loenningsnaevn_udtalelser["Kommunernes Lønningsnævns tilsynsudtalelser"]:::kilde
    kilde_valgnaevnet_meddelelser["Meddelelser fra Valgnævnet (beretninger og udvalgte afgørelser)"]:::kilde
    kilde_valg_generelle_skrivelser["Ministeriets generelle skrivelser og udtalelser om valg og folkeafstemninger"]:::kilde
    kilde_resumedatabasen["Resumédatabasen (ministeriets afgørelser og udtalelser om kommunale og regionale forhold)"]:::kilde
    kilde_vive_udgivelser["VIVEs udgivelser"]:::kilde
    kilde_partinavneregistret["Valgnævnets fortegnelser over godkendte partinavne (Partinavneregistret)"]:::kilde
    ombud_folketingets_ombudsmand["Folketingets Ombudsmand"]:::klage
    naevn_kommunernes_loenningsnaevn["Kommunernes Lønningsnævn"]:::klage
    naevn_regionernes_loennings_og_takstnaevn["Regionernes Lønnings- og Takstnævn (RLTN)"]:::klage
    naevn_valgbestyrelser["Valgbestyrelser (kommunal- og regionalvalg)"]:::klage
    naevn_valgnaevnet["Valgnævnet"]:::klage
    min_indenrigs_og_bolig["Indenrigs- og Boligministeriet (nedlagt)"]:::nedlagt
    org_statsforvaltningen["Statsforvaltningen (nedlagt)"]:::nedlagt
    bek_kommunernes_loenningsnaevn["Bekendtgørelse om Kommunernes Lønningsnævn"]:::retsakt
    bek_valgnaevnet_forretningsorden["Bekendtgørelse om forretningsorden for Valgnævnet"]:::retsakt
    lov_europaparlamentsvalgloven["Europa-Parlamentsvalgloven (bekendtgørelse af lov om valg af danske medlemmer til Europa-Parlamentet)"]:::retsakt
    lov_folketingsvalgloven["Folketingsvalgloven (bekendtgørelse af lov om valg til Folketinget)"]:::retsakt
    lov_kommunal_og_regionalvalgloven["Kommunal- og regionalvalgloven (bekendtgørelse af lov om kommunale og regionale valg)"]:::retsakt
    lov_kommunestyrelsesloven["Kommunestyrelsesloven (lov om kommunernes styrelse)"]:::retsakt
    lov_vive["Lov om Det Nationale Forsknings- og Analysecenter for Velfærd (lovbekendtgørelse)"]:::retsakt
    lov_de_oekonomiske_raad["Lov om Det Økonomiske Råd og Det Miljøøkonomiske Råd (lovbekendtgørelse)"]:::retsakt
    lov_folketingsvalg_groenland["Lov om folketingsvalg i Grønland"]:::retsakt
    lov_folketingsvalg_faeroeerne["Lov om folketingsvalg på Færøerne"]:::retsakt
    lov_regionsloven["Lov om regioner og om nedlæggelse af amtskommunerne, Hovedstadens Udviklingsråd og Hovedstadens Sygehusfællesskab (regionsloven)"]:::retsakt
    kilde_ast_principmeddelelser -->|henviser_til| lov_kommunestyrelsesloven
    lov_kommunestyrelsesloven -->|hjemmel_for| kilde_kommunale_dagsordener
    lov_kommunestyrelsesloven -->|hjemmel_for| kommune_alle
    lov_kommunestyrelsesloven -->|hjemmel_for| kommune_redningsberedskaber
    lov_kommunestyrelsesloven -->|hjemmel_for| sty_ankestyrelsen
    lov_regionsloven -->|hjemmel_for| region_alle
    lov_regionsloven -->|hjemmel_for| sty_ankestyrelsen
    min_oekonomi_og_indenrigs -->|ressortansvar| lov_kommunestyrelsesloven
    min_oekonomi_og_indenrigs -->|ressortansvar| lov_regionsloven
    min_oekonomi_og_indenrigs -->|ressortansvar| org_statsforvaltningen
    min_oekonomi_og_indenrigs -->|tilsyn| kommune_alle
    min_oekonomi_og_indenrigs -->|tilsyn| region_alle
    min_oekonomi_og_indenrigs -->|tilsyn| sty_ankestyrelsen
    sty_ankestyrelsen -->|udsteder| kilde_ast_tilsynsudtalelser
    min_oekonomi_og_indenrigs -->|ressortansvar| naevn_valgnaevnet
    min_oekonomi_og_indenrigs -->|ressortansvar| lov_folketingsvalgloven
    min_oekonomi_og_indenrigs -->|ressortansvar| lov_europaparlamentsvalgloven
    min_oekonomi_og_indenrigs -->|ressortansvar| lov_kommunal_og_regionalvalgloven
    min_oekonomi_og_indenrigs -->|ressortansvar| bek_valgnaevnet_forretningsorden
    min_oekonomi_og_indenrigs -->|ressortansvar| naevn_kommunernes_loenningsnaevn
    min_oekonomi_og_indenrigs -.->|ressortansvar| bek_kommunernes_loenningsnaevn
    min_oekonomi_og_indenrigs -->|ressortansvar| raad_de_oekonomiske_raad
    min_oekonomi_og_indenrigs -->|ressortansvar| lov_de_oekonomiske_raad
    min_oekonomi_og_indenrigs -->|ressortansvar| org_vive
    min_oekonomi_og_indenrigs -->|ressortansvar| lov_vive
    lov_folketingsvalgloven -->|hjemmel_for| naevn_valgnaevnet
    lov_folketingsvalgloven -->|hjemmel_for| bek_valgnaevnet_forretningsorden
    lov_europaparlamentsvalgloven -->|hjemmel_for| naevn_valgnaevnet
    lov_kommunestyrelsesloven -->|hjemmel_for| naevn_valgnaevnet
    lov_regionsloven -->|hjemmel_for| naevn_valgnaevnet
    lov_kommunestyrelsesloven -->|hjemmel_for| naevn_kommunernes_loenningsnaevn
    lov_kommunestyrelsesloven -->|hjemmel_for| bek_kommunernes_loenningsnaevn
    bek_kommunernes_loenningsnaevn -->|hjemmel_for| naevn_kommunernes_loenningsnaevn
    naevn_valgnaevnet -->|udsteder| kilde_valgnaevnet_meddelelser
    naevn_valgnaevnet -->|udsteder| kilde_partinavneregistret
    min_oekonomi_og_indenrigs -->|udsteder| kilde_resumedatabasen
    min_oekonomi_og_indenrigs -->|udsteder| kilde_valg_generelle_skrivelser
    naevn_kommunernes_loenningsnaevn -->|udsteder| kilde_kommunernes_loenningsnaevn_udtalelser
    raad_de_oekonomiske_raad -->|udsteder| kilde_dors_rapporter
    org_vive -->|udsteder| kilde_vive_udgivelser
    min_oekonomi_og_indenrigs -->|klageinstans| kommune_alle
    min_oekonomi_og_indenrigs -->|klageinstans| region_alle
    naevn_valgnaevnet -->|klageinstans| kommune_alle
    ombud_folketingets_ombudsmand -->|tilsyn| naevn_valgnaevnet
    naevn_kommunernes_loenningsnaevn -->|delegation| org_kl
    lov_de_oekonomiske_raad -->|hjemmel_for| raad_de_oekonomiske_raad
    lov_vive -->|hjemmel_for| org_vive
    min_indenrigs_og_bolig -->|udsteder| bek_valgnaevnet_forretningsorden
    min_indenrigs_og_bolig -->|udsteder| bek_kommunernes_loenningsnaevn
    lov_kommunal_og_regionalvalgloven -->|hjemmel_for| naevn_valgbestyrelser
    lov_kommunestyrelsesloven -->|hjemmel_for| tilsyn_borgerraadgivere
    lov_regionsloven -->|hjemmel_for| naevn_regionernes_loennings_og_takstnaevn
    min_oekonomi_og_indenrigs -->|ressortansvar| lov_folketingsvalg_groenland
    min_oekonomi_og_indenrigs -->|ressortansvar| lov_folketingsvalg_faeroeerne
    lov_folketingsvalg_groenland -->|hjemmel_for| sty_rigsombudsmanden_i_groenland
    lov_folketingsvalg_faeroeerne -->|hjemmel_for| sty_rigsombudsmanden_paa_faeroeerne
    bek_valgnaevnet_forretningsorden -.->|hjemmel_for| naevn_valgnaevnet
```

[← Overblik](oversigt.md)
