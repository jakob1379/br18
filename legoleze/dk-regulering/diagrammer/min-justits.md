# Justitsministeriet

> Genereret af `scripts/build.py` fra `registry.yaml` (dato 2026-10-28). Redigér ikke i hånden.
> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. Grå stiplede bokse = nedlagt/omdøbt/ophævet.

Noder: 204 · kanter: 320

```mermaid
flowchart LR
    classDef ministerium fill:#1f3a5f,stroke:#0d1b2a,color:#fff
    classDef instans fill:#d7e3f4,stroke:#1f3a5f,color:#0d1b2a
    classDef klage fill:#f6dcc2,stroke:#8a4b08,color:#3b1f00
    classDef retsakt fill:#e6f2e6,stroke:#2e6b2e,color:#103010
    classDef eu fill:#fff3b0,stroke:#7a6a00,color:#333
    classDef kilde fill:#eee,stroke:#666,color:#222
    classDef nedlagt fill:#fff,stroke:#999,color:#999,stroke-dasharray:4 3
    min_justits["Justitsministeriet"]:::ministerium
    eu_reg_2016_679["Databeskyttelsesforordningen, forordning (EU) 2016/679 (GDPR)"]:::eu
    eu_dir_2005_36["Europa-Parlamentets og Rådets direktiv 2005/36/EF af 7. september 2005 om anerkendelse af erhvervsmæssige kvalifikationer"]:::eu
    eu_dir_2016_680["Retshåndhævelsesdirektivet, direktiv (EU) 2016/680"]:::eu
    eu_dir_2012_18["Seveso III-direktivet (direktiv 2012/18/EU om kontrol med risikoen for større uheld med farlige stoffer)"]:::eu
    raad_advokatraadet["Advokatrådet"]:::instans
    sty_ankestyrelsen["Ankestyrelsen"]:::instans
    sty_beredskabsstyrelsen["Beredskabsstyrelsen"]:::instans
    tilsyn_bevismiddeltilsynet["Bevismiddeltilsynet (Det Uafhængige Tilsyn med Bevismidler)"]:::instans
    sty_civilstyrelsen["Civilstyrelsen"]:::instans
    org_dr["DR"]:::instans
    sty_danmarks_faengsler["Danmarks Fængsler (Styrelsen for Danmarks Fængsler)"]:::instans
    raad_dataraadet["Datarådet"]:::instans
    tilsyn_datatilsynet["Datatilsynet"]:::instans
    org_regionale_tv2_virksomheder["De regionale TV 2-virksomheder"]:::instans
    sty_politiklagemyndigheden["Den Uafhængige Politiklagemyndighed (Politiklagemyndigheden)"]:::instans
    raad_det_dyreetiske_raad["Det Dyreetiske Råd"]:::instans
    raad_groenlandske_kriminalpraeventive_raad["Det Grønlandske Kriminalpræventive Råd (PiSiu)"]:::instans
    raad_kriminalpraeventive_raad["Det Kriminalpræventive Råd (DKR)"]:::instans
    raad_det_veterinaere_sundhedsraad["Det Veterinære Sundhedsråd"]:::instans
    raad_dommerraadet_i_groenland["Dommerrådet (Grønland)"]:::instans
    raad_dommerudnaevnelsesraadet["Dommerudnævnelsesrådet"]:::instans
    raad_dommerudnaevnelsesraadet_for_faeroeerne["Dommerudnævnelsesrådet for Færøerne"]:::instans
    sty_domstolsstyrelsen["Domstolsstyrelsen"]:::instans
    sty_erhvervsstyrelsen["Erhvervsstyrelsen"]:::instans
    sty_familieretshuset["Familieretshuset"]:::instans
    sty_forsvarets_efterretningstjeneste["Forsvarets Efterretningstjeneste (FE)"]:::instans
    raad_grundlisteudvalg["Grundlisteudvalg (kommunale)"]:::instans
    sty_gaeldsstyrelsen["Gældsstyrelsen"]:::instans
    kommune_alle["Kommunerne (98 kommunalbestyrelser)"]:::instans
    raad_konkursraadet["Konkursrådet"]:::instans
    sty_politiets_efterretningstjeneste["Politiets Efterretningstjeneste (PET)"]:::instans
    raad_politiklageraadet["Politiklagerådet"]:::instans
    sty_politikredsene["Politikredsene (politidirektørerne)"]:::instans
    raad_retslaegeraadet["Retslægerådet"]:::instans
    raad_retsplejeraadet["Retsplejerådet"]:::instans
    sty_rigsadvokaten["Rigsadvokaten"]:::instans
    sty_rigsombudsmanden_i_groenland["Rigsombudsmanden i Grønland"]:::instans
    sty_rigsombudsmanden_paa_faeroeerne["Rigsombudsmanden på Færøerne"]:::instans
    sty_rigspolitiet["Rigspolitiet"]:::instans
    raad_groenlands_retsvaesen["Rådet for Grønlands Retsvæsen"]:::instans
    raad_offerfonden["Rådet for Offerfonden"]:::instans
    sty_statsadvokaterne["Statsadvokaterne"]:::instans
    raad_straffelovraadet["Straffelovrådet"]:::instans
    raad_strafferetsplejeudvalget["Strafferetsplejeudvalget"]:::instans
    org_tv2_danmark["TV 2/DANMARK A/S"]:::instans
    tilsyn_efterretningstjenesterne["Tilsynet med Efterretningstjenesterne (TET)"]:::instans
    raad_tilsynsraadet_indsattes_beskaeftigelse["Tilsynsrådet vedrørende beskæftigelse af indsatte"]:::instans
    tilsyn_udvalget_vedroerende_efterretningstjenesterne["Udvalget vedrørende Efterretningstjenesterne"]:::instans
    org_certificerende_organer_energimaerkning["Akkrediterede certificerende organer for energimærkningsfirmaer"]:::kilde
    kilde_vidensbasen["Anklagemyndighedens Vidensbase"]:::kilde
    kilde_datatilsynet_afgoerelser["Datatilsynets afgørelser (datatilsynet.dk/afgoerelser)"]:::kilde
    kilde_datatilsynet_vejledninger["Datatilsynets vejledninger og regler (datatilsynet.dk/regler-og-vejledning)"]:::kilde
    org_advokatsamfundet["Det Danske Advokatsamfund"]:::kilde
    kilde_det_veterinaere_sundhedsraads_sagsarkiv["Det Veterinære Sundhedsråds sagsarkiv og årsberetninger"]:::kilde
    kilde_domsdatabasen["Domsdatabasen"]:::kilde
    kilde_eurlex["EUR-Lex"]:::kilde
    kilde_eurlex_nim["EUR-Lex: nationale gennemførelsesforanstaltninger (NIM) for direktiver"]:::kilde
    kilde_erstatningsnaevnet_konkrete_afgoerelser["Erstatningsnævnets konkrete afgørelser (resuméer)"]:::kilde
    kilde_fob_database["Folketingets Ombudsmands udtalelser"]:::kilde
    kilde_folketingstidende["Folketingstidende og ft.dk-samlinger (lovforslag, bemærkninger, betænkninger, svar)"]:::kilde
    kilde_groenlandsk_lovregister["Grønlandsk Lovregister"]:::kilde
    kilde_hoeringsportalen["Høringsportalen"]:::kilde
    kilde_indsamlingsnaevnets_afgoerelser["Indsamlingsnævnets afgørelser (Civilstyrelsens hjemmeside)"]:::kilde
    kilde_lovguiden["Lovguiden (lovguiden.dk)"]:::kilde
    kilde_lovtidende["Lovtidende"]:::kilde
    org_massemedier["Massemedier omfattet af medieansvarsloven"]:::kilde
    org_miljoemaerkning_danmark["Miljømærkning Danmark"]:::kilde
    kilde_politiklagemyndigheden_afgoerelser["Politiklagemyndighedens afgørelser (referater af udvalgte sager)"]:::kilde
    kilde_politiklagemyndigheden_udgivelser["Politiklagemyndighedens årsberetninger og årsrapporter"]:::kilde
    kilde_pressenaevnet_kendelser["Pressenævnets kendelser"]:::kilde
    kilde_retsforskrifter_paa_groenlandsk["Retsforskrifter på grønlandsk (rigsombudsmanden.gl)"]:::kilde
    kilde_retsinformation["Retsinformation"]:::kilde
    kilde_rigsadvokatmeddelelsen["Rigsadvokatmeddelelsen (samlingen, afsnit for afsnit)"]:::kilde
    kilde_statstidende["Statstidende"]:::kilde
    kilde_tet_redegoerelser["TET's årlige redegørelser om PET og FE"]:::kilde
    kilde_tinglysningssystemet["Tinglysningssystemet: tingbogen, bilbogen, andelsboligbogen og personbogen (tinglysning.dk)"]:::kilde
    kilde_ugeskrift_for_retsvaesen["Ugeskrift for Retsvæsen (UfR, Karnov Group)"]:::kilde
    kilde_at_dk["at.dk (Arbejdstilsynets hjemmeside)"]:::kilde
    kilde_danish_law_mcp["danish-law-mcp (Ansvar Systems): samlet kopi af Retsinformations Lovtidende A"]:::kilde
    naevn_advokatnaevnet["Advokatnævnet"]:::klage
    naevn_bibeskaeftigelsesnaevnet["Bibeskæftigelsesnævnet"]:::klage
    dom_byretterne["Byretterne"]:::klage
    dom_den_saerlige_klageret["Den Særlige Klageret"]:::klage
    naevn_erstatningsnaevnet_groenland["Det Grønlandske Nævn vedrørende Erstatning fra Staten til Ofre for Forbrydelser"]:::klage
    dom_domstolene["Domstolene (byret, landsret, Højesteret)"]:::klage
    naevn_erstatningsnaevnet["Erstatningsnævnet"]:::klage
    ombud_forbrugerombudsmanden["Forbrugerombudsmanden"]:::klage
    dom_groenlands_landsret["Grønlands Landsret"]:::klage
    dom_hoejesteret["Højesteret"]:::klage
    naevn_indsamlingsnaevnet["Indsamlingsnævnet"]:::klage
    naevn_kursusudvalget_advokatuddannelsen["Justitsministeriets Kursusudvalg for advokatuddannelsen"]:::klage
    dom_kredsretterne_i_groenland["Kredsretterne i Grønland"]:::klage
    dom_landsretterne["Landsretterne (Østre og Vestre Landsret)"]:::klage
    naevn_ligebehandlingsnaevnet["Ligebehandlingsnævnet"]:::klage
    naevn_miljoemaerkenaevnet["Miljømærkenævnet"]:::klage
    naevn_pressenaevnet["Pressenævnet"]:::klage
    naevn_procesbevillingsnaevnet["Procesbevillingsnævnet"]:::klage
    dom_retten_i_groenland["Retten i Grønland"]:::klage
    dom_retten_paa_faeroeerne["Retten på Færøerne"]:::klage
    dom_rigsretten["Rigsretten"]:::klage
    dom_soe_og_handelsretten["Sø- og Handelsretten"]:::klage
    dom_tinglysningsretten["Tinglysningsretten"]:::klage
    naevn_udlaendingenaevnet["Udlændingenævnet"]:::klage
    naevn_ungdomskriminalitetsnaevnet["Ungdomskriminalitetsnævnet"]:::klage
    min_social["Socialministeriet"]:::ministerium
    eu_dir_2010_31["Direktiv 2010/31/EU om bygningers energimæssige ydeevne (EPBD, som ændret ved 2018/844) (ophævet)"]:::nedlagt
    eu_dir_2012_27["Europa-Parlamentets og Rådets direktiv 2012/27/EU af 25. oktober 2012 om energieffektivitet (EED) (ophævet)"]:::nedlagt
    kilde_ministerialtidende["Ministerialtidende (nedlagt)"]:::nedlagt
    sty_sikkerhedsstyrelsen["Sikkerhedsstyrelsen (nedlagt)"]:::nedlagt
    sty_statens_brandinspektion["Statens Brandinspektion (nedlagt)"]:::nedlagt
    lov_arbejdsmiljoeloven["Arbejdsmiljøloven"]:::retsakt
    lov_arveloven["Arveloven"]:::retsakt
    bek_offererstatning_groenland["Bekendtgørelse af anordning om ikrafttræden for Grønland af lov om erstatning fra staten til ofre for forbrydelser"]:::retsakt
    lov_medieansvarsloven["Bekendtgørelse af medieansvarsloven"]:::retsakt
    bek_faderskab_groenland["Bekendtgørelse for Grønland om Rigsombudsmandens behandling af sager om faderskab og medmoderskab (BEK nr. 318 af 27/03/2024)"]:::retsakt
    bek_adoption_groenland["Bekendtgørelse for Grønland om adoption (BEK nr. 555 af 25/03/2021)"]:::retsakt
    bek_advokatnaevnets_virksomhed["Bekendtgørelse om Advokatnævnets virksomhed ved behandling af klager over advokater m.v."]:::retsakt
    bek_domsdatabasen["Bekendtgørelse om Domsdatabasen"]:::retsakt
    bek_erstatningsnaevnets_behandling_af_ansoegninger["Bekendtgørelse om Erstatningsnævnets behandling af ansøgninger om erstatning fra staten til ofre for forbrydelser"]:::retsakt
    bek_tinglysningssystemet_adgang["Bekendtgørelse om adgang til tinglysningssystemet og om tinglysningsmåden"]:::retsakt
    bek_personoplysninger_forsvarets_internationale_virke["Bekendtgørelse om behandling af personoplysninger i forbindelse med Forsvarets internationale operative virke (BEK nr. 594 af 29/05/2018)"]:::retsakt
    bek_tilstandsrapporter["Bekendtgørelse om beskikkelse af bygningssagkyndige og udarbejdelse af tilstandsrapporter som led i huseftersynsordningen (BEK nr. 1587 af 10/11/2020)"]:::retsakt
    bek_personoplysninger_politisamarbejde_eu_schengen["Bekendtgørelse om beskyttelse af personoplysninger i forbindelse med politisamarbejde og retligt samarbejde i kriminalsager inden for Den Europæiske Union og Schengen-samarbejdet (BEK nr. 1287 af 25/11/2010)"]:::retsakt
    bek_miljoemaerke["Bekendtgørelse om det europæiske og det nordiske miljømærke"]:::retsakt
    bek_elinstallationsrapporter["Bekendtgørelse om elinstallationsrapporter som led i huseftersynsordningen (BEK nr. 626 af 02/06/2017)"]:::retsakt
    bek_energimaerkning["Bekendtgørelse om energimærkning af bygninger (energimærkningsbekendtgørelsen)"]:::retsakt
    bek_bibeskaeftigelsesnaevnet_forretningsorden["Bekendtgørelse om forretningsorden for Bibeskæftigelsesnævnet"]:::retsakt
    bek_dataraadet_forretningsorden["Bekendtgørelse om forretningsorden for Datarådet (BEK nr. 454 af 01/01/2019)"]:::retsakt
    bek_dommerudnaevnelsesraadets_forretningsorden["Bekendtgørelse om forretningsorden for Dommerudnævnelsesrådet"]:::retsakt
    bek_forretningsorden_erstatningsnaevnet["Bekendtgørelse om forretningsorden for Erstatningsnævnet"]:::retsakt
    bek_pressenaevn_forretningsorden["Bekendtgørelse om forretningsorden for Pressenævnet (BEK nr. 86 af 09/02/1998)"]:::retsakt
    bek_retslaegeraadets_forretningsorden["Bekendtgørelse om forretningsorden for Retslægerådet"]:::retsakt
    bek_statstidende_2014["Bekendtgørelse om forskellige forhold vedrørende Statstidende (BEK nr. 349 af 04/04/2014)"]:::retsakt
    bek_personoplysninger_opbevaring_her_i_landet["Bekendtgørelse om hel eller delvis opbevaring her i landet af personoplysninger, der behandles i nærmere bestemte it-systemer, og som føres for den offentlige forvaltning (BEK nr. 291 af 20/03/2025)"]:::retsakt
    bek_sikkerhedsstyrelsen_henlaeggelse["Bekendtgørelse om henlæggelse af beføjelser til Sikkerhedsstyrelsen"]:::retsakt
    bek_drikkevand_byggevarer["Bekendtgørelse om markedsføring og salg af byggevarer i kontakt med drikkevand (GDV-ordningen)"]:::retsakt
    bek_advokatuddannelsen["Bekendtgørelse om obligatorisk grunduddannelse som betingelse for at få beskikkelse som advokat (BEK nr. 1473 af 12/12/2007)"]:::retsakt
    bek_pengeinstitutters_kreditoplysninger["Bekendtgørelse om pengeinstitutters videregivelse af kreditoplysninger (BEK nr. 531 af 15/06/2000)"]:::retsakt
    bek_tinglysningssystemet_tekniske_krav["Bekendtgørelse om tekniske krav og forskrifter for tinglysningssystemet"]:::retsakt
    bek_tilbagemelding_helbredsmaessige_fund_forskning["Bekendtgørelse om tilbagemelding om væsentlige helbredsmæssige fund fra anmeldelsespligtige sundhedsvidenskabelige og sundhedsdatavidenskabelige forskningsprojekter, kliniske afprøvninger af medicinsk udstyr, undersøgelse af ydeevne af medicinsk udstyr til in vitro-diagnostik samt visse registerforskningsprojekter (BEK nr. 736 af 24/05/2022)"]:::retsakt
    bek_lag["Bekendtgørelse om tilskud til lokale aktionsgrupper – lokalt styret udvikling (LEADER) (BEK nr. 948 af 2025)"]:::retsakt
    bek_tvangsbehandling_herstedvester["Bekendtgørelse om tvangsbehandling af visse indsatte i Anstalten ved Herstedvester (tvangsbehandlingsbekendtgørelsen)"]:::retsakt
    bek_ungekriminalforsorgens_reaktioner["Bekendtgørelse om ungekriminalforsorgens reaktioner ved overtrædelse af Ungdomskriminalitetsnævnets afgørelse"]:::retsakt
    bek_ungekriminalforsorgens_tilsyn["Bekendtgørelse om ungekriminalforsorgens tilsyn med barnets eller den unges efterlevelse af Ungdomskriminalitetsnævnets afgørelse"]:::retsakt
    bek_vagtvirksomhed["Bekendtgørelse om vagtvirksomhed (BEK nr. 1408 af 2017)"]:::retsakt
    bek_videregivelse_personoplysninger_forskning["Bekendtgørelse om videregivelse af personoplysninger omfattet af databeskyttelseslovens § 10, stk. 1 og 2 (BEK nr. 1509 af 18/12/2019)"]:::retsakt
    bek_vaaben_og_ammunition["Bekendtgørelse om våben og ammunition mv. (BEK nr. 2531 af 2021)"]:::retsakt
    lov_beredskabsloven["Beredskabsloven"]:::retsakt
    cirk_retsinformation_afgoerelser["Cirkulære om indlæggelse af afgørelser i Retsinformation"]:::retsakt
    cirk_retsinformation_pligtaflevering["Cirkulære om ministeriernes pligtaflevering til Retsinformation"]:::retsakt
    lov_databeskyttelsesloven["Databeskyttelsesloven"]:::retsakt
    lov_fe_loven["FE-loven (bekendtgørelse af lov om Forsvarets Efterretningstjeneste)"]:::retsakt
    vejl_fob_myndighedsguiden["Folketingets Ombudsmands Myndighedsguide"]:::retsakt
    lov_forvaltningsloven["Forvaltningsloven"]:::retsakt
    lov_302_2026_arbejdsmiljoe_faengsel["Lov nr. 302 af 24. februar 2026 om ændring af lov om arbejdsmiljø og lov om udstationering af lønmodtagere m.v. (Asbestprøver, fængselsstraf til ledelsen, forhøjelse af bøder)"]:::retsakt
    lov_340_2025_arbejdsmiljoe_boeder["Lov nr. 340 af 3. april 2025 om ændring af lov om arbejdsmiljø (Entreprenørstop på byggepladser og forhøjelse af bødeniveau)"]:::retsakt
    lov_domstolsstyrelsesloven["Lov om Domstolsstyrelsen"]:::retsakt
    lov_offerfonden["Lov om Offerfonden"]:::retsakt
    lov_pet_loven["Lov om Politiets Efterretningstjeneste (PET-loven)"]:::retsakt
    lov_statstidendeloven["Lov om Statstidende (statstidendeloven)"]:::retsakt
    lov_udvalget_vedroerende_efterretningstjenesterne["Lov om Udvalget vedrørende Efterretningstjenesterne"]:::retsakt
    lov_miljoeoplysningsloven["Lov om aktindsigt i miljøoplysninger (miljøoplysningsloven)"]:::retsakt
    lov_huseftersyn_autorisation["Lov om autorisation af virksomheder på huseftersynsområdet (LOV nr. 1273 af 15/12/2026)"]:::retsakt
    lov_ungdomskriminalitetsloven["Lov om bekæmpelse af ungdomskriminalitet"]:::retsakt
    lov_dyrevelfaerdsloven["Lov om dyrevelfærd (dyrevelfærdsloven)"]:::retsakt
    lov_dyrlaegeloven["Lov om dyrlæger"]:::retsakt
    lov_offererstatningsloven["Lov om erstatning fra staten til ofre for forbrydelser (offererstatningsloven)"]:::retsakt
    lov_folketingsvalg_groenland["Lov om folketingsvalg i Grønland"]:::retsakt
    lov_fondsloven["Lov om fonde og visse foreninger (fondsloven)"]:::retsakt
    lov_forbrugeraftaleloven["Lov om forbrugeraftaler (forbrugeraftaleloven)"]:::retsakt
    lov_forbrugerbeskyttelse_fast_ejendom["Lov om forbrugerbeskyttelse ved erhvervelse af fast ejendom m.v. (huseftersynsordningens lov)"]:::retsakt
    lov_fremtidsfuldmagtsloven["Lov om fremtidsfuldmagter"]:::retsakt
    lov_straffuldbyrdelsesloven["Lov om fuldbyrdelse af straf m.v. (straffuldbyrdelsesloven)"]:::retsakt
    lov_indsamlingsloven["Lov om indsamling m.v."]:::retsakt
    lov_jagtloven["Lov om jagt og vildtforvaltning (jagt- og vildtforvaltningsloven)"]:::retsakt
    lov_koebeloven["Lov om køb (købeloven)"]:::retsakt
    lov_markedsfoeringsloven["Lov om markedsføring (markedsføringsloven)"]:::retsakt
    lov_offentlighedsloven["Lov om offentlighed i forvaltningen (offentlighedsloven)"]:::retsakt
    lov_politiloven["Lov om politiets virksomhed (politiloven)"]:::retsakt
    lov_retslaegeraadet["Lov om retslægerådet"]:::retsakt
    lov_retssikkerhedsloven_tvangsindgreb["Lov om retssikkerhed ved forvaltningens anvendelse af tvangsindgreb og oplysningspligter"]:::retsakt
    lov_rigsretsloven["Lov om rigsretten (rigsretsloven)"]:::retsakt
    lov_doedsboskifteloven["Lov om skifte af dødsboer (dødsboskifteloven)"]:::retsakt
    lov_tinglysningsloven["Lov om tinglysning (tinglysningsloven)"]:::retsakt
    lov_lovtidendeloven["Lov om udgivelsen af en Lovtidende (lovtidendeloven)"]:::retsakt
    lov_vagtvirksomhed["Lov om vagtvirksomhed"]:::retsakt
    lov_vaabenloven["Lov om våben og eksplosivstoffer m.v. (våbenloven)"]:::retsakt
    lov_militaer_retsplejelov["Militær retsplejelov"]:::retsakt
    lov_retshaandhaevelsesloven["Retshåndhævelsesloven (lov om retshåndhævende myndigheders behandling af personoplysninger)"]:::retsakt
    lov_retsplejeloven_for_faeroeerne["Retsplejelov for Færøerne"]:::retsakt
    lov_retsplejeloven_for_groenland["Retsplejelov for Grønland"]:::retsakt
    lov_retsplejeloven["Retsplejeloven"]:::retsakt
    cirk_rigsadvokatmeddelelsen_arbejdsmiljoe["Rigsadvokatmeddelelsen, afsnittet om arbejdsmiljø"]:::retsakt
    bek_risiko["Risikobekendtgørelsen (bekendtgørelse om kontrol med risikoen for større uheld med farlige stoffer)"]:::retsakt
    lov_straffeloven["Straffeloven"]:::retsakt
    lov_tv_overvaagningsloven["Tv-overvågningsloven"]:::retsakt
    vejl_administrative_forskrifter["Vejledning om administrative forskrifter (Justitsministeriet)"]:::retsakt
    vejl_forvaltningsloven["Vejledning om forvaltningsloven (Justitsministeriet)"]:::retsakt
    vejl_offentlighedsloven["Vejledning om lov om offentlighed i forvaltningen (Justitsministeriet)"]:::retsakt
    vejl_lovkvalitet["Vejledning om lovkvalitet (Justitsministeriet)"]:::retsakt
    vejl_personoplysninger_rocker_bandeindsats["Vejledning om offentlige myndigheders udveksling af personoplysninger som led i den koordinerede myndighedsindsats over for organiseret og alvorlig kriminalitet, herunder særligt rocker- og bandekriminalitet (VEJ nr. 9607 af 29/06/2017)"]:::retsakt
    lov_voldgiftsloven["Voldgiftsloven (lov om voldgift)"]:::retsakt
    lov_vaergemaalsloven["Værgemålsloven"]:::retsakt
    bek_domsdatabasen -->|henviser_til| kilde_domsdatabasen
    cirk_retsinformation_afgoerelser -->|henviser_til| kilde_retsinformation
    cirk_rigsadvokatmeddelelsen_arbejdsmiljoe -->|henviser_til| lov_arbejdsmiljoeloven
    kilde_eurlex_nim -->|henviser_til| kilde_retsinformation
    kilde_fob_database -->|henviser_til| lov_forvaltningsloven
    kilde_fob_database -->|henviser_til| lov_offentlighedsloven
    kilde_lovguiden -.->|henviser_til| kilde_retsinformation
    kilde_lovtidende -->|henviser_til| kilde_retsinformation
    kilde_retsinformation -->|henviser_til| kilde_eurlex
    kilde_retsinformation -->|henviser_til| kilde_folketingstidende
    kilde_ugeskrift_for_retsvaesen -.->|henviser_til| kilde_domsdatabasen
    lov_miljoeoplysningsloven -->|henviser_til| lov_forvaltningsloven
    lov_miljoeoplysningsloven -->|henviser_til| lov_offentlighedsloven
    naevn_procesbevillingsnaevnet -->|henviser_til| dom_hoejesteret
    vejl_administrative_forskrifter -->|henviser_til| kilde_lovtidende
    vejl_administrative_forskrifter -->|henviser_til| kilde_retsinformation
    vejl_administrative_forskrifter -->|henviser_til| lov_lovtidendeloven
    vejl_fob_myndighedsguiden -->|henviser_til| lov_forvaltningsloven
    vejl_fob_myndighedsguiden -->|henviser_til| lov_offentlighedsloven
    vejl_forvaltningsloven -->|henviser_til| lov_forvaltningsloven
    vejl_lovkvalitet -->|henviser_til| vejl_administrative_forskrifter
    vejl_offentlighedsloven -->|henviser_til| lov_offentlighedsloven
    lov_domstolsstyrelsesloven -->|hjemmel_for| bek_domsdatabasen
    lov_domstolsstyrelsesloven -->|hjemmel_for| kilde_domsdatabasen
    lov_domstolsstyrelsesloven -->|hjemmel_for| sty_domstolsstyrelsen
    lov_lovtidendeloven -->|hjemmel_for| kilde_lovtidende
    lov_retsplejeloven -->|hjemmel_for| dom_byretterne
    lov_retsplejeloven -->|hjemmel_for| dom_domstolene
    lov_retsplejeloven -->|hjemmel_for| dom_hoejesteret
    lov_retsplejeloven -->|hjemmel_for| dom_landsretterne
    lov_retsplejeloven -->|hjemmel_for| naevn_procesbevillingsnaevnet
    lov_retsplejeloven -->|hjemmel_for| sty_rigsadvokaten
    min_justits -->|ressortansvar| bek_domsdatabasen
    min_justits -->|ressortansvar| lov_domstolsstyrelsesloven
    min_justits -->|ressortansvar| lov_forvaltningsloven
    min_justits -->|ressortansvar| lov_lovtidendeloven
    min_justits -->|ressortansvar| lov_offentlighedsloven
    min_justits -->|ressortansvar| lov_retsplejeloven
    min_justits -->|ressortansvar| lov_retssikkerhedsloven_tvangsindgreb
    min_justits -->|ressortansvar| sty_civilstyrelsen
    min_justits -->|ressortansvar| sty_domstolsstyrelsen
    min_justits -->|ressortansvar| sty_rigsadvokaten
    dom_byretterne -.->|udsteder| kilde_domsdatabasen
    dom_hoejesteret -.->|udsteder| kilde_domsdatabasen
    dom_landsretterne -.->|udsteder| kilde_domsdatabasen
    min_justits -->|udsteder| cirk_retsinformation_afgoerelser
    min_justits -->|udsteder| vejl_administrative_forskrifter
    min_justits -->|udsteder| vejl_forvaltningsloven
    min_justits -->|udsteder| vejl_lovkvalitet
    min_justits -->|udsteder| vejl_offentlighedsloven
    sty_civilstyrelsen -->|udsteder| kilde_lovtidende
    sty_civilstyrelsen -->|udsteder| kilde_retsinformation
    sty_civilstyrelsen -->|udsteder| kilde_statstidende
    sty_domstolsstyrelsen -->|udsteder| bek_domsdatabasen
    sty_domstolsstyrelsen -->|udsteder| kilde_domsdatabasen
    sty_rigsadvokaten -->|udsteder| cirk_rigsadvokatmeddelelsen_arbejdsmiljoe
    kilde_danish_law_mcp -->|henviser_til| kilde_retsinformation
    min_justits -->|ressortansvar| lov_dyrevelfaerdsloven
    lov_dyrlaegeloven -->|hjemmel_for| raad_det_veterinaere_sundhedsraad
    lov_dyrevelfaerdsloven -->|hjemmel_for| raad_det_dyreetiske_raad
    min_justits -->|ressortansvar| tilsyn_datatilsynet
    min_justits -->|ressortansvar| raad_dataraadet
    min_justits -->|ressortansvar| lov_databeskyttelsesloven
    min_justits -.->|ressortansvar| lov_retshaandhaevelsesloven
    min_justits -.->|ressortansvar| lov_tv_overvaagningsloven
    min_justits -.->|ressortansvar| bek_dataraadet_forretningsorden
    lov_databeskyttelsesloven -->|hjemmel_for| tilsyn_datatilsynet
    lov_databeskyttelsesloven -->|hjemmel_for| raad_dataraadet
    lov_databeskyttelsesloven -->|hjemmel_for| bek_dataraadet_forretningsorden
    lov_databeskyttelsesloven -->|hjemmel_for| sty_domstolsstyrelsen
    lov_retshaandhaevelsesloven -->|hjemmel_for| tilsyn_datatilsynet
    lov_retshaandhaevelsesloven -->|hjemmel_for| sty_domstolsstyrelsen
    lov_tv_overvaagningsloven -->|hjemmel_for| tilsyn_datatilsynet
    lov_databeskyttelsesloven -->|henviser_til| eu_reg_2016_679
    lov_retshaandhaevelsesloven -.->|implementerer_EU| eu_dir_2016_680
    sty_domstolsstyrelsen -->|tilsyn| dom_domstolene
    tilsyn_datatilsynet -->|udsteder| kilde_datatilsynet_afgoerelser
    tilsyn_datatilsynet -->|udsteder| kilde_datatilsynet_vejledninger
    min_justits -->|ressortansvar| sty_rigspolitiet
    min_justits -->|ressortansvar| sty_politikredsene
    min_justits -->|ressortansvar| sty_statsadvokaterne
    min_justits -->|ressortansvar| sty_politiklagemyndigheden
    min_justits -->|ressortansvar| sty_danmarks_faengsler
    min_justits -->|ressortansvar| naevn_erstatningsnaevnet
    min_justits -->|ressortansvar| naevn_ungdomskriminalitetsnaevnet
    min_justits -->|ressortansvar| lov_straffeloven
    min_justits -->|ressortansvar| lov_politiloven
    min_justits -->|ressortansvar| lov_straffuldbyrdelsesloven
    min_justits -.->|ressortansvar| lov_offererstatningsloven
    min_justits -->|ressortansvar| lov_ungdomskriminalitetsloven
    lov_retsplejeloven -->|hjemmel_for| sty_rigspolitiet
    lov_retsplejeloven -->|hjemmel_for| sty_politikredsene
    lov_retsplejeloven -->|hjemmel_for| sty_statsadvokaterne
    lov_retsplejeloven -->|hjemmel_for| sty_politiklagemyndigheden
    lov_straffuldbyrdelsesloven -->|hjemmel_for| sty_danmarks_faengsler
    lov_offererstatningsloven -->|hjemmel_for| naevn_erstatningsnaevnet
    lov_ungdomskriminalitetsloven -->|hjemmel_for| naevn_ungdomskriminalitetsnaevnet
    lov_offererstatningsloven -->|hjemmel_for| bek_erstatningsnaevnets_behandling_af_ansoegninger
    lov_offererstatningsloven -->|hjemmel_for| bek_forretningsorden_erstatningsnaevnet
    lov_ungdomskriminalitetsloven -->|hjemmel_for| bek_ungekriminalforsorgens_tilsyn
    lov_ungdomskriminalitetsloven -->|hjemmel_for| bek_ungekriminalforsorgens_reaktioner
    sty_rigspolitiet -->|klageinstans| sty_politikredsene
    sty_statsadvokaterne -->|klageinstans| sty_politikredsene
    sty_rigsadvokaten -->|klageinstans| sty_statsadvokaterne
    sty_ankestyrelsen -->|klageinstans| naevn_ungdomskriminalitetsnaevnet
    dom_byretterne -->|domstolsproevelse| sty_danmarks_faengsler
    sty_rigspolitiet -->|tilsyn| sty_politikredsene
    sty_statsadvokaterne -->|tilsyn| sty_politikredsene
    sty_rigsadvokaten -->|tilsyn| sty_statsadvokaterne
    sty_rigsadvokaten -->|udsteder| kilde_rigsadvokatmeddelelsen
    sty_rigsadvokaten -.->|udsteder| kilde_vidensbasen
    sty_politiklagemyndigheden -->|udsteder| kilde_politiklagemyndigheden_udgivelser
    naevn_ligebehandlingsnaevnet -->|udsteder| kilde_retsinformation
    lov_forvaltningsloven -->|hjemmel_for| bek_energimaerkning
    lov_forvaltningsloven -->|hjemmel_for| bek_lag
    lov_politiloven -->|hjemmel_for| bek_risiko
    min_justits -->|ressortansvar| lov_forbrugeraftaleloven
    min_justits -->|ressortansvar| lov_koebeloven
    lov_forbrugeraftaleloven -->|hjemmel_for| ombud_forbrugerombudsmanden
    lov_forbrugeraftaleloven -->|henviser_til| lov_markedsfoeringsloven
    min_justits -.->|ressortansvar| lov_vaergemaalsloven
    lov_vaergemaalsloven -->|hjemmel_for| sty_familieretshuset
    sty_civilstyrelsen -->|klageinstans| sty_familieretshuset
    min_justits -->|ressortansvar| lov_indsamlingsloven
    min_justits -.->|ressortansvar| lov_retslaegeraadet
    min_justits -.->|ressortansvar| bek_advokatnaevnets_virksomhed
    min_justits -->|ressortansvar| naevn_indsamlingsnaevnet
    lov_retsplejeloven -->|hjemmel_for| org_advokatsamfundet
    lov_retsplejeloven -->|hjemmel_for| raad_advokatraadet
    lov_retsplejeloven -->|hjemmel_for| naevn_advokatnaevnet
    bek_advokatnaevnets_virksomhed -.->|hjemmel_for| naevn_advokatnaevnet
    lov_retsplejeloven -->|hjemmel_for| dom_soe_og_handelsretten
    lov_retsplejeloven -->|hjemmel_for| dom_tinglysningsretten
    lov_retsplejeloven -->|hjemmel_for| raad_dommerudnaevnelsesraadet
    lov_retsplejeloven -->|hjemmel_for| dom_den_saerlige_klageret
    lov_retslaegeraadet -->|hjemmel_for| raad_retslaegeraadet
    lov_indsamlingsloven -->|hjemmel_for| naevn_indsamlingsnaevnet
    min_justits -->|ressortansvar| lov_medieansvarsloven
    min_justits -->|ressortansvar| naevn_pressenaevnet
    lov_medieansvarsloven -->|hjemmel_for| naevn_pressenaevnet
    lov_medieansvarsloven -->|hjemmel_for| bek_pressenaevn_forretningsorden
    naevn_pressenaevnet -->|udsteder| kilde_pressenaevnet_kendelser
    lov_forvaltningsloven -->|hjemmel_for| bek_drikkevand_byggevarer
    lov_offentlighedsloven -->|hjemmel_for| bek_drikkevand_byggevarer
    lov_offentlighedsloven -->|hjemmel_for| bek_lag
    lov_offentlighedsloven -->|hjemmel_for| vejl_offentlighedsloven
    lov_retsplejeloven -->|hjemmel_for| bek_advokatnaevnets_virksomhed
    min_justits -.->|ressortansvar| tilsyn_bevismiddeltilsynet
    lov_retsplejeloven -->|hjemmel_for| tilsyn_bevismiddeltilsynet
    min_justits -->|klageinstans| sty_rigsadvokaten
    cirk_rigsadvokatmeddelelsen_arbejdsmiljoe -->|henviser_til| lov_340_2025_arbejdsmiljoe_boeder
    cirk_rigsadvokatmeddelelsen_arbejdsmiljoe -->|henviser_til| lov_302_2026_arbejdsmiljoe_faengsel
    min_justits -.->|ressortansvar| lov_forbrugerbeskyttelse_fast_ejendom
    lov_huseftersyn_autorisation -->|henviser_til| lov_forbrugerbeskyttelse_fast_ejendom
    lov_forbrugerbeskyttelse_fast_ejendom -->|hjemmel_for| bek_tilstandsrapporter
    lov_forbrugerbeskyttelse_fast_ejendom -->|hjemmel_for| bek_elinstallationsrapporter
    lov_beredskabsloven -->|hjemmel_for| sty_politikredsene
    bek_risiko -->|hjemmel_for| sty_politikredsene
    min_justits -->|ressortansvar| lov_statstidendeloven
    min_justits -->|ressortansvar| bek_statstidende_2014
    lov_statstidendeloven -->|hjemmel_for| bek_statstidende_2014
    bek_statstidende_2014 -->|hjemmel_for| kilde_statstidende
    sty_civilstyrelsen -->|udsteder| kilde_hoeringsportalen
    min_justits -.->|ressortansvar| lov_voldgiftsloven
    naevn_indsamlingsnaevnet -->|udsteder| kilde_indsamlingsnaevnets_afgoerelser
    dom_domstolene -->|domstolsproevelse| naevn_indsamlingsnaevnet
    min_justits -->|ressortansvar| lov_vaabenloven
    min_justits -.->|ressortansvar| lov_vagtvirksomhed
    min_justits -->|ressortansvar| bek_vaaben_og_ammunition
    min_justits -->|ressortansvar| bek_vagtvirksomhed
    lov_vaabenloven -->|hjemmel_for| bek_vaaben_og_ammunition
    lov_vagtvirksomhed -->|hjemmel_for| bek_vagtvirksomhed
    bek_vaaben_og_ammunition -->|hjemmel_for| sty_politikredsene
    bek_vagtvirksomhed -->|hjemmel_for| sty_politikredsene
    naevn_erstatningsnaevnet -->|udsteder| kilde_erstatningsnaevnet_konkrete_afgoerelser
    sty_politiklagemyndigheden -->|udsteder| kilde_politiklagemyndigheden_afgoerelser
    lov_vaabenloven -->|hjemmel_for| bek_risiko
    lov_jagtloven -->|hjemmel_for| bek_vaaben_og_ammunition
    bek_vagtvirksomhed -->|implementerer_EU| eu_dir_2005_36
    min_justits -->|ressortansvar| raad_det_veterinaere_sundhedsraad
    min_justits -->|ressortansvar| raad_retslaegeraadet
    lov_rigsretsloven -->|hjemmel_for| dom_rigsretten
    min_justits -.->|ressortansvar| lov_rigsretsloven
    min_justits -->|ressortansvar| naevn_bibeskaeftigelsesnaevnet
    lov_retsplejeloven -->|hjemmel_for| naevn_bibeskaeftigelsesnaevnet
    naevn_bibeskaeftigelsesnaevnet -->|udsteder| bek_bibeskaeftigelsesnaevnet_forretningsorden
    lov_retsplejeloven -.->|hjemmel_for| bek_bibeskaeftigelsesnaevnet_forretningsorden
    min_justits -.->|ressortansvar| bek_bibeskaeftigelsesnaevnet_forretningsorden
    min_justits -.->|ressortansvar| lov_retsplejeloven_for_groenland
    lov_retsplejeloven_for_groenland -->|hjemmel_for| dom_groenlands_landsret
    lov_retsplejeloven_for_groenland -->|hjemmel_for| dom_retten_i_groenland
    lov_retsplejeloven_for_groenland -->|hjemmel_for| dom_kredsretterne_i_groenland
    lov_retsplejeloven_for_groenland -->|hjemmel_for| raad_dommerraadet_i_groenland
    min_justits -.->|ressortansvar| lov_retsplejeloven_for_faeroeerne
    lov_retsplejeloven_for_faeroeerne -->|hjemmel_for| dom_retten_paa_faeroeerne
    lov_retsplejeloven_for_faeroeerne -->|hjemmel_for| raad_dommerudnaevnelsesraadet_for_faeroeerne
    min_justits -.->|ressortansvar| lov_tinglysningsloven
    lov_tinglysningsloven -->|hjemmel_for| dom_tinglysningsretten
    lov_tinglysningsloven -->|hjemmel_for| bek_tinglysningssystemet_adgang
    lov_tinglysningsloven -->|hjemmel_for| bek_tinglysningssystemet_tekniske_krav
    min_justits -.->|ressortansvar| bek_tinglysningssystemet_adgang
    min_justits -.->|ressortansvar| bek_tinglysningssystemet_tekniske_krav
    bek_tinglysningssystemet_adgang -->|hjemmel_for| kilde_tinglysningssystemet
    sty_domstolsstyrelsen -->|tilsyn| kilde_tinglysningssystemet
    naevn_procesbevillingsnaevnet -->|klageinstans| sty_civilstyrelsen
    min_justits -->|ressortansvar| raad_dommerudnaevnelsesraadet
    min_justits -->|ressortansvar| naevn_procesbevillingsnaevnet
    dom_soe_og_handelsretten -->|udsteder| kilde_domsdatabasen
    lov_militaer_retsplejelov -->|henviser_til| lov_retsplejeloven
    min_justits -->|ressortansvar| tilsyn_efterretningstjenesterne
    lov_fe_loven -->|hjemmel_for| tilsyn_efterretningstjenesterne
    tilsyn_efterretningstjenesterne -->|tilsyn| sty_forsvarets_efterretningstjeneste
    tilsyn_efterretningstjenesterne -->|udsteder| kilde_tet_redegoerelser
    lov_retsplejeloven -->|hjemmel_for| raad_grundlisteudvalg
    min_justits -.->|ressortansvar| lov_pet_loven
    min_justits -.->|ressortansvar| raad_politiklageraadet
    lov_retsplejeloven -->|hjemmel_for| raad_politiklageraadet
    min_justits -->|ressortansvar| lov_offerfonden
    min_justits -->|ressortansvar| raad_offerfonden
    lov_offerfonden -->|hjemmel_for| raad_offerfonden
    min_justits -->|ressortansvar| bek_advokatuddannelsen
    lov_retsplejeloven -->|hjemmel_for| bek_advokatuddannelsen
    min_justits -.->|ressortansvar| naevn_kursusudvalget_advokatuddannelsen
    bek_advokatuddannelsen -->|hjemmel_for| naevn_kursusudvalget_advokatuddannelsen
    min_justits -->|ressortansvar| bek_offererstatning_groenland
    min_justits -->|ressortansvar| naevn_erstatningsnaevnet_groenland
    bek_offererstatning_groenland -->|hjemmel_for| naevn_erstatningsnaevnet_groenland
    min_justits -->|ressortansvar| raad_retsplejeraadet
    min_justits -->|ressortansvar| raad_straffelovraadet
    min_justits -->|ressortansvar| raad_strafferetsplejeudvalget
    min_justits -->|ressortansvar| raad_konkursraadet
    min_justits -->|ressortansvar| raad_tilsynsraadet_indsattes_beskaeftigelse
    min_justits -->|ressortansvar| raad_kriminalpraeventive_raad
    min_justits -->|ressortansvar| raad_groenlands_retsvaesen
    lov_retsplejeloven_for_groenland -->|hjemmel_for| raad_groenlands_retsvaesen
    min_justits -->|ressortansvar| raad_groenlandske_kriminalpraeventive_raad
    lov_retsplejeloven_for_groenland -->|hjemmel_for| raad_groenlandske_kriminalpraeventive_raad
    lov_pet_loven -->|hjemmel_for| tilsyn_efterretningstjenesterne
    min_justits -->|ressortansvar| sty_politiets_efterretningstjeneste
    lov_pet_loven -->|hjemmel_for| sty_politiets_efterretningstjeneste
    tilsyn_efterretningstjenesterne -->|tilsyn| sty_politiets_efterretningstjeneste
    lov_retsplejeloven_for_faeroeerne -->|hjemmel_for| sty_rigsombudsmanden_paa_faeroeerne
    lov_retsplejeloven_for_groenland -->|hjemmel_for| sty_rigsombudsmanden_i_groenland
    lov_folketingsvalg_groenland -->|hjemmel_for| sty_rigsombudsmanden_i_groenland
    bek_adoption_groenland -->|hjemmel_for| sty_rigsombudsmanden_i_groenland
    bek_faderskab_groenland -->|hjemmel_for| sty_rigsombudsmanden_i_groenland
    naevn_procesbevillingsnaevnet -->|klageinstans| sty_rigsombudsmanden_paa_faeroeerne
    sty_ankestyrelsen -->|klageinstans| sty_rigsombudsmanden_i_groenland
    min_social -.->|klageinstans| sty_rigsombudsmanden_i_groenland
    sty_civilstyrelsen -->|klageinstans| sty_rigsombudsmanden_i_groenland
    min_justits -->|delegation| sty_rigsombudsmanden_i_groenland
    sty_rigsombudsmanden_i_groenland -->|udsteder| kilde_groenlandsk_lovregister
    sty_rigsombudsmanden_i_groenland -.->|udsteder| kilde_retsforskrifter_paa_groenlandsk
    min_justits -.->|ressortansvar| lov_udvalget_vedroerende_efterretningstjenesterne
    lov_udvalget_vedroerende_efterretningstjenesterne -->|hjemmel_for| tilsyn_udvalget_vedroerende_efterretningstjenesterne
    naevn_pressenaevnet -->|klageinstans| org_dr
    lov_forvaltningsloven -->|hjemmel_for| bek_miljoemaerke
    lov_forvaltningsloven -->|hjemmel_for| vejl_forvaltningsloven
    tilsyn_udvalget_vedroerende_efterretningstjenesterne -->|tilsyn| sty_politiets_efterretningstjeneste
    min_justits -.->|ressortansvar| sty_statens_brandinspektion
    sty_politikredsene -->|tilsyn| bek_risiko
    kilde_at_dk -->|henviser_til| kilde_retsinformation
    vejl_administrative_forskrifter -->|henviser_til| kilde_ministerialtidende
    min_justits -->|ressortansvar| lov_arveloven
    min_justits -->|ressortansvar| lov_doedsboskifteloven
    min_justits -->|ressortansvar| lov_fondsloven
    min_justits -->|ressortansvar| lov_fremtidsfuldmagtsloven
    lov_arveloven -->|henviser_til| lov_doedsboskifteloven
    lov_arveloven -->|hjemmel_for| sty_civilstyrelsen
    lov_doedsboskifteloven -->|hjemmel_for| sty_civilstyrelsen
    lov_doedsboskifteloven -->|hjemmel_for| dom_byretterne
    min_justits -->|delegation| sty_civilstyrelsen
    dom_byretterne -->|domstolsproevelse| sty_civilstyrelsen
    lov_fondsloven -.->|hjemmel_for| sty_civilstyrelsen
    lov_fremtidsfuldmagtsloven -->|hjemmel_for| sty_civilstyrelsen
    lov_retsplejeloven -.->|hjemmel_for| sty_civilstyrelsen
    raad_det_veterinaere_sundhedsraad -->|udsteder| kilde_det_veterinaere_sundhedsraads_sagsarkiv
    naevn_pressenaevnet -->|klageinstans| org_tv2_danmark
    naevn_pressenaevnet -->|klageinstans| org_regionale_tv2_virksomheder
    naevn_pressenaevnet -->|klageinstans| org_massemedier
    lov_medieansvarsloven -->|hjemmel_for| org_massemedier
    min_justits -.->|ressortansvar| bek_personoplysninger_opbevaring_her_i_landet
    lov_databeskyttelsesloven -->|hjemmel_for| bek_personoplysninger_opbevaring_her_i_landet
    lov_retshaandhaevelsesloven -->|hjemmel_for| bek_personoplysninger_opbevaring_her_i_landet
    lov_databeskyttelsesloven -->|hjemmel_for| bek_tilbagemelding_helbredsmaessige_fund_forskning
    min_justits -.->|ressortansvar| bek_videregivelse_personoplysninger_forskning
    lov_databeskyttelsesloven -->|hjemmel_for| bek_videregivelse_personoplysninger_forskning
    tilsyn_datatilsynet -.->|udsteder| bek_videregivelse_personoplysninger_forskning
    lov_databeskyttelsesloven -->|hjemmel_for| bek_personoplysninger_forsvarets_internationale_virke
    min_justits -.->|ressortansvar| bek_personoplysninger_politisamarbejde_eu_schengen
    lov_databeskyttelsesloven -.->|hjemmel_for| bek_personoplysninger_politisamarbejde_eu_schengen
    min_justits -.->|ressortansvar| bek_pengeinstitutters_kreditoplysninger
    lov_databeskyttelsesloven -.->|hjemmel_for| bek_pengeinstitutters_kreditoplysninger
    min_justits -.->|ressortansvar| vejl_personoplysninger_rocker_bandeindsats
    vejl_personoplysninger_rocker_bandeindsats -->|henviser_til| lov_retshaandhaevelsesloven
    lov_retslaegeraadet -->|hjemmel_for| bek_retslaegeraadets_forretningsorden
    bek_retslaegeraadets_forretningsorden -->|hjemmel_for| raad_retslaegeraadet
    lov_retsplejeloven -.->|hjemmel_for| bek_dommerudnaevnelsesraadets_forretningsorden
    bek_dommerudnaevnelsesraadets_forretningsorden -->|hjemmel_for| raad_dommerudnaevnelsesraadet
    sty_danmarks_faengsler -.->|klageinstans| sty_politikredsene
    sty_danmarks_faengsler -->|klageinstans| sty_gaeldsstyrelsen
    naevn_udlaendingenaevnet -->|klageinstans| sty_politikredsene
    lov_databeskyttelsesloven -.->|hjemmel_for| vejl_personoplysninger_rocker_bandeindsats
    lov_retshaandhaevelsesloven -->|hjemmel_for| vejl_personoplysninger_rocker_bandeindsats
    lov_forbrugerbeskyttelse_fast_ejendom -->|hjemmel_for| bek_sikkerhedsstyrelsen_henlaeggelse
    vejl_administrative_forskrifter -.->|henviser_til| cirk_retsinformation_pligtaflevering
    min_justits -.->|ressortansvar| bek_tvangsbehandling_herstedvester
    lov_straffuldbyrdelsesloven -.->|hjemmel_for| bek_tvangsbehandling_herstedvester
    min_justits -->|klageinstans| sty_danmarks_faengsler
    bek_energimaerkning -->|implementerer_EU| eu_dir_2010_31
    bek_risiko -->|implementerer_EU| eu_dir_2012_18
    bek_energimaerkning -->|implementerer_EU| eu_dir_2005_36
    bek_energimaerkning -->|implementerer_EU| eu_dir_2012_27
    bek_tilstandsrapporter -->|hjemmel_for| sty_sikkerhedsstyrelsen
    bek_miljoemaerke -->|hjemmel_for| org_miljoemaerkning_danmark
    bek_miljoemaerke -->|hjemmel_for| naevn_miljoemaerkenaevnet
    bek_risiko -->|hjemmel_for| sty_beredskabsstyrelsen
    bek_risiko -->|hjemmel_for| kommune_alle
    bek_sikkerhedsstyrelsen_henlaeggelse -->|hjemmel_for| sty_erhvervsstyrelsen
    bek_energimaerkning -->|hjemmel_for| org_certificerende_organer_energimaerkning
```

[← Overblik](oversigt.md)
