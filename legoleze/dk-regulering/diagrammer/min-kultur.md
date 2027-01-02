# Kulturministeriet

> Genereret af `scripts/build.py` fra `registry.yaml` (dato 2026-10-28). Redigér ikke i hånden.
> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. Grå stiplede bokse = nedlagt/omdøbt/ophævet.

Noder: 75 · kanter: 119

```mermaid
flowchart LR
    classDef ministerium fill:#1f3a5f,stroke:#0d1b2a,color:#fff
    classDef instans fill:#d7e3f4,stroke:#1f3a5f,color:#0d1b2a
    classDef klage fill:#f6dcc2,stroke:#8a4b08,color:#3b1f00
    classDef retsakt fill:#e6f2e6,stroke:#2e6b2e,color:#103010
    classDef eu fill:#fff3b0,stroke:#7a6a00,color:#333
    classDef kilde fill:#eee,stroke:#666,color:#222
    classDef nedlagt fill:#fff,stroke:#999,color:#999,stroke-dasharray:4 3
    min_kultur["Kulturministeriet"]:::ministerium
    org_anti_doping_danmark["Anti Doping Danmark"]:::instans
    tilsyn_biskopperne["Biskopperne"]:::instans
    org_dr["DR"]:::instans
    raad_dansk_sprognaevn["Dansk Sprognævn"]:::instans
    raad_dansk_tegnsprogsraad["Dansk Tegnsprogsråd"]:::instans
    org_regionale_tv2_virksomheder["De regionale TV 2-virksomheder"]:::instans
    org_det_danske_filminstitut["Det Danske Filminstitut"]:::instans
    org_det_kgl_bibliotek["Det Kgl. Bibliotek"]:::instans
    raad_det_saerlige_bygningssyn["Det Særlige Bygningssyn"]:::instans
    raad_folkeoplysningsudvalg["Folkeoplysningsudvalg (kommunale)"]:::instans
    kommune_alle["Kommunerne (98 kommunalbestyrelser)"]:::instans
    raad_medieraadet_boern_unge["Medierådet for Børn og Unge"]:::instans
    org_nationalmuseet["Nationalmuseet"]:::instans
    region_alle["Regionerne (4 regionsråd)"]:::instans
    org_rigsarkivet["Rigsarkivet"]:::instans
    sty_slots_og_kulturstyrelsen["Slots- og Kulturstyrelsen"]:::instans
    fond_statens_kunstfond["Statens Kunstfond"]:::instans
    raad_stednavneudvalget["Stednavneudvalget"]:::instans
    org_tv2_danmark["TV 2/DANMARK A/S"]:::instans
    org_team_danmark["Team Danmark"]:::instans
    kilde_autoriserede_stednavne["Autoriserede stednavne i Danmark (Stednavneudvalgets liste)"]:::kilde
    kilde_biblioteksafgiftsnaevnets_kendelser["Biblioteksafgiftsnævnets kendelser (kum.dk)"]:::kilde
    kilde_dfi_stoettetildelinger["Det Danske Filminstituts støttetildelinger"]:::kilde
    kilde_kulturarvskortet["Kulturarvskortet (fredede bygninger, fund og fortidsminder)"]:::kilde
    kilde_kulturvaerdiudvalgets_aarsberetninger["Kulturværdiudvalgets årsberetninger og statistik"]:::kilde
    kilde_medienaevnets_aarsrapporter["Medienævnets årsrapporter med oversigt over tildelte tilskud (slks.dk)"]:::kilde
    kilde_medieraadets_filmvurderinger["Medierådets filmdatabase (aldersvurderinger af film)"]:::kilde
    kilde_ophavsretslicensnaevnets_kendelser["Ophavsretslicensnævnets kendelser (slks.dk og kum.dk)"]:::kilde
    kilde_radio_og_tv_naevnets_afgoerelser["Radio- og tv-nævnets afgørelser og udtalelser (slks.dk)"]:::kilde
    kilde_retskrivningsordbogen["Retskrivningsordbogen"]:::kilde
    kilde_rigsarkivet_bevaringsbestemmelser["Rigsarkivets oversigt over bestemmelser om bevaring og kassation af statslige myndigheders arkivalier"]:::kilde
    kilde_slks_fredningsafgoerelser["Slots- og Kulturstyrelsens og Kulturministeriets afgørelser i fredningssager (publiceret på slks.dk)"]:::kilde
    kilde_statens_kunstfonds_tildelinger["Statens Kunstfonds tildelinger (kunst.dk)"]:::kilde
    org_statsanerkendte_museer["Statsanerkendte museer (arkæologisk ansvar ved anlægsarbejde)"]:::kilde
    naevn_biblioteksafgiftsnaevnet["Biblioteksafgiftsnævnet"]:::klage
    naevn_europa_naevnet["Europa-Nævnet (Nævnet for Fremme af Debat og Oplysning om Europa)"]:::klage
    naevn_kulturvaerdiudvalget["Kulturværdiudvalget"]:::klage
    naevn_medienaevnet["Medienævnet"]:::klage
    naevn_miljoe_og_foedevareklagenaevnet["Miljø- og Fødevareklagenævnet"]:::klage
    naevn_museumsnaevnet["Museumsnævnet"]:::klage
    naevn_ophavsretslicensnaevnet["Ophavsretslicensnævnet"]:::klage
    naevn_pressenaevnet["Pressenævnet"]:::klage
    naevn_radio_og_tv_naevnet["Radio- og tv-nævnet"]:::klage
    naevn_sydslesvigudvalget["Sydslesvigudvalget"]:::klage
    naevn_tipsungdomsnaevnet["Tipsungdomsnævnet"]:::klage
    kilde_fbb["FBB – Fredede og Bevaringsværdige Bygninger (register, inkl. SAVE-registreringer) (nedlagt)"]:::nedlagt
    sty_kulturarvsstyrelsen["Kulturarvsstyrelsen (nedlagt)"]:::nedlagt
    sty_kulturstyrelsen["Kulturstyrelsen (nedlagt)"]:::nedlagt
    lov_arkivloven["Arkivloven (bekendtgørelse af arkivloven)"]:::retsakt
    lov_dansk_sprognaevn["Bekendtgørelse af lov om Dansk Sprognævn"]:::retsakt
    lov_filmloven["Bekendtgørelse af lov om film (filmloven)"]:::retsakt
    lov_radio_og_fjernsynsloven["Bekendtgørelse af lov om radio- og fjernsynsvirksomhed m.v."]:::retsakt
    bek_dansk_sprognaevns_virksomhed["Bekendtgørelse om Dansk Sprognævns virksomhed og sammensætning (BEK nr. 1059 af 22/09/2024)"]:::retsakt
    bek_medieraadet_boern_unge["Bekendtgørelse om Medierådet for Børn og Unge og aldersvurdering af audiovisuelt indhold (BEK nr. 978 af 18/06/2020)"]:::retsakt
    bek_br18["Bekendtgørelse om bygningsreglement 2018 (BR18)"]:::retsakt
    bek_slks_henlaeggelse["Bekendtgørelse om henlæggelse af kulturministerens opgaver efter bygningsfredningsloven til Slots- og Kulturstyrelsen (BEK nr. 1566 af 09/12/2024)"]:::retsakt
    bek_bygningsfredning_arbejder["Bekendtgørelse om visse typer af bygningsarbejder vedrørende fredede bygninger, der ikke kræver forudgående tilladelse (Underretningsbekendtgørelsen) (BEK nr. 1565 af 09/12/2024)"]:::retsakt
    lov_folkeoplysningsloven["Folkeoplysningsloven"]:::retsakt
    vejl_lokalplaner_og_kulturarv["Lokalplaner og kulturarv – en guide (Slots- og Kulturstyrelsen)"]:::retsakt
    lov_statens_kunstfonds_virksomhed["Lov om Statens Kunstfonds virksomhed"]:::retsakt
    lov_sydslesvigloven["Lov om Sydslesvigudvalget og visse tilskudsordninger for det danske mindretal i Sydslesvig (Sydslesvigloven)"]:::retsakt
    lov_bygningsfredningsloven["Lov om bygningsfredning og bevaring af bygninger og bymiljøer"]:::retsakt
    lov_dansk_retskrivning["Lov om dansk retskrivning (retskrivningsloven, lov nr. 332 af 14/05/1997)"]:::retsakt
    lov_eliteidraetsloven["Lov om eliteidræt (eliteidrætsloven)"]:::retsakt
    lov_folkekirkens_kirkebygninger_og_kirkegaarde["Lov om folkekirkens kirkebygninger og kirkegårde"]:::retsakt
    lov_integritet_i_idraetten["Lov om fremme af integritet i idrætten"]:::retsakt
    lov_mediestoetteloven["Lov om mediestøtte"]:::retsakt
    lov_ophavsretsloven["Lov om ophavsret m.v. (ophavsretsloven)"]:::retsakt
    lov_planloven["Lov om planlægning (planloven)"]:::retsakt
    lov_pligtafleveringsloven["Lov om pligtaflevering af offentliggjort materiale (pligtafleveringsloven)"]:::retsakt
    lov_sikring_af_kulturvaerdier["Lov om sikring af kulturværdier i Danmark og om supplerende bestemmelser til forordning om indførsel og import af kulturgenstande"]:::retsakt
    lov_kulturbidragsloven["Lov om visse medietjenesteudbyderes bidrag til fremme af dansk kultur (kulturbidragsloven)"]:::retsakt
    lov_museumsloven["Museumsloven"]:::retsakt
    vejl_save["SAVE – Kortlægning og registrering af bymiljøers og bygningers bevaringsværdi (Naturstyrelsen 1997; revideret af Kulturarvsstyrelsen 2011)"]:::retsakt
    min_kultur -->|delegation| sty_slots_og_kulturstyrelsen
    kilde_slks_fredningsafgoerelser -->|henviser_til| lov_bygningsfredningsloven
    lov_bygningsfredningsloven -->|henviser_til| lov_planloven
    vejl_lokalplaner_og_kulturarv -->|henviser_til| lov_bygningsfredningsloven
    vejl_lokalplaner_og_kulturarv -->|henviser_til| lov_planloven
    vejl_save -.->|henviser_til| lov_bygningsfredningsloven
    lov_bygningsfredningsloven -->|hjemmel_for| bek_bygningsfredning_arbejder
    lov_bygningsfredningsloven -->|hjemmel_for| bek_slks_henlaeggelse
    lov_bygningsfredningsloven -->|hjemmel_for| kommune_alle
    lov_bygningsfredningsloven -->|hjemmel_for| raad_det_saerlige_bygningssyn
    lov_museumsloven -->|hjemmel_for| kommune_alle
    lov_museumsloven -->|hjemmel_for| naevn_miljoe_og_foedevareklagenaevnet
    lov_museumsloven -->|hjemmel_for| org_statsanerkendte_museer
    min_kultur -->|klageinstans| sty_slots_og_kulturstyrelsen
    sty_slots_og_kulturstyrelsen -->|klageinstans| org_statsanerkendte_museer
    min_kultur -->|ressortansvar| lov_bygningsfredningsloven
    min_kultur -->|ressortansvar| lov_museumsloven
    min_kultur -->|ressortansvar| lov_ophavsretsloven
    min_kultur -->|ressortansvar| raad_det_saerlige_bygningssyn
    min_kultur -->|ressortansvar| sty_kulturarvsstyrelsen
    min_kultur -->|ressortansvar| sty_kulturstyrelsen
    min_kultur -->|ressortansvar| sty_slots_og_kulturstyrelsen
    min_kultur -->|udsteder| bek_slks_henlaeggelse
    sty_slots_og_kulturstyrelsen -->|udsteder| kilde_fbb
    sty_slots_og_kulturstyrelsen -->|udsteder| kilde_slks_fredningsafgoerelser
    sty_slots_og_kulturstyrelsen -->|udsteder| vejl_lokalplaner_og_kulturarv
    min_kultur -->|ressortansvar| lov_radio_og_fjernsynsloven
    min_kultur -->|ressortansvar| lov_kulturbidragsloven
    min_kultur -->|ressortansvar| naevn_radio_og_tv_naevnet
    lov_radio_og_fjernsynsloven -->|hjemmel_for| naevn_radio_og_tv_naevnet
    lov_kulturbidragsloven -->|hjemmel_for| naevn_radio_og_tv_naevnet
    lov_kulturbidragsloven -->|hjemmel_for| sty_slots_og_kulturstyrelsen
    naevn_radio_og_tv_naevnet -->|klageinstans| sty_slots_og_kulturstyrelsen
    min_kultur -->|ressortansvar| naevn_ophavsretslicensnaevnet
    lov_ophavsretsloven -->|hjemmel_for| naevn_ophavsretslicensnaevnet
    min_kultur -->|ressortansvar| naevn_biblioteksafgiftsnaevnet
    min_kultur -->|ressortansvar| lov_dansk_sprognaevn
    min_kultur -->|ressortansvar| raad_dansk_sprognaevn
    lov_dansk_sprognaevn -->|hjemmel_for| raad_dansk_sprognaevn
    lov_dansk_sprognaevn -->|hjemmel_for| bek_dansk_sprognaevns_virksomhed
    raad_dansk_sprognaevn -->|udsteder| kilde_retskrivningsordbogen
    naevn_miljoe_og_foedevareklagenaevnet -->|klageinstans| min_kultur
    min_kultur -->|ressortansvar| naevn_tipsungdomsnaevnet
    min_kultur -->|ressortansvar| bek_medieraadet_boern_unge
    min_kultur -->|ressortansvar| lov_filmloven
    lov_filmloven -->|hjemmel_for| bek_medieraadet_boern_unge
    lov_dansk_retskrivning -->|hjemmel_for| raad_dansk_sprognaevn
    naevn_ophavsretslicensnaevnet -->|udsteder| kilde_ophavsretslicensnaevnets_kendelser
    naevn_radio_og_tv_naevnet -->|udsteder| kilde_radio_og_tv_naevnets_afgoerelser
    naevn_biblioteksafgiftsnaevnet -->|klageinstans| sty_slots_og_kulturstyrelsen
    sty_kulturarvsstyrelsen -->|udsteder| vejl_save
    sty_slots_og_kulturstyrelsen -->|udsteder| vejl_save
    lov_dansk_retskrivning -->|hjemmel_for| kilde_retskrivningsordbogen
    min_kultur -->|ressortansvar| naevn_museumsnaevnet
    lov_museumsloven -->|hjemmel_for| naevn_museumsnaevnet
    min_kultur -->|ressortansvar| lov_folkeoplysningsloven
    lov_folkeoplysningsloven -->|hjemmel_for| raad_folkeoplysningsudvalg
    min_kultur -->|ressortansvar| lov_arkivloven
    min_kultur -->|ressortansvar| org_rigsarkivet
    lov_arkivloven -->|hjemmel_for| org_rigsarkivet
    min_kultur -->|klageinstans| org_rigsarkivet
    org_rigsarkivet -->|tilsyn| kommune_alle
    org_rigsarkivet -->|tilsyn| region_alle
    org_rigsarkivet -->|udsteder| kilde_rigsarkivet_bevaringsbestemmelser
    min_kultur -->|ressortansvar| lov_mediestoetteloven
    min_kultur -->|ressortansvar| naevn_medienaevnet
    lov_mediestoetteloven -->|hjemmel_for| naevn_medienaevnet
    naevn_medienaevnet -->|udsteder| kilde_medienaevnets_aarsrapporter
    min_kultur -->|ressortansvar| raad_medieraadet_boern_unge
    lov_filmloven -->|hjemmel_for| raad_medieraadet_boern_unge
    bek_medieraadet_boern_unge -->|hjemmel_for| raad_medieraadet_boern_unge
    min_kultur -->|klageinstans| raad_medieraadet_boern_unge
    raad_medieraadet_boern_unge -->|udsteder| kilde_medieraadets_filmvurderinger
    min_kultur -->|ressortansvar| org_det_danske_filminstitut
    lov_filmloven -->|hjemmel_for| org_det_danske_filminstitut
    min_kultur -->|klageinstans| org_det_danske_filminstitut
    org_det_danske_filminstitut -->|udsteder| kilde_dfi_stoettetildelinger
    min_kultur -->|ressortansvar| lov_sikring_af_kulturvaerdier
    min_kultur -->|ressortansvar| naevn_kulturvaerdiudvalget
    lov_sikring_af_kulturvaerdier -->|hjemmel_for| naevn_kulturvaerdiudvalget
    naevn_kulturvaerdiudvalget -->|udsteder| kilde_kulturvaerdiudvalgets_aarsberetninger
    min_kultur -->|ressortansvar| lov_statens_kunstfonds_virksomhed
    min_kultur -->|ressortansvar| fond_statens_kunstfond
    lov_statens_kunstfonds_virksomhed -->|hjemmel_for| fond_statens_kunstfond
    fond_statens_kunstfond -->|udsteder| kilde_statens_kunstfonds_tildelinger
    min_kultur -->|ressortansvar| raad_stednavneudvalget
    raad_stednavneudvalget -->|udsteder| kilde_autoriserede_stednavne
    min_kultur -->|ressortansvar| org_dr
    lov_radio_og_fjernsynsloven -->|hjemmel_for| org_dr
    naevn_pressenaevnet -->|klageinstans| org_dr
    min_kultur -->|ressortansvar| org_nationalmuseet
    lov_museumsloven -->|hjemmel_for| org_nationalmuseet
    min_kultur -->|ressortansvar| raad_dansk_tegnsprogsraad
    lov_dansk_sprognaevn -->|hjemmel_for| raad_dansk_tegnsprogsraad
    naevn_biblioteksafgiftsnaevnet -->|udsteder| kilde_biblioteksafgiftsnaevnets_kendelser
    min_kultur -->|ressortansvar| lov_integritet_i_idraetten
    min_kultur -->|ressortansvar| org_anti_doping_danmark
    lov_integritet_i_idraetten -->|hjemmel_for| org_anti_doping_danmark
    min_kultur -->|ressortansvar| lov_pligtafleveringsloven
    min_kultur -->|ressortansvar| org_det_kgl_bibliotek
    min_kultur -->|ressortansvar| lov_eliteidraetsloven
    min_kultur -->|ressortansvar| org_team_danmark
    lov_eliteidraetsloven -->|hjemmel_for| org_team_danmark
    min_kultur -->|ressortansvar| lov_sydslesvigloven
    min_kultur -->|ressortansvar| naevn_sydslesvigudvalget
    lov_sydslesvigloven -->|hjemmel_for| naevn_sydslesvigudvalget
    min_kultur -->|ressortansvar| naevn_europa_naevnet
    lov_folkeoplysningsloven -->|hjemmel_for| naevn_europa_naevnet
    bek_br18 -->|henviser_til| lov_bygningsfredningsloven
    tilsyn_biskopperne -->|klageinstans| org_nationalmuseet
    lov_folkekirkens_kirkebygninger_og_kirkegaarde -->|hjemmel_for| org_nationalmuseet
    sty_slots_og_kulturstyrelsen -->|udsteder| kilde_kulturarvskortet
    kilde_fbb -->|henviser_til| kilde_kulturarvskortet
    naevn_pressenaevnet -->|klageinstans| org_tv2_danmark
    naevn_pressenaevnet -->|klageinstans| org_regionale_tv2_virksomheder
    lov_radio_og_fjernsynsloven -->|hjemmel_for| org_tv2_danmark
    lov_radio_og_fjernsynsloven -->|hjemmel_for| org_regionale_tv2_virksomheder
    min_kultur -->|ressortansvar| org_tv2_danmark
    min_kultur -->|ressortansvar| org_regionale_tv2_virksomheder
```

[← Overblik](oversigt.md)
