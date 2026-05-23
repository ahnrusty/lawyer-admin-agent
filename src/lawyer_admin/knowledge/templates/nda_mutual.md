---
type: template
template_kind: nda_mutual
jurisdiction: ANY
aliases: ["mutual nda", "bilateral nda"]
complexity: standard
tags: [nda, confidentiality, mutual]
required_variables:
  - effective_date
  - party_a_name
  - party_a_address
  - party_b_name
  - party_b_address
  - purpose
  - term_years
  - non_solicit_months
  - return_destruction_days
  - governing_law
---

# MUTUAL NON-DISCLOSURE AGREEMENT

This Mutual Non-Disclosure Agreement (this **"Agreement"**) is entered into on **{{effective_date}}**

**BETWEEN:**

1. **{{party_a_name}}**, of {{party_a_address}} (**"Party A"**); and
2. **{{party_b_name}}**, of {{party_b_address}} (**"Party B"**),

each a **"Party"** and together the **"Parties"**. Each Party may act as a Disclosing Party or Receiving Party in respect of Confidential Information disclosed under this Agreement.

## RECITALS

The Parties wish to discuss and explore **{{purpose}}** (the **"Purpose"**) and, in connection with this, may need to exchange Confidential Information on a mutual basis.

## OPERATIVE PROVISIONS

### 1. Definitions

{{CLAUSE:definition_confidential_information}}

### 2. Mutual Confidentiality

{{CLAUSE:confidentiality_mutual}}

### 3. Return or Destruction

{{CLAUSE:return_or_destruction}}

### 4. Non-Solicitation

{{CLAUSE:non_solicitation}}

### 5. Remedies

{{CLAUSE:remedies_injunctive_relief}}

### 6. Term

This Agreement takes effect on the Effective Date and continues for **{{term_years}} years** thereafter. The confidentiality obligations survive termination for so long as the Confidential Information retains its confidential character.

### 7. No Licence; No Representations

Nothing in this Agreement transfers or grants any right, title, or interest in any Confidential Information to a Receiving Party other than the limited right to use it for the Purpose. Neither Party makes any representations or warranties as to the accuracy or completeness of any Confidential Information disclosed by it.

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

**For and on behalf of {{party_a_name}}:**

Signature: _____________________________
Name:
Title:
Date:

**For and on behalf of {{party_b_name}}:**

Signature: _____________________________
Name:
Title:
Date:
