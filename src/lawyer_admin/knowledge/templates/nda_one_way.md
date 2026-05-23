---
type: template
template_kind: nda_one_way
jurisdiction: ANY
aliases: ["one way nda", "unilateral nda"]
complexity: standard
tags: [nda, confidentiality, one_way]
required_variables:
  - effective_date
  - disclosing_party_name
  - disclosing_party_address
  - receiving_party_name
  - receiving_party_address
  - purpose
  - term_years
  - non_solicit_months
  - return_destruction_days
  - governing_law
---

# NON-DISCLOSURE AGREEMENT (ONE-WAY)

This Non-Disclosure Agreement (this **"Agreement"**) is entered into on **{{effective_date}}**

**BETWEEN:**

1. **{{disclosing_party_name}}**, of {{disclosing_party_address}} (the **"Disclosing Party"**); and
2. **{{receiving_party_name}}**, of {{receiving_party_address}} (the **"Receiving Party"**),

each a **"Party"** and together the **"Parties"**.

## RECITALS

(A) The Disclosing Party possesses certain Confidential Information (as defined below).

(B) The Disclosing Party is willing to disclose certain Confidential Information to the Receiving Party for the sole purpose of **{{purpose}}** (the **"Purpose"**), on the terms of this Agreement.

## OPERATIVE PROVISIONS

### 1. Definitions

{{CLAUSE:definition_confidential_information}}

### 2. Confidentiality Obligations

{{CLAUSE:confidentiality_one_way}}

### 3. Return or Destruction

{{CLAUSE:return_or_destruction}}

### 4. Non-Solicitation

{{CLAUSE:non_solicitation}}

### 5. Remedies

{{CLAUSE:remedies_injunctive_relief}}

### 6. Term

This Agreement takes effect on the Effective Date and continues for **{{term_years}} years** thereafter, except that the confidentiality obligations of the Receiving Party shall survive termination of this Agreement and continue for so long as the Confidential Information retains its confidential character.

### 7. No Licence; No Representations

Nothing in this Agreement transfers or grants any right, title, or interest in the Confidential Information to the Receiving Party other than the limited right to use it for the Purpose. The Disclosing Party makes no representations or warranties as to the accuracy or completeness of the Confidential Information.

### 8. Notices

{{CLAUSE:notices}}

### 9. Entire Agreement

{{CLAUSE:entire_agreement}}

### 10. Severability

{{CLAUSE:severability}}

### 11. Variation

{{CLAUSE:variation}}

### 12. No Waiver

{{CLAUSE:no_waiver}}

### 13. Counterparts

{{CLAUSE:counterparts}}

### 14. Governing Law and Jurisdiction

{{GOVERNING_LAW_BLOCK}}

---

**EXECUTED AS AN AGREEMENT** on the date first written above.

**For and on behalf of {{disclosing_party_name}}:**

Signature: _____________________________
Name:
Title:
Date:

**For and on behalf of {{receiving_party_name}}:**

Signature: _____________________________
Name:
Title:
Date:
