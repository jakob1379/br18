---
title: Example Legal Library
document_type: "Library overview (navigation only, not part of the agreements)"
language: en
description: Fictional contract set used to demonstrate a legal chatbot with deep-linked citations.
---

# Example Legal Library

!!! danger "Fictional documents - not legal advice"
    Every document in this library is **fictional**. The parties *Example Supplier A/S*
    and *Example Customer ApS* do not exist, the clauses were written for a software
    demonstration, and nothing here is legal advice or a template you should sign.
    Any resemblance to real agreements is coincidental.

## How to use this library {#how-to-use}

The library contains one contract set between **Example Supplier A/S** (the "Supplier")
and **Example Customer ApS** (the "Customer"). The documents deliberately refer to each
other, so a question such as *"What is the liability cap for a data breach?"* usually
needs three or four of them read together.

1. Start with the [Master Services Agreement](contracts/msa.md). Its
   [order of precedence](contracts/msa.md#s2) decides which document wins when two
   documents disagree.
2. Check whether an [amendment](amendments/amendment-1.md) changed the clause, and
   from which date.
3. If the Customer is a public authority, read the Danish
   [Særlige vilkår](da/saerlige-vilkaar.md) - they override the English documents
   where they say so expressly.

The chat assistant on every page answers from these documents only and links each
statement to the exact clause it relies on. Click a citation to jump to the clause.

## Document map {#document-map}

| Document | Role | Key cross-references |
|---|---|---|
| [Master Services Agreement](contracts/msa.md) | Main agreement | Precedence (§ 2), liability (§ 9) |
| [Data Processing Agreement](contracts/dpa.md) | GDPR Art. 28 terms | Liability via MSA § 9.4 |
| [Mutual NDA](contracts/nda/index.md) | Pre-contract confidentiality | Partly superseded by MSA § 7 |
| [Service Level Agreement](policies/sla.md) | Availability and service credits | Credits count towards MSA § 9.2 |
| [Amendment No. 1](amendments/amendment-1.md) | Changes MSA § 9.2 from 1 July 2026 | Transitional rule in its § 3 |
| [Særlige vilkår](da/saerlige-vilkaar.md) | Danish public-sector special terms | Rank first under MSA § 2 |

## Order of precedence at a glance {#precedence-at-a-glance}

The binding rule is [MSA § 2](contracts/msa.md#s2). In short: Special Terms (public-sector
customers only) → Amendments (latest first) → DPA (for personal data) → MSA → SLA →
Order Form, with the exception for Order Forms in MSA § 2.2 and its limits in MSA § 2.3.
