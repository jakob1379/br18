# Sundheds- og Kirkeministeriet

> Genereret af `scripts/build.py` fra `registry.yaml` (dato 2026-10-28). Redigér ikke i hånden.
> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. Grå stiplede bokse = nedlagt/omdøbt/ophævet.

Noder: 101 · kanter: 206

```mermaid
flowchart LR
    classDef ministerium fill:#1f3a5f,stroke:#0d1b2a,color:#fff
    classDef instans fill:#d7e3f4,stroke:#1f3a5f,color:#0d1b2a
    classDef klage fill:#f6dcc2,stroke:#8a4b08,color:#3b1f00
    classDef retsakt fill:#e6f2e6,stroke:#2e6b2e,color:#103010
    classDef eu fill:#fff3b0,stroke:#7a6a00,color:#333
    classDef kilde fill:#eee,stroke:#666,color:#222
    classDef nedlagt fill:#fff,stroke:#999,color:#999,stroke-dasharray:4 3
    min_sundhed_og_kirke["Sundheds- og Kirkeministeriet"]:::ministerium
    sty_ankestyrelsen["Ankestyrelsen"]:::instans
    tilsyn_biskopperne["Biskopperne"]:::instans
    org_dansk_dekommissionering["Dansk Dekommissionering"]:::instans
    raad_det_etiske_raad["Det Etiske Råd"]:::instans
    raad_raadgivende_udvalg_trossamfund["Det Rådgivende Udvalg vedrørende Trossamfund"]:::instans
    raad_det_mellemkirkelige_raad["Det mellemkirkelige Råd"]:::instans
    org_digital_sundhed_danmark["Digital Sundhed Danmark"]:::instans
    raad_epidemikommissionen["Epidemikommissionen"]:::instans
    org_folkekirkens_enhed_for_middelalderkirker["Folkekirkens Enhed for Middelalderkirker (FEM)"]:::instans
    org_folkekirkens_uddannelses_og_videnscenter["Folkekirkens Uddannelses- og Videnscenter (FUV)"]:::instans
    org_folkekirkens_kirkemusikskoler["Folkekirkens kirkemusikskoler"]:::instans
    raad_kirkegaardsbestyrelser["Kirkegårdsbestyrelser"]:::instans
    kommune_alle["Kommunerne (98 kommunalbestyrelser)"]:::instans
    raad_laegemiddelnaevnet["Lægemiddelnævnet"]:::instans
    sty_laegemiddelstyrelsen["Lægemiddelstyrelsen"]:::instans
    raad_menighedsraadene["Menighedsrådene"]:::instans
    org_nationalmuseet["Nationalmuseet"]:::instans
    tilsyn_provstiudvalgene["Provstiudvalgene"]:::instans
    region_alle["Regionerne (4 regionsråd)"]:::instans
    sty_statens_serum_institut["Statens Serum Institut"]:::instans
    raad_stiftsraadene["Stiftsrådene"]:::instans
    tilsyn_stiftsoevrighederne["Stiftsøvrighederne"]:::instans
    sty_styrelsen_for_patientklager["Styrelsen for Patientklager"]:::instans
    sty_styrelsen_for_patientsikkerhed["Styrelsen for Patientsikkerhed"]:::instans
    sty_styrelsen_for_samfundssikkerhed["Styrelsen for Samfundssikkerhed"]:::instans
    sty_sundhedsstyrelsen["Sundhedsstyrelsen"]:::instans
    org_udbetaling_danmark["Udbetaling Danmark"]:::instans
    org_veterancentret["Veterancentret"]:::instans
    kilde_stpk_klageafgoerelser["Afgørelser fra Styrelsen for Patientklager (stpk.dk)"]:::kilde
    kilde_stpk_disciplinaernaevn_afgoerelser["Afgørelser fra Sundhedsvæsenets Disciplinærnævn (stpk.dk)"]:::kilde
    kilde_stpk_erstatningsdomme["Domme fra erstatningsområdet (stpk.dk)"]:::kilde
    kilde_epidemikommissionens_indstillinger["Indstillinger fra Epidemikommissionen (skim.dk)"]:::kilde
    kilde_kirkeministeriets_afgoerelser["Kirkeministeriets offentliggjorte afgørelser (nyhedssider med PDF)"]:::kilde
    org_patienterstatningen["Patienterstatningen"]:::kilde
    kilde_patienterstatningen_afgoerelser["Patienterstatningens arkiv over tidligere afgørelser"]:::kilde
    kilde_stpk_publikationer["Publikationer, årsrapporter og praksissammenfatninger (stpk.dk)"]:::kilde
    kilde_medicintilskudsnaevnet_referater["Referater fra Medicintilskudsnævnet (laegemiddelstyrelsen.dk)"]:::kilde
    kilde_stpk_abortankenaevnet_resumeer["Resuméer af afgørelser fra Abortankenævnet (stpk.dk)"]:::kilde
    kilde_stpk_abortnaevnet_resumeer["Resuméer af afgørelser fra Abortnævnet (stpk.dk)"]:::kilde
    kilde_stps_tilsynsrapporter["Tilsynsrapporter (Styrelsen for Patientsikkerhed)"]:::kilde
    kilde_trossamfundsregistret["Trossamfundsregistret (liste over anerkendte trossamfund og menigheder)"]:::kilde
    naevn_abortankenaevnet["Abortankenævnet"]:::klage
    naevn_abortnaevnet["Abortnævnet"]:::klage
    naevn_ankenaevnet_for_besoegsrestriktioner["Ankenævnet for Besøgsrestriktioner"]:::klage
    naevn_ankenaevnet_for_patienterstatningen["Ankenævnet for Patienterstatningen"]:::klage
    naevn_ankenaevnet_for_tilsynsafgoerelser["Ankenævnet for Tilsynsafgørelser"]:::klage
    naevn_videnskabsetiske_medicinske_komiteer["De Videnskabsetiske Medicinske Komitéer"]:::klage
    naevn_regionale_videnskabsetiske_komiteer["De regionale videnskabsetiske komitéer"]:::klage
    naevn_det_psykiatriske_ankenaevn["Det Psykiatriske Ankenævn"]:::klage
    naevn_det_psykiatriske_patientklagenaevn["Det Psykiatriske Patientklagenævn"]:::klage
    dom_domstolene["Domstolene (byret, landsret, Højesteret)"]:::klage
    ombud_folketingets_ombudsmand["Folketingets Ombudsmand"]:::klage
    naevn_medicintilskudsnaevnet["Medicintilskudsnævnet"]:::klage
    naevn_national_videnskabsetisk_komite["National Videnskabsetisk Komité (NVK)"]:::klage
    naevn_praksisklagenaevnet["Praksisklagenævnet"]:::klage
    naevn_sundhedsvaesenets_disciplinaernaevn["Sundhedsvæsenets Disciplinærnævn"]:::klage
    naevn_tvangsbehandlingsnaevnet["Tvangsbehandlingsnævnet"]:::klage
    org_det_forberedende_digital_sundhed_danmark["Det Forberedende Digital Sundhed Danmark (nedlagt)"]:::nedlagt
    sty_sundhedsdatastyrelsen["Sundhedsdatastyrelsen (nedlagt)"]:::nedlagt
    bek_folkekirkens_enhed_for_middelalderkirker["Bekendtgørelse om Folkekirkens Enhed for Middelalderkirker"]:::retsakt
    bek_folkekirkens_uddannelses_og_videnscenter["Bekendtgørelse om Folkekirkens Uddannelses- og Videnscenter"]:::retsakt
    bek_patientklager_screening_af_klager["Bekendtgørelse om Styrelsen for Patientklagers screening af klager og videregivelse af sagsakter til Styrelsen for Patientsikkerhed"]:::retsakt
    bek_klageadgang_ansaettelse_praester_provster["Bekendtgørelse om afskæring af klageadgang for visse afgørelser i ansættelses- og personalesager for folkekirkens præster og provster"]:::retsakt
    bek_mellemkirkeligt_arbejde["Bekendtgørelse om folkekirkens deltagelse i mellemkirkeligt arbejde"]:::retsakt
    bek_folkekirkens_kirkebygninger_og_kirkegaarde["Bekendtgørelse om folkekirkens kirkebygninger og kirkegårde (BEK nr. 1813 af 29/12/2025)"]:::retsakt
    bek_forretningsorden_abortankenaevnet["Bekendtgørelse om forretningsorden for Abortankenævnet (BEK nr. 553 af 26/05/2025)"]:::retsakt
    bek_forretningsorden_abortnaevnet["Bekendtgørelse om forretningsorden for Abortnævnet (BEK nr. 552 af 26/05/2025)"]:::retsakt
    bek_forretningsorden_ankenaevnet_for_patienterstatningen["Bekendtgørelse om forretningsorden for Ankenævnet for Patienterstatningen"]:::retsakt
    bek_forretningsorden_psykiatriske_ankenaevn["Bekendtgørelse om forretningsorden for Det Psykiatriske Ankenævn"]:::retsakt
    bek_forretningsorden_psykiatriske_patientklagenaevn["Bekendtgørelse om forretningsorden for Det Psykiatriske Patientklagenævn"]:::retsakt
    bek_forretningsorden_epidemikommissionen["Bekendtgørelse om forretningsorden for Epidemikommissionen"]:::retsakt
    bek_forretningsorden_laegemiddelnaevnet["Bekendtgørelse om forretningsorden for Lægemiddelnævnet"]:::retsakt
    bek_forretningsorden_medicintilskudsnaevnet["Bekendtgørelse om forretningsorden for Medicintilskudsnævnet"]:::retsakt
    bek_forretningsorden_disciplinaernaevn["Bekendtgørelse om forretningsorden for Sundhedsvæsenets Disciplinærnævn"]:::retsakt
    bek_forretningsorden_tvangsbehandlingsnaevnet["Bekendtgørelse om forretningsorden for Tvangsbehandlingsnævnet"]:::retsakt
    bek_ikke_autoriserede_persongrupper_disciplinaernaevn["Bekendtgørelse om ikke-autoriserede persongrupper, der er omfattet af Sundhedsvæsenets Disciplinærnævns virksomhed"]:::retsakt
    bek_provstiudvalgenes_og_budgetudvalgenes_virksomhed["Bekendtgørelse om provstiudvalgenes og budgetudvalgenes virksomhed"]:::retsakt
    bek_tilbagemelding_helbredsmaessige_fund_forskning["Bekendtgørelse om tilbagemelding om væsentlige helbredsmæssige fund fra anmeldelsespligtige sundhedsvidenskabelige og sundhedsdatavidenskabelige forskningsprojekter, kliniske afprøvninger af medicinsk udstyr, undersøgelse af ydeevne af medicinsk udstyr til in vitro-diagnostik samt visse registerforskningsprojekter (BEK nr. 736 af 24/05/2022)"]:::retsakt
    bek_vedtaegter_patienterstatningen["Bekendtgørelse om vedtægter for Patienterstatningen"]:::retsakt
    lov_databeskyttelsesloven["Databeskyttelsesloven"]:::retsakt
    lov_komiteloven["Komitéloven (lov om videnskabsetisk behandling af sundhedsvidenskabelige og sundhedsdatavidenskabelige forskningsprojekter)"]:::retsakt
    lov_det_etiske_raad["Lov om Det Etiske Råd"]:::retsakt
    lov_digital_sundhed_danmark["Lov om Digital Sundhed Danmark"]:::retsakt
    lov_ansaettelse_i_stillinger_i_folkekirken["Lov om ansættelse i stillinger i folkekirken m.v."]:::retsakt
    lov_psykiatriloven["Lov om anvendelse af tvang i psykiatrien m.v. (psykiatriloven)"]:::retsakt
    lov_autorisation_sundhedspersoner["Lov om autorisation af sundhedspersoner og om sundhedsfaglig virksomhed (autorisationsloven)"]:::retsakt
    lov_bestyrelse_og_brug_af_folkekirkens_kirker["Lov om bestyrelse og brug af folkekirkens kirker m.m."]:::retsakt
    lov_epidemiloven["Lov om epidemier m.v. (epidemiloven)"]:::retsakt
    lov_folkekirkens_kirkebygninger_og_kirkegaarde["Lov om folkekirkens kirkebygninger og kirkegårde"]:::retsakt
    lov_folkekirkens_oekonomi["Lov om folkekirkens økonomi"]:::retsakt
    lov_klage_og_erstatningsloven["Lov om klage- og erstatningsadgang inden for sundhedsvæsenet"]:::retsakt
    lov_laegemiddelloven["Lov om lægemidler (lægemiddelloven)"]:::retsakt
    lov_menighedsraadsloven["Lov om menighedsråd"]:::retsakt
    lov_videnskabsetik_medicinsk_udstyr["Lov om videnskabsetisk behandling af kliniske afprøvninger af medicinsk udstyr og undersøgelser af ydeevne af medicinsk udstyr til in vitro-diagnostik m.v."]:::retsakt
    lov_sundhedsloven["Sundhedsloven"]:::retsakt
    lov_trossamfundsloven["Trossamfundsloven (lov om trossamfund uden for folkekirken)"]:::retsakt
    vejl_abort_og_fosterreduktion["Vejledning om abort og fosterreduktion"]:::retsakt
    vejl_gratis_vaccination["Vejledning om gratis vaccination mod visse smitsomme sygdomme m.v."]:::retsakt
    vejl_registrering_af_behandlingssteder["Vejledning om registrering af og underretning om offentlige og private behandlingssteder samt offentliggørelse af tilsynsrapporter m.v."]:::retsakt
    vejl_tavshedspligt_over_for_paaroerende["Vejledning om sundhedspersoners tavshedspligt ved dialog og samarbejde med patienters pårørende"]:::retsakt
    min_sundhed_og_kirke -->|ressortansvar| sty_sundhedsstyrelsen
    min_sundhed_og_kirke -->|ressortansvar| sty_styrelsen_for_patientsikkerhed
    min_sundhed_og_kirke -->|ressortansvar| sty_styrelsen_for_patientklager
    min_sundhed_og_kirke -->|ressortansvar| sty_laegemiddelstyrelsen
    min_sundhed_og_kirke -->|ressortansvar| sty_sundhedsdatastyrelsen
    min_sundhed_og_kirke -->|ressortansvar| sty_statens_serum_institut
    min_sundhed_og_kirke -->|ressortansvar| naevn_sundhedsvaesenets_disciplinaernaevn
    lov_klage_og_erstatningsloven -->|hjemmel_for| naevn_sundhedsvaesenets_disciplinaernaevn
    min_sundhed_og_kirke -->|ressortansvar| naevn_ankenaevnet_for_patienterstatningen
    lov_klage_og_erstatningsloven -->|hjemmel_for| naevn_ankenaevnet_for_patienterstatningen
    min_sundhed_og_kirke -->|ressortansvar| naevn_tvangsbehandlingsnaevnet
    lov_klage_og_erstatningsloven -->|hjemmel_for| naevn_tvangsbehandlingsnaevnet
    min_sundhed_og_kirke -->|ressortansvar| naevn_ankenaevnet_for_tilsynsafgoerelser
    lov_klage_og_erstatningsloven -->|hjemmel_for| naevn_ankenaevnet_for_tilsynsafgoerelser
    lov_klage_og_erstatningsloven -->|hjemmel_for| org_patienterstatningen
    min_sundhed_og_kirke -->|ressortansvar| naevn_det_psykiatriske_ankenaevn
    min_sundhed_og_kirke -->|ressortansvar| naevn_det_psykiatriske_patientklagenaevn
    min_sundhed_og_kirke -->|ressortansvar| raad_laegemiddelnaevnet
    min_sundhed_og_kirke -->|ressortansvar| org_patienterstatningen
    min_sundhed_og_kirke -->|ressortansvar| lov_sundhedsloven
    min_sundhed_og_kirke -->|ressortansvar| lov_autorisation_sundhedspersoner
    min_sundhed_og_kirke -->|ressortansvar| lov_klage_og_erstatningsloven
    min_sundhed_og_kirke -->|ressortansvar| lov_laegemiddelloven
    min_sundhed_og_kirke -->|ressortansvar| lov_psykiatriloven
    lov_sundhedsloven -->|hjemmel_for| sty_sundhedsstyrelsen
    lov_sundhedsloven -->|hjemmel_for| sty_styrelsen_for_patientsikkerhed
    lov_autorisation_sundhedspersoner -->|hjemmel_for| sty_styrelsen_for_patientsikkerhed
    lov_klage_og_erstatningsloven -->|hjemmel_for| sty_styrelsen_for_patientklager
    lov_psykiatriloven -->|hjemmel_for| naevn_det_psykiatriske_patientklagenaevn
    lov_psykiatriloven -->|hjemmel_for| naevn_det_psykiatriske_ankenaevn
    lov_laegemiddelloven -->|hjemmel_for| raad_laegemiddelnaevnet
    lov_klage_og_erstatningsloven -->|hjemmel_for| bek_forretningsorden_disciplinaernaevn
    bek_forretningsorden_disciplinaernaevn -->|hjemmel_for| naevn_sundhedsvaesenets_disciplinaernaevn
    min_sundhed_og_kirke -->|ressortansvar| bek_forretningsorden_disciplinaernaevn
    lov_klage_og_erstatningsloven -->|hjemmel_for| bek_forretningsorden_ankenaevnet_for_patienterstatningen
    bek_forretningsorden_ankenaevnet_for_patienterstatningen -->|hjemmel_for| naevn_ankenaevnet_for_patienterstatningen
    min_sundhed_og_kirke -->|ressortansvar| bek_forretningsorden_ankenaevnet_for_patienterstatningen
    lov_klage_og_erstatningsloven -->|hjemmel_for| bek_forretningsorden_tvangsbehandlingsnaevnet
    bek_forretningsorden_tvangsbehandlingsnaevnet -->|hjemmel_for| naevn_tvangsbehandlingsnaevnet
    min_sundhed_og_kirke -->|ressortansvar| bek_forretningsorden_tvangsbehandlingsnaevnet
    lov_psykiatriloven -->|hjemmel_for| bek_forretningsorden_psykiatriske_patientklagenaevn
    bek_forretningsorden_psykiatriske_patientklagenaevn -->|hjemmel_for| naevn_det_psykiatriske_patientklagenaevn
    min_sundhed_og_kirke -->|ressortansvar| bek_forretningsorden_psykiatriske_patientklagenaevn
    lov_psykiatriloven -->|hjemmel_for| bek_forretningsorden_psykiatriske_ankenaevn
    bek_forretningsorden_psykiatriske_ankenaevn -->|hjemmel_for| naevn_det_psykiatriske_ankenaevn
    min_sundhed_og_kirke -->|ressortansvar| bek_forretningsorden_psykiatriske_ankenaevn
    lov_klage_og_erstatningsloven -->|hjemmel_for| bek_vedtaegter_patienterstatningen
    bek_vedtaegter_patienterstatningen -->|hjemmel_for| org_patienterstatningen
    min_sundhed_og_kirke -->|ressortansvar| bek_vedtaegter_patienterstatningen
    lov_laegemiddelloven -->|hjemmel_for| bek_forretningsorden_laegemiddelnaevnet
    bek_forretningsorden_laegemiddelnaevnet -->|hjemmel_for| raad_laegemiddelnaevnet
    min_sundhed_og_kirke -->|ressortansvar| bek_forretningsorden_laegemiddelnaevnet
    lov_klage_og_erstatningsloven -->|hjemmel_for| bek_patientklager_screening_af_klager
    bek_patientklager_screening_af_klager -->|hjemmel_for| sty_styrelsen_for_patientklager
    min_sundhed_og_kirke -->|ressortansvar| bek_patientklager_screening_af_klager
    lov_klage_og_erstatningsloven -->|hjemmel_for| bek_ikke_autoriserede_persongrupper_disciplinaernaevn
    bek_ikke_autoriserede_persongrupper_disciplinaernaevn -->|hjemmel_for| naevn_sundhedsvaesenets_disciplinaernaevn
    min_sundhed_og_kirke -->|ressortansvar| bek_ikke_autoriserede_persongrupper_disciplinaernaevn
    naevn_ankenaevnet_for_patienterstatningen -->|klageinstans| org_patienterstatningen
    naevn_ankenaevnet_for_tilsynsafgoerelser -->|klageinstans| sty_styrelsen_for_patientsikkerhed
    sty_styrelsen_for_patientklager -->|klageinstans| kommune_alle
    sty_styrelsen_for_patientklager -->|klageinstans| region_alle
    sty_styrelsen_for_patientklager -->|klageinstans| sty_sundhedsstyrelsen
    naevn_det_psykiatriske_ankenaevn -->|klageinstans| naevn_det_psykiatriske_patientklagenaevn
    sty_styrelsen_for_patientklager -->|udsteder| kilde_stpk_klageafgoerelser
    naevn_sundhedsvaesenets_disciplinaernaevn -->|udsteder| kilde_stpk_disciplinaernaevn_afgoerelser
    naevn_ankenaevnet_for_patienterstatningen -->|udsteder| kilde_stpk_erstatningsdomme
    sty_styrelsen_for_patientklager -->|udsteder| kilde_stpk_publikationer
    sty_styrelsen_for_patientsikkerhed -->|udsteder| kilde_stps_tilsynsrapporter
    sty_styrelsen_for_patientsikkerhed -->|tilsyn| region_alle
    sty_styrelsen_for_patientsikkerhed -->|tilsyn| kommune_alle
    min_sundhed_og_kirke -->|ressortansvar| raad_menighedsraadene
    min_sundhed_og_kirke -->|ressortansvar| raad_kirkegaardsbestyrelser
    min_sundhed_og_kirke -->|ressortansvar| tilsyn_biskopperne
    min_sundhed_og_kirke -->|ressortansvar| tilsyn_stiftsoevrighederne
    min_sundhed_og_kirke -->|ressortansvar| tilsyn_provstiudvalgene
    min_sundhed_og_kirke -->|ressortansvar| raad_raadgivende_udvalg_trossamfund
    min_sundhed_og_kirke -->|ressortansvar| lov_menighedsraadsloven
    min_sundhed_og_kirke -->|ressortansvar| lov_folkekirkens_oekonomi
    min_sundhed_og_kirke -->|ressortansvar| lov_bestyrelse_og_brug_af_folkekirkens_kirker
    min_sundhed_og_kirke -->|ressortansvar| lov_folkekirkens_kirkebygninger_og_kirkegaarde
    min_sundhed_og_kirke -->|ressortansvar| lov_trossamfundsloven
    min_sundhed_og_kirke -->|ressortansvar| lov_ansaettelse_i_stillinger_i_folkekirken
    min_sundhed_og_kirke -->|ressortansvar| bek_klageadgang_ansaettelse_praester_provster
    min_sundhed_og_kirke -->|ressortansvar| bek_provstiudvalgenes_og_budgetudvalgenes_virksomhed
    tilsyn_biskopperne -->|klageinstans| raad_menighedsraadene
    tilsyn_biskopperne -->|klageinstans| tilsyn_provstiudvalgene
    tilsyn_biskopperne -->|tilsyn| raad_menighedsraadene
    tilsyn_stiftsoevrighederne -->|tilsyn| raad_menighedsraadene
    tilsyn_provstiudvalgene -->|tilsyn| raad_menighedsraadene
    lov_menighedsraadsloven -->|hjemmel_for| raad_menighedsraadene
    lov_menighedsraadsloven -->|hjemmel_for| tilsyn_stiftsoevrighederne
    lov_menighedsraadsloven -->|hjemmel_for| tilsyn_provstiudvalgene
    lov_menighedsraadsloven -->|hjemmel_for| tilsyn_biskopperne
    lov_folkekirkens_kirkebygninger_og_kirkegaarde -->|hjemmel_for| raad_kirkegaardsbestyrelser
    lov_trossamfundsloven -->|hjemmel_for| raad_raadgivende_udvalg_trossamfund
    lov_folkekirkens_oekonomi -->|hjemmel_for| tilsyn_provstiudvalgene
    bek_provstiudvalgenes_og_budgetudvalgenes_virksomhed -->|hjemmel_for| tilsyn_provstiudvalgene
    lov_bestyrelse_og_brug_af_folkekirkens_kirker -->|hjemmel_for| tilsyn_biskopperne
    lov_folkekirkens_oekonomi -->|hjemmel_for| bek_provstiudvalgenes_og_budgetudvalgenes_virksomhed
    lov_ansaettelse_i_stillinger_i_folkekirken -->|hjemmel_for| bek_provstiudvalgenes_og_budgetudvalgenes_virksomhed
    lov_ansaettelse_i_stillinger_i_folkekirken -->|hjemmel_for| bek_klageadgang_ansaettelse_praester_provster
    min_sundhed_og_kirke -->|ressortansvar| naevn_abortnaevnet
    min_sundhed_og_kirke -->|ressortansvar| naevn_abortankenaevnet
    lov_sundhedsloven -->|hjemmel_for| naevn_abortnaevnet
    lov_sundhedsloven -->|hjemmel_for| naevn_abortankenaevnet
    naevn_abortankenaevnet -->|klageinstans| naevn_abortnaevnet
    min_sundhed_og_kirke -->|klageinstans| tilsyn_biskopperne
    sty_styrelsen_for_patientklager -->|klageinstans| org_udbetaling_danmark
    min_sundhed_og_kirke -->|ressortansvar| naevn_ankenaevnet_for_besoegsrestriktioner
    dom_domstolene -->|domstolsproevelse| naevn_ankenaevnet_for_patienterstatningen
    dom_domstolene -->|domstolsproevelse| sty_styrelsen_for_patientsikkerhed
    min_sundhed_og_kirke -->|udsteder| kilde_trossamfundsregistret
    lov_trossamfundsloven -->|hjemmel_for| kilde_trossamfundsregistret
    ombud_folketingets_ombudsmand -->|tilsyn| raad_menighedsraadene
    ombud_folketingets_ombudsmand -->|tilsyn| raad_kirkegaardsbestyrelser
    ombud_folketingets_ombudsmand -->|tilsyn| tilsyn_stiftsoevrighederne
    org_patienterstatningen -->|udsteder| kilde_patienterstatningen_afgoerelser
    min_sundhed_og_kirke -->|ressortansvar| bek_forretningsorden_abortnaevnet
    lov_sundhedsloven -->|hjemmel_for| bek_forretningsorden_abortnaevnet
    min_sundhed_og_kirke -->|ressortansvar| bek_forretningsorden_abortankenaevnet
    lov_sundhedsloven -->|hjemmel_for| bek_forretningsorden_abortankenaevnet
    naevn_abortankenaevnet -.->|udsteder| kilde_stpk_abortankenaevnet_resumeer
    min_sundhed_og_kirke -->|ressortansvar| lov_digital_sundhed_danmark
    min_sundhed_og_kirke -->|ressortansvar| org_det_forberedende_digital_sundhed_danmark
    lov_digital_sundhed_danmark -->|hjemmel_for| org_det_forberedende_digital_sundhed_danmark
    lov_bestyrelse_og_brug_af_folkekirkens_kirker -->|hjemmel_for| raad_kirkegaardsbestyrelser
    sty_styrelsen_for_patientklager -->|klageinstans| org_veterancentret
    min_sundhed_og_kirke -->|ressortansvar| lov_komiteloven
    min_sundhed_og_kirke -->|ressortansvar| naevn_national_videnskabsetisk_komite
    lov_komiteloven -->|hjemmel_for| naevn_regionale_videnskabsetiske_komiteer
    lov_komiteloven -->|hjemmel_for| naevn_national_videnskabsetisk_komite
    naevn_national_videnskabsetisk_komite -->|klageinstans| naevn_regionale_videnskabsetiske_komiteer
    min_sundhed_og_kirke -->|klageinstans| naevn_national_videnskabsetisk_komite
    min_sundhed_og_kirke -->|ressortansvar| lov_det_etiske_raad
    min_sundhed_og_kirke -->|ressortansvar| raad_det_etiske_raad
    lov_det_etiske_raad -.->|hjemmel_for| raad_det_etiske_raad
    sty_sundhedsstyrelsen -->|tilsyn| org_dansk_dekommissionering
    min_sundhed_og_kirke -->|ressortansvar| lov_videnskabsetik_medicinsk_udstyr
    min_sundhed_og_kirke -->|ressortansvar| lov_epidemiloven
    min_sundhed_og_kirke -->|ressortansvar| bek_forretningsorden_medicintilskudsnaevnet
    min_sundhed_og_kirke -->|ressortansvar| bek_forretningsorden_epidemikommissionen
    min_sundhed_og_kirke -->|ressortansvar| bek_mellemkirkeligt_arbejde
    min_sundhed_og_kirke -->|ressortansvar| bek_folkekirkens_uddannelses_og_videnscenter
    min_sundhed_og_kirke -->|ressortansvar| bek_folkekirkens_enhed_for_middelalderkirker
    min_sundhed_og_kirke -->|ressortansvar| naevn_videnskabsetiske_medicinske_komiteer
    lov_videnskabsetik_medicinsk_udstyr -->|hjemmel_for| naevn_videnskabsetiske_medicinske_komiteer
    naevn_national_videnskabsetisk_komite -->|klageinstans| naevn_videnskabsetiske_medicinske_komiteer
    min_sundhed_og_kirke -->|ressortansvar| naevn_medicintilskudsnaevnet
    lov_sundhedsloven -->|hjemmel_for| naevn_medicintilskudsnaevnet
    lov_sundhedsloven -->|hjemmel_for| bek_forretningsorden_medicintilskudsnaevnet
    min_sundhed_og_kirke -->|ressortansvar| raad_epidemikommissionen
    lov_epidemiloven -->|hjemmel_for| raad_epidemikommissionen
    lov_epidemiloven -->|hjemmel_for| bek_forretningsorden_epidemikommissionen
    lov_epidemiloven -->|hjemmel_for| naevn_ankenaevnet_for_besoegsrestriktioner
    min_sundhed_og_kirke -->|ressortansvar| raad_stiftsraadene
    lov_folkekirkens_oekonomi -->|hjemmel_for| raad_stiftsraadene
    min_sundhed_og_kirke -->|ressortansvar| raad_det_mellemkirkelige_raad
    lov_folkekirkens_oekonomi -->|hjemmel_for| bek_mellemkirkeligt_arbejde
    bek_mellemkirkeligt_arbejde -->|hjemmel_for| raad_det_mellemkirkelige_raad
    min_sundhed_og_kirke -->|ressortansvar| org_folkekirkens_uddannelses_og_videnscenter
    bek_folkekirkens_uddannelses_og_videnscenter -->|hjemmel_for| org_folkekirkens_uddannelses_og_videnscenter
    min_sundhed_og_kirke -->|ressortansvar| org_folkekirkens_enhed_for_middelalderkirker
    bek_folkekirkens_enhed_for_middelalderkirker -->|hjemmel_for| org_folkekirkens_enhed_for_middelalderkirker
    lov_folkekirkens_kirkebygninger_og_kirkegaarde -->|hjemmel_for| bek_folkekirkens_enhed_for_middelalderkirker
    min_sundhed_og_kirke -->|ressortansvar| org_folkekirkens_kirkemusikskoler
    naevn_medicintilskudsnaevnet -->|udsteder| kilde_medicintilskudsnaevnet_referater
    raad_epidemikommissionen -->|udsteder| kilde_epidemikommissionens_indstillinger
    lov_folkekirkens_oekonomi -->|hjemmel_for| bek_folkekirkens_enhed_for_middelalderkirker
    lov_folkekirkens_oekonomi -->|hjemmel_for| bek_folkekirkens_uddannelses_og_videnscenter
    lov_bestyrelse_og_brug_af_folkekirkens_kirker -->|hjemmel_for| bek_folkekirkens_enhed_for_middelalderkirker
    lov_ansaettelse_i_stillinger_i_folkekirken -->|hjemmel_for| bek_folkekirkens_uddannelses_og_videnscenter
    bek_forretningsorden_medicintilskudsnaevnet -->|hjemmel_for| naevn_medicintilskudsnaevnet
    bek_forretningsorden_epidemikommissionen -.->|hjemmel_for| raad_epidemikommissionen
    sty_ankestyrelsen -->|klageinstans| sty_sundhedsstyrelsen
    dom_domstolene -->|domstolsproevelse| sty_sundhedsstyrelsen
    tilsyn_biskopperne -->|klageinstans| org_nationalmuseet
    lov_folkekirkens_kirkebygninger_og_kirkegaarde -->|hjemmel_for| org_nationalmuseet
    min_sundhed_og_kirke -->|udsteder| kilde_kirkeministeriets_afgoerelser
    min_sundhed_og_kirke -->|klageinstans| tilsyn_stiftsoevrighederne
    min_sundhed_og_kirke -->|ressortansvar| bek_tilbagemelding_helbredsmaessige_fund_forskning
    lov_databeskyttelsesloven -->|hjemmel_for| bek_tilbagemelding_helbredsmaessige_fund_forskning
    lov_sundhedsloven -->|hjemmel_for| bek_tilbagemelding_helbredsmaessige_fund_forskning
    min_sundhed_og_kirke -->|klageinstans| sty_laegemiddelstyrelsen
    sty_sundhedsstyrelsen -->|udsteder| vejl_abort_og_fosterreduktion
    vejl_abort_og_fosterreduktion -->|henviser_til| lov_sundhedsloven
    sty_sundhedsstyrelsen -->|udsteder| vejl_gratis_vaccination
    sty_styrelsen_for_patientsikkerhed -->|udsteder| vejl_registrering_af_behandlingssteder
    vejl_registrering_af_behandlingssteder -->|henviser_til| lov_sundhedsloven
    sty_styrelsen_for_patientsikkerhed -->|udsteder| vejl_tavshedspligt_over_for_paaroerende
    vejl_tavshedspligt_over_for_paaroerende -->|henviser_til| lov_sundhedsloven
    naevn_abortnaevnet -->|udsteder| kilde_stpk_abortnaevnet_resumeer
    lov_sundhedsloven -->|hjemmel_for| vejl_tavshedspligt_over_for_paaroerende
    lov_sundhedsloven -->|hjemmel_for| vejl_abort_og_fosterreduktion
    lov_komiteloven -->|hjemmel_for| bek_tilbagemelding_helbredsmaessige_fund_forskning
    lov_videnskabsetik_medicinsk_udstyr -->|hjemmel_for| bek_tilbagemelding_helbredsmaessige_fund_forskning
    min_sundhed_og_kirke -->|ressortansvar| bek_folkekirkens_kirkebygninger_og_kirkegaarde
    lov_folkekirkens_kirkebygninger_og_kirkegaarde -->|hjemmel_for| bek_folkekirkens_kirkebygninger_og_kirkegaarde
    tilsyn_provstiudvalgene -->|klageinstans| raad_menighedsraadene
    lov_digital_sundhed_danmark -->|hjemmel_for| org_digital_sundhed_danmark
    lov_sundhedsloven -->|hjemmel_for| naevn_praksisklagenaevnet
    min_sundhed_og_kirke -->|klageinstans| org_digital_sundhed_danmark
    min_sundhed_og_kirke -->|ressortansvar| org_digital_sundhed_danmark
    min_sundhed_og_kirke -->|tilsyn| org_digital_sundhed_danmark
    sty_laegemiddelstyrelsen -.->|tilsyn| region_alle
    sty_laegemiddelstyrelsen -.->|tilsyn| sty_styrelsen_for_samfundssikkerhed
```

[← Overblik](oversigt.md)
