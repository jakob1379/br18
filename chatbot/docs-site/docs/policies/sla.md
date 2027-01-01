---
# Model-visible document facts (custom_metadata via legalbot.ingest); public.
document_type: Service Level Agreement (part of the MSA)
jurisdiction: Denmark
governing_law: Danish law (MSA § 12; the SLA forms part of the MSA)
version: "1"
language: en
---
# Service Level Agreement

!!! warning "Fictional"
    Fictional service levels for the Services under the Master Services Agreement between
    Example Supplier A/S and Example Customer ApS. Not legal advice.

This SLA forms part of the [Master Services Agreement](../contracts/msa.md) (the "MSA")
and ranks below the body of the MSA under [MSA § 2.1](../contracts/msa.md#s2-1).

## § 1 Availability Commitment {#sla-1}

The Supplier shall make the production Services available **99.9 %** of each calendar
month, measured by the Supplier's external monitoring at one-minute intervals.

## § 2 Exclusions {#sla-2}

Unavailability does not count against the commitment if caused by:

- (a) planned maintenance of up to eight hours per month, announced at least five
  business days in advance;
- (b) force majeure;
- (c) the Customer's systems, configuration or breach of the MSA; or
- (d) a suspension permitted under [MSA § 3.3](../contracts/msa.md#s3-3).

## § 3 Service Credits {#sla-3}

If availability in a month falls below the commitment, the Customer receives a credit
against the next invoice:

| Monthly availability | Credit (% of monthly Fees) |
|---|---|
| below 99.9 % | 5 % |
| below 99.5 % | 10 % |
| below 99.0 % | 25 % |

Credits are capped at 25 % of the monthly Fees and must be claimed within 30 days after
the end of the month concerned.

## § 4 Sole and Exclusive Remedy {#sla-4}

Service credits are the Customer's sole and exclusive remedy for unavailability,
**except** that:

- (a) **Chronic failure** - if availability is below 99.0 % in any three months of a
  rolling six-month period, the Customer may terminate the MSA for cause and receive a
  refund of prepaid Fees for the remaining period;
- (b) the exclusivity does not apply to unavailability caused by the Supplier's wilful
  misconduct; and
- (c) for Public-Sector Customers, [Særlige vilkår § 5](../da/saerlige-vilkaar.md#sv-5)
  permits a claim for damages in addition to credits.

Exception (a) applies only to months for which the Customer claimed credits in time
under § 3.

## § 5 Relationship to the Liability Cap {#sla-5}

Credits paid count towards the cap in [MSA § 9.2](../contracts/msa.md#s9-2), as stated
in [MSA § 9.5](../contracts/msa.md#s9-5).
