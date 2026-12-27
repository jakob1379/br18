export const meta = {
  name: 'legoleze-recall-audit-3',
  description: 'Two blind judges read the whole new preambles in the sampled unfetched amending acts; independent auditors try to refute the stale edges, check the sample control and review the code change',
  phases: [
    { title: 'Judge', detail: 'a Haiku judge per batch and a main-model judge per group of batches, blind to each other' },
    { title: 'Review', detail: 'one reviewer per measure reads the items the judges disagree on' },
    { title: 'Audit', detail: 'refute the stale edges, check the control of acts without a preamble change, review the code change' },
  ],
}
const R = args.repo
const S = args.dir
const common = files => `You are an independent judge in a measurement of a Danish legal-data catalog (repository ${R}). Another judge reads the same items; you never see their answers.

Read ${files.length > 1 ? 'these JSON batch files (each a list of items)' : 'this JSON batch file (a list of items)'} with the Read tool, completely:
${files.map(f => '- ' + f).join('\n')}

Judge every item from the Danish legal text inside the item. When that text is not enough, you may read the document files named in the item's \`fil\` fields (gzip-compressed XML, e.g. \`zcat PATH | sed 's/<[^>]*>/ /g' | tr -s ' \\n' ' ' | grep -o '.\\{300\\}SEARCHWORD.\\{600\\}'\`).

Rules: read-only. Write no file anywhere, run no git command, fetch nothing from the network. Do not read dk-regulering/katalog/kanter.jsonl, dk-regulering/registry.yaml or anything under dk-regulering/eval. Do not guess: when the text does not settle it, answer kan_ikke_afgoeres. Return exactly one verdict per item, the item's \`id\` copied character for character. \`begrundelse\` is one or two sentences in Danish and quotes the words that decide it.

`
const T = {
  m1: `MEASURE: do the catalog's complaint, supervision and court-review edges still name the right body after later amending acts?

Each item is one edge as the catalog's reader took it from an act in force, as the act was first issued: \`kanttype\` (klageinstans = the body that decisions under the act can be appealed to, or that hears complaints; tilsyn = the body that supervises compliance; domstolsproevelse = the court a decision can be brought before by a special route), \`instans_som_udstedt\` (the body, as the registry names it or as the original text named it), \`saetning_som_udstedt\` (the first sentence the edge rests on) and \`bestemmelser_som_udstedt\` (the full original text of the paragraphs the edge rests on).

\`aendringer\` are the change clauses in later amending acts, standing under this act, that name one of those paragraphs, name the body inside a quoted string, apply throughout the act ("Overalt i loven ..."), or replace or repeal a chapter. \`ny_tekst\` is the text a clause inserts. \`aendringsforskrifter\` lists the amending acts that were read, each with the text around its commencement clause (\`ikrafttraeden\`). Acts in \`aendringsforskrifter_uden_tekst\` could not be read; judge from the rest. When \`viser_alle_aendringer_under_dokumentet\` is true the item is a control: no clause matched those filters, and \`aendringer\` lists every change under the act instead, with the new text cut short.

Apply the changes in date order to the paragraphs, leave out a change that had not entered into force on 12 November 2026, and decide \`udfald\`:
- uaendret: after the changes, at least one of the edge's paragraphs still gives the same role to the same body under the same name. Rewording, renumbering and changes to other bodies or other parts do not matter.
- anden_instans: the role now lies with a body under another name: the name was replaced throughout the act, in the paragraph, or by a reworded paragraph. Give the new name exactly as the changed text has it in \`ny_instans\`. Use this also when the new name is only a new name for the same authority.
- ophaevet: the paragraph, or the part of it that gave the body the role, is repealed or reworded so that the body no longer has the role, and no shown change gives the role to another body.
- kan_ikke_afgoeres: the shown changes do not settle it (for example a chapter is replaced and its new text is not shown). Read the files in \`fil\` first.

List in \`aendret_ved\` the ids of the amending acts whose clauses caused an anden_instans or ophaevet verdict; leave it empty for uaendret.`,
  m1k: `MEASURE: do the catalog's complaint, supervision and court-review edges still name the right body after later amending acts?

Each item is one edge as the catalog's reader took it from an act in force, as the act was first issued: \`kanttype\` (klageinstans = the body that decisions under the act can be appealed to, or that hears complaints; tilsyn = the body that supervises compliance; domstolsproevelse = the court a decision can be brought before by a special route), \`instans_som_udstedt\` (the body, as the registry names it or as the original text named it), \`saetning_som_udstedt\` (the first sentence the edge rests on) and \`bestemmelser_som_udstedt\` (the full original text of the paragraphs the edge rests on).

\`aendringer\` are the change clauses in later amending acts, standing under this act, that name one of those paragraphs, name the body inside a quoted string, apply throughout the act ("Overalt i loven ..."), or replace or repeal a chapter. \`ny_tekst\` is the text a clause inserts. \`aendringsforskrifter\` lists the amending acts that were read, each with the text around its commencement clause (\`ikrafttraeden\`). Acts in \`aendringsforskrifter_uden_tekst\` could not be read; judge from the rest. When \`viser_alle_aendringer_under_dokumentet\` is true the item is a control: no clause matched those filters, and \`aendringer\` lists every change under the act instead, with the new text cut short.

Apply the changes in date order to the paragraphs, leave out a change that had not entered into force on 12 November 2026, and decide \`udfald\`:
- uaendret: after the changes, at least one of the edge's paragraphs still gives the same role to the same body under the same name. Rewording, renumbering and changes to other bodies or other parts do not matter.
- anden_instans: the role now lies with a body under another name: the name was replaced throughout the act, in the paragraph, or by a reworded paragraph. Give the new name exactly as the changed text has it in \`ny_instans\`. Use this also when the new name is only a new name for the same authority.
- ophaevet: the paragraph, or the part of it that gave the body the role, is repealed or reworded so that the body no longer has the role, and no shown change gives the role to another body.
- kan_ikke_afgoeres: the shown changes do not settle it (for example a chapter is replaced and its new text is not shown). Read the files in \`fil\` first.

List in \`aendret_ved\` the ids of the amending acts whose clauses caused an anden_instans or ophaevet verdict; leave it empty for uaendret.`,
  m3: `MEASURE: does the catalog still show the right legal basis and EU footnote for an act after a later amending act changed PART of the act's preamble (indledning) or of its title footnote?

Each item is one change clause (\`aendringens_ordlyd\`, with \`ny_tekst\` when the clause inserts new text) in an amending act, standing under the act in \`forskrift\`. The catalog's reader only follows clauses that replace a whole preamble or a whole title footnote; these clauses it did not read. \`som_udstedt\` is the act's preamble and title footnotes as first issued. \`katalog\` is what the catalog now says about the act: \`hjemmel_for\` = the laws the act is issued under, each with the provisions (\`bestemmelser\`) the preamble cites; \`implementerer_EU\` = the EU acts the act's title footnote says it implements (eu-dir-YEAR-NUMBER is a directive, eu-reg- a regulation, eu-dec- a decision). \`andre_aendringsforskrifter_kataloget_har_laest_ind\` lists amending acts the catalog did follow for this act; a later one of those may already carry this change.

Decide \`udfald\`:
- ikke_indledning_eller_titelfodnote: the clause changes something else (the introduction to a point in an annex, a footnote to a section or in an annex).
- ikke_traadt_i_kraft: the amending act's commencement (\`ikrafttraeden\`) shows this change was not in force on 12 November 2026.
- uden_betydning: the change does not alter WHICH laws and paragraphs the preamble cites or WHICH EU acts the footnote says the act implements. Examples: it only updates the number of the consolidated act of the same law, corrects a date, adds "som ændret ved", narrows "§ 5" to "§ 5, stk. 1-3" (same paragraph), or changes how an already listed EU act is described.
- katalog_rigtigt: the change does alter them, and \`katalog\` already shows the result.
- katalog_mangler: after the change the preamble cites a law or a paragraph, or the footnote says the act implements an EU act, that \`katalog\` does not show. List each in \`mangler\` (for example "§ 4 a i lta-2007-410's hjemmelslov", "direktiv 2009/28/EF").
- katalog_har_for_meget: after the change something \`katalog\` shows is no longer cited or implemented. List each in \`for_meget\`.
- baade_mangler_og_for_meget.
- kan_ikke_afgoeres.

Notes: "gennemfører" and "indeholder bestemmelser, der gennemfører" count as implements; an EU act named only as "som ændret ved" another, and the notification directives (2015/1535, 98/34), do not. For provisions compare paragraph numbers only. When \`som_udstedt\` says the act's text is not fetched, judge from the clause and \`katalog\` alone.`,
  m2: `MEASURE: does the catalog still show the right legal basis and EU footnote for an act after a later amending act changed PART of the act's preamble (indledning) or of its title footnote?

Each item is one change clause (\`aendringens_ordlyd\`, with \`ny_tekst\` when the clause inserts new text) in an amending act, standing under the act in \`forskrift\`. The catalog's reader only follows clauses that replace a whole preamble or a whole title footnote; these clauses it did not read. \`som_udstedt\` is the act's preamble and title footnotes as first issued. \`katalog\` is what the catalog now says about the act: \`hjemmel_for\` = the laws the act is issued under, each with the provisions (\`bestemmelser\`) the preamble cites; \`implementerer_EU\` = the EU acts the act's title footnote says it implements (eu-dir-YEAR-NUMBER is a directive, eu-reg- a regulation, eu-dec- a decision). \`andre_aendringsforskrifter_kataloget_har_laest_ind\` lists amending acts the catalog did follow for this act; a later one of those may already carry this change.

Decide \`udfald\`:
- ikke_indledning_eller_titelfodnote: the clause changes something else (the introduction to a point in an annex, a footnote to a section or in an annex).
- ikke_traadt_i_kraft: the amending act's commencement (\`ikrafttraeden\`) shows this change was not in force on 12 November 2026.
- uden_betydning: the change does not alter WHICH laws and paragraphs the preamble cites or WHICH EU acts the footnote says the act implements. Examples: it only updates the number of the consolidated act of the same law, corrects a date, adds "som ændret ved", narrows "§ 5" to "§ 5, stk. 1-3" (same paragraph), or changes how an already listed EU act is described.
- katalog_rigtigt: the change does alter them, and \`katalog\` already shows the result.
- katalog_mangler: after the change the preamble cites a law or a paragraph, or the footnote says the act implements an EU act, that \`katalog\` does not show. List each in \`mangler\` (for example "§ 4 a i lta-2007-410's hjemmelslov", "direktiv 2009/28/EF").
- katalog_har_for_meget: after the change something \`katalog\` shows is no longer cited or implemented. List each in \`for_meget\`.
- baade_mangler_og_for_meget.
- kan_ikke_afgoeres.

Notes: "gennemfører" and "indeholder bestemmelser, der gennemfører" count as implements; an EU act named only as "som ændret ved" another, and the notification directives (2015/1535, 98/34), do not. For provisions compare paragraph numbers only. When \`som_udstedt\` says the act's text is not fetched, judge from the clause and \`katalog\` alone.`,
  m4: `MEASURE: how many catalog edges still rest on a sentence of one of two known error kinds.

Each item is one sentence (\`saetning\`, in \`paragraf\` of \`dokument\`) from which the catalog's reader took an edge of \`kanttype\` from the body \`instans\` to the document.

For kanttype klageinstans the edge claims: decisions under this act can be appealed to \`instans\`, or \`instans\` hears complaints about them. Decide \`udfald\`:
- rigtig: the sentence itself gives or states that route to \`instans\`. A deadline, a condition or a limit on a route to \`instans\` stated as fact also counts, when the sentence shows the route exists.
- bemyndigelse: the sentence only lets a minister or an authority lay down rules about, or decide on, access to appeal (who can appeal, to whom, that decisions cannot be appealed). It opens no route itself. Trap: "Afgørelser truffet efter regler, som X kan fastsætte, kan indbringes for Y" is a real route (rigtig).
- andet_forkert: wrong for another reason. Name the kind in \`fejlklasse\` (for example: the body is where a complaint can NOT go; the body is the deciding authority, not the complaint body; a dispute between private parties; a transitional rule; a court).
- kan_ikke_afgoeres.

For kanttype tilsyn the edge claims: \`instans\` supervises or checks compliance with this act, or with the rules or the parties the act regulates. Decide \`udfald\`:
- rigtig.
- tilsyn_med_person: the supervision is of an individual person as such (a convicted or conditionally released person, an inmate, a person under conditions, a child or a patient in care), not of compliance with the act by those it regulates. Supervision of professionals, institutions or businesses is regulatory and is rigtig.
- andet_forkert: name the kind in \`fejlklasse\` (for example: the body is the one supervised; supervision under another act; a check that is part of handling an application or a payment; a private party's own control).
- kan_ikke_afgoeres.

\`kantens_saetninger_i_alt\` only tells how many sentences the edge rests on; ignore it when judging.`,
  m5: `MEASURE: body names that the reader could not match to a node.

Each item is a word or phrase (\`navn_som_laest\`, lower-cased, punctuation stripped) that stands, in sentences of acts in force, where the reader expects the name of a complaint body or a supervising authority, and that matches no node in the registry. \`eksempler\` are up to three such sentences. The registry's nodes are listed in ${S}/noder.tsv (tab-separated: node id, type, name; lines starting with ALIAS give an extra name and the node id it maps to). Grep that file; it is the only registry data you may read.

Decide \`udfald\`:
- alias: the phrase is itself a proper name (current, former, short, or spelled differently) of a body that HAS a node. Give \`node_id\`. Many nodes carry a former name in their name field ("tidligere ...").
- uden_node: the phrase is the proper name of one specific public authority, board, court or complaint body that has NO node. Give its full name in \`instans\`.
- kontekst: the phrase is a generic or shortened reference that points at a specific body only through the document's context ("ministeren", "nævnet", "styrelsen", "tilsynsmyndigheden", "den myndighed, der ..."). Give in \`instans\` the body it refers to when the examples show it, else leave it empty.
- ikke_instans: no body stands there: an ordinary word the reader cut out by mistake ("at", "der", "løbende"), a private party, a thing, a class of bodies in general.
- kan_ikke_afgoeres.`,
  m6a: `MEASURE: court-review routes the reader missed.

The edge type domstolsproevelse means: the act gives a SPECIAL route to a court for a decision made by an authority or a board. Special means at least one of: the act names a particular court; it sets a deadline for bringing the case; it gives a party the right to demand that the authority brings the case before the court; it puts a duty on the authority to bring it. Not covered: mention of the general access to the courts without any of those features; appeal from one court to another (anke, kære); a court's own procedure or jurisdiction rules between private litigants; criminal cases and fines; disputes between private parties, including decisions by private appraisers (skønsmænd), auditors, arbitrators or associations; a court appointing someone; enforcement by the bailiff's court; rules that only presuppose a case that is already before a court.

Each item is a sentence (\`saetning\`) in \`paragraf\` of an act in force, with the paragraph's text (\`paragraffens_tekst\`). The catalog has no court-review edge for this paragraph; \`dokumentet_har_domstolsproevelse_i\` lists the paragraphs of the same act where it has one.

Decide \`udfald\`:
- vej: this paragraph, through this sentence, gives such a special route for an authority's or a board's decision. Also when the sentence is the part that names the court or sets the deadline for a route opened in a neighbouring sentence of the same paragraph. Give \`domstol\` (as the text names it), \`instans\` (whose decision) and \`kendetegn\` (any of: bestemt domstol, frist, krav om indbringelse, pligt for myndigheden).
- ikke_vej: otherwise. Say which exclusion applies in \`begrundelse\`.
- kan_ikke_afgoeres.`,
  m6b: `MEASURE: court-review edges missing from the registry.

The registry is a hand-checked map of authorities. It has a domstolsproevelse edge from a court to an authority or a board when an act gives a SPECIAL route to that court for that body's own decisions: a named court, a deadline for bringing the case, a party's right to demand the case brought, or a duty on the body to bring it. The court on the edge is the one the act's own words name: "domstolene", or "retten" where the act does not show which court, is the general node Domstolene; byretten, familieretten or boligretten only when the act names it.

Each item is a pair (\`domstol\`, \`afgoerende_instans\`) that the catalog's reader found in acts in force and that the registry lacks. \`katalogkanter\` gives the sentence and the paragraph texts for each act. \`registry_har_kant_fra_en_anden_domstol\` tells whether the registry has a court-review edge to the same body from another court node.

Decide \`udfald\`:
- boer_have_kant: at least one of the shown texts gives such a special route to that court for decisions made by that body itself.
- ikke_kant: the texts do not. Say why in \`begrundelse\` (for example: the decision brought before the court is another body's; the text names another court; it is general access only; a private party's decision).
- kan_ikke_afgoeres.`,
}
const str = { type: 'string' }, arr = { type: 'array', items: str }
const schema = (udfald, extra) => ({ type: 'object', required: ['verdicts'], properties: { verdicts: { type: 'array', items: { type: 'object', required: ['id', 'udfald', 'begrundelse'],
  properties: { id: str, udfald: { type: 'string', enum: udfald }, begrundelse: str, ...extra } } } } })
const NOMISS = ['katalog_rigtigt', 'uden_betydning', 'ikke_indledning_eller_titelfodnote', 'ikke_traadt_i_kraft']
const M = {
  m1: { schema: schema(['uaendret', 'anden_instans', 'ophaevet', 'kan_ikke_afgoeres'], { ny_instans: str, aendret_ved: arr }), key: v => v.udfald + (v.udfald === 'anden_instans' ? ':' + (v.ny_instans || '').toLowerCase().replace(/[^a-zæøå]/g, '') : '') },
  m1k: { schema: schema(['uaendret', 'anden_instans', 'ophaevet', 'kan_ikke_afgoeres'], { ny_instans: str, aendret_ved: arr }), key: v => v.udfald + (v.udfald === 'anden_instans' ? ':' + (v.ny_instans || '').toLowerCase().replace(/[^a-zæøå]/g, '') : '') },
  m2: { schema: schema([...NOMISS, 'katalog_mangler', 'katalog_har_for_meget', 'baade_mangler_og_for_meget', 'kan_ikke_afgoeres'], { mangler: arr, for_meget: arr }), key: v => NOMISS.includes(v.udfald) ? 'ok' : v.udfald },
  m4: { schema: schema(['rigtig', 'bemyndigelse', 'tilsyn_med_person', 'andet_forkert', 'kan_ikke_afgoeres'], { fejlklasse: str }), key: v => v.udfald },
  m5: { schema: schema(['alias', 'uden_node', 'kontekst', 'ikke_instans', 'kan_ikke_afgoeres'], { node_id: str, instans: str }), key: v => v.udfald + (v.udfald === 'alias' ? ':' + (v.node_id || '') : '') },
  m6a: { schema: schema(['vej', 'ikke_vej', 'kan_ikke_afgoeres'], { domstol: str, instans: str, kendetegn: arr }), key: v => v.udfald },
  m6b: { schema: schema(['boer_have_kant', 'ikke_kant', 'kan_ikke_afgoeres'], {}), key: v => v.udfald },
}
M.m3 = M.m2
M.m3h = M.m2
T.m3h = `MEASURE: would the catalog show another legal basis or EU footnote for an act if it had read a later amending act that REPLACES the act's WHOLE preamble (indledning) or WHOLE title footnote?

Each item is one such replacement: \`felt\` says which of the two, \`ny_tekst\` is the new preamble or title footnote word for word, and it stands in the amending act in \`aendringsforskrift\`, under the act in \`forskrift\`. The catalog has not read the amending act. \`som_udstedt\` is the act's preamble and title footnotes as first issued (or a note that the act's text is not fetched). \`katalog\` is what the catalog now says about the act: \`hjemmel_for\` = the laws the act is issued under, each with the provisions (\`bestemmelser\`; null means the catalog has no provisions for that law) the preamble cites; \`implementerer_EU\` = the EU acts the act's title footnote says it implements (eu-dir-YEAR-NUMBER is a directive, eu-reg- a regulation, eu-dec- a decision). A law in \`katalog\` may be a later consolidated version of the law the preamble names; that is the same law.

Decide \`udfald\` by comparing \`ny_tekst\` with \`katalog\`:
- ikke_traadt_i_kraft: the amending act's commencement (\`ikrafttraeden\`, or its file) shows the replacement was not in force on 12 November 2026.
- katalog_rigtigt: \`katalog\` already shows exactly the laws with the paragraph numbers the new preamble cites, or exactly the EU acts the new footnote says the act implements.
- uden_betydning: the new text differs from the old only in things the catalog does not record (the number of the consolidated act of the same law, "som ændret ved", a date, the wording, a narrower "stk." of the same paragraph), so \`katalog\` is still right. Use katalog_rigtigt or uden_betydning, whichever fits; both mean nothing is missing.
- katalog_mangler: the new text cites a law or a paragraph, or says the act implements an EU act, that \`katalog\` does not show. List each in \`mangler\` (for example "§ 44 b i lov om radio- og fjernsynsvirksomhed", "direktiv 2009/28/EF"). A paragraph counts as missing also when \`bestemmelser\` is null for that law.
- katalog_har_for_meget: something \`katalog\` shows is no longer cited or implemented in the new text. List each in \`for_meget\`.
- baade_mangler_og_for_meget.
- kan_ikke_afgoeres.

Notes: "gennemfører" and "indeholder bestemmelser, der gennemfører" count as implements; an EU act named only as "som ændret ved" another, and the notification directives (2015/1535, 98/34), do not. For provisions compare paragraph numbers only ("§ 5, stk. 2" is "§ 5"). Legal basis in a text note to the finance act (tekstanmærkning) is outside: say so in \`begrundelse\` and do not list it.`
const chunk = (xs, n) => xs.reduce((a, x, i) => (i % n ? a[a.length - 1].push(x) : a.push([x]), a), [])
const byId = rs => Object.fromEntries(rs.filter(Boolean).flatMap(r => r.verdicts || []).map(v => [v.id, v]))

const FIND = { type: 'object', required: ['findings'], properties: { findings: { type: 'array', items: { type: 'object', required: ['id', 'holder', 'begrundelse'], properties: { id: str, holder: { type: 'boolean' }, rettet_udfald: str, begrundelse: str } } }, andet: arr } }
const extras = parallel([
  () => agent(`You are an auditor. Your job is to REFUTE findings in a measurement of a Danish legal-data catalog (repository ${R}); a finding that survives your attempt stands.

The file ${R}/dk-regulering/eval/genfinding.jsonl has one JSON object per line. Take the lines with "maal": "kant-efter-aendring" whose "klasse" starts with "ophaevet-" or "anden-instans-" (11 lines). Each says that a catalog edge "FROM|TYPE|ACT" (the body FROM has the role TYPE under the act ACT: klageinstans = complaint body, tilsyn = supervising body, domstolsproevelse = court a decision can be brought before) is stale: after the amending acts in "aendret_ved" the act's provision no longer gives that body the role ("ophaevet") or gives it to the body in "ny_instans" ("anden-instans"). "grund" is the judges' reason.

For each of the 11: read the act as issued and the amending act yourself and try to show the finding is wrong: the provision still gives the body the role after the change, the change was not in force on 12 November 2026, another paragraph of the act that the change leaves alone still gives the same body the same role, or the amending act amends a different act. Texts: an id lta-YEAR-NUMBER is in ${R}/intermediate/corpus/xml/lta/YEAR-NUMBER.xml.gz (zcat) when the text layer has it, otherwise in ${S}/xml/lta-YEAR-NUMBER.xml. Strip tags with sed 's/<[^>]*>/ /g' and grep for the paragraph. For the edge's paragraphs see "to_bestemmelse" and "beskrivelse" of the matching line in ${R}/dk-regulering/katalog/kanter.jsonl (grep for the act id together with the FROM id; you may read that file).

Two of the findings rest on "lov nr. 597 af 2013 § 193, stk. 5" repealing lov nr. 456 af 2011 (lta-2011-456), which the source still lists as in force. Read § 193 of lta-2013-597 with care: does it repeal the whole act, are parts kept in force (for example for Greenland or the Faroe Islands, or transitional provisions), and do the edge's paragraphs (§ 96, § 207 and § 196) survive? Report precisely what the text says.

Rules: read-only. Write no file, run no git command, fetch nothing from the network. Return one finding per edge: \`id\` is the line's id, \`holder\` is true when the finding stands and false when you refute it, \`rettet_udfald\` what the right verdict is when you refute it (uaendret, anden_instans: NAME, ophaevet), and \`begrundelse\` one to three sentences in Danish quoting the words that decide it.`, { label: 'refute stale edges', phase: 'Audit', schema: FIND }),
  () => agent(`You are an auditor in a measurement of a Danish legal-data catalog. The file ${S}/batch/m3i-01.json lists 20 Danish amending acts (id, name, \`fil\`: the path of the act's XML). A script found that none of them changes the preamble (indledning) or the title footnote (fodnoten til titlen) of the act it amends. Try to refute that for each one.

Read each XML file (strip tags: sed 's/<[^>]*>/ /g' FILE | tr -s ' \\n' ' '). An amending act lists numbered change clauses under a line like "I bekendtgørelse nr. ... foretages følgende ændringer:". Look for any clause that replaces, changes, inserts into or removes the amended act's preamble ("Indledningen affattes således", "I indledningen ændres/indsættes ...") or its title footnote ("Fodnoten til bekendtgørelsens titel affattes", "I fodnoten til lovens titel ...", "Som fodnote til titlen indsættes"). A change to a footnote of a paragraph or of an annex, or to the "indledning" of a point inside an annex or a paragraph, does not count. The amending act's own preamble and own footnotes do not count either.

Rules: read-only. Write no file, run no git command, fetch nothing from the network. Return one finding per act: \`id\`, \`holder\` true when the act indeed changes no preamble and no title footnote of the amended act, false when it does (then quote the clause in \`begrundelse\`), and \`begrundelse\` one sentence in Danish.`, { label: 'control: acts without preamble change', phase: 'Audit', schema: FIND }),
  () => agent(`Review an uncommitted code change in the repository ${R} (a data pipeline in Python; run nothing that writes). The change adds a recall section to a generated evaluation README.

Read: (1) in ${R}/pipeline/corpus/eval.py the functions \`wilson\` and \`genfindingsafsnit\`, the \`genf\` parameter of \`readme\`, where \`maal\` reads genfinding.jsonl, and the new cases in \`selftest\` (search for g_hoved); (2) in ${R}/pipeline/viz_build.py the lines around \`__OPDATERET__\`; (3) the data file ${R}/dk-regulering/eval/genfinding.jsonl (header lines have no "id"; item lines have "maal", "id", "klasse"); (4) the section "## Genfinding" of ${R}/dk-regulering/eval/README.md that the code generated.

Look for real defects only: a wrong formula (the Wilson score interval; the scaling of a sample to its population; recall = found / (found + missing); which end of the interval gives the low and the high recall), a crash on an input the data file can hold (a class in an item line that the header does not define, a sample with zero missing, a header with no items), a number in the README section that does not follow from the data file, an item id that occurs twice within a measure, a header field the code reads and a header lacks. Recompute every count and percentage in the README section from the data file with a short Python one-off (python3 -c, reading only) and report each mismatch. Do not report style, naming or missing comments (the project forbids comments).

Return one finding per defect: \`id\` a short slug, \`holder\` true (it is a real defect), \`begrundelse\` what is wrong, where (file and function), and the input that shows it. If you find none, return an empty list and say in \`andet\` what you checked.`, { label: 'review eval.py change', phase: 'Audit', schema: FIND }),
])
const out = await pipeline(args.measures,
  async m => {
    const spec = M[m.m]
    const [h, f] = await Promise.all([
      parallel(m.files.map((x, i) => () => agent(common([x]) + T[m.m], { label: `${m.m} haiku ${i + 1}`, phase: 'Judge', model: 'haiku', effort: 'high', schema: spec.schema }))),
      parallel(chunk(m.files, m.group).map((xs, i) => () => agent(common(xs) + T[m.m], { label: `${m.m} main ${i + 1}`, phase: 'Judge', schema: spec.schema }))),
    ])
    return { a: byId(h), b: byId(f) }
  },
  async (r, m) => {
    const spec = M[m.m], ids = [...new Set([...Object.keys(r.a), ...Object.keys(r.b)])].sort()
    const uenige = ids.filter(i => !r.a[i] || !r.b[i] || spec.key(r.a[i]) !== spec.key(r.b[i]))
    log(`${m.m}: ${ids.length} items judged, ${uenige.length} for review`)
    const g = uenige.length ? byId(await parallel(chunk(uenige, 30).map((us, i) => () => agent(
      `You are the reviewer in a measurement of a Danish legal-data catalog (repository ${R}). Two independent judges disagreed on the items listed below, or one of them gave no verdict. For each item: find it by \`id\` in the batch files, read its text yourself first, then weigh the two judges' reasons, and give the final verdict under the same instructions the judges had.

Batch files (JSON lists of items; read them with the Read tool):
${m.files.map(x => '- ' + x).join('\n')}

You may read the document files named in the items' \`fil\` fields (gzip-compressed XML; \`zcat\`). Rules: read-only. Write no file anywhere, run no git command, fetch nothing from the network. Do not read dk-regulering/katalog/kanter.jsonl, dk-regulering/registry.yaml or anything under dk-regulering/eval. Return exactly one verdict for each listed item id and for no other item. \`begrundelse\` is one or two sentences in Danish and quotes the words that decide it.

THE JUDGES' INSTRUCTIONS WERE:
${T[m.m]}

ITEMS FOR REVIEW (id, then judge A and judge B):
${us.map(i => JSON.stringify({ id: i, A: r.a[i] || null, B: r.b[i] || null })).join('\n')}`,
      { label: `${m.m} review ${i + 1}`, phase: 'Review', schema: spec.schema })))) : {}
    return { m: m.m, items: ids.map(i => ({ id: i, a: r.a[i] || null, b: r.b[i] || null, gennemsyn: g[i] || null })) }
  })
return { out, extras: await extras }