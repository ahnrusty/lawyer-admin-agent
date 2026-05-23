---
type: template
template_kind: letter_of_demand
jurisdiction: SG
aliases: ["demand letter sg", "loa sg"]
complexity: standard
tags: [demand, sg, debt_recovery]
required_variables:
  - sender_name
  - sender_address
  - sender_contact
  - recipient_name
  - recipient_address
  - letter_date
  - amount_owed
  - currency
  - description_of_obligation
  - deadline
  - prejudice_basis
  - reference_number
---

**{{sender_name}}**
{{sender_address}}
{{sender_contact}}

{{letter_date}}

**{{recipient_name}}**
{{recipient_address}}

**BY EMAIL AND BY POST**

Reference: **{{reference_number}}**

Dear Sir / Madam,

**RE: LETTER OF DEMAND - {{description_of_obligation}}**

**({{prejudice_basis}})**

1. We refer to {{description_of_obligation}}.

2. Despite our previous reminders, the sum of **{{currency}} {{amount_owed}}** (the **"Outstanding Sum"**) remains due and payable to us. The Outstanding Sum is now overdue.

3. We hereby formally demand payment of the Outstanding Sum in full by **{{deadline}}** (the **"Deadline"**).

4. Payment may be made by bank transfer to the account details set out below, or by such other method as may be agreed in writing.

5. **TAKE NOTICE** that if payment of the Outstanding Sum in full is not received by the Deadline, we reserve our right (without further notice to you) to commence legal proceedings against you to recover the Outstanding Sum together with all interest, costs (including legal costs on a solicitor-and-client basis), and disbursements, and to pursue all such other remedies as may be available to us at law and in equity.

6. We further reserve our right, where applicable, to issue a statutory demand under the Insolvency, Restructuring and Dissolution Act 2018 of Singapore and to commence bankruptcy or winding-up proceedings against you.

7. We trust that the matter will receive your immediate attention and will not require us to take further action.

Yours faithfully,

_____________________________
**{{sender_name}}**

---

**Notes for the user (delete before sending):**
- "Without prejudice" letters are inadmissible in court as evidence of an admission. Use this label only if the letter contains settlement-oriented offers or compromises.
- "With prejudice" or unmarked correspondence is admissible and is the default for a formal demand letter intended to demonstrate an actual demand for payment for limitation and/or insolvency purposes.
- Have a qualified Singapore-admitted solicitor review the letter before sending if the dispute is material, contested, or involves complex facts.
- Source authority: Singapore Limitation Act 1959 s 6 (6 years for contractual debts); Insolvency, Restructuring and Dissolution Act 2018 for statutory demand.
