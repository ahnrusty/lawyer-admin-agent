---
type: template
template_kind: letter_of_demand
jurisdiction: EW
aliases: ["demand letter ew", "letter before action"]
complexity: standard
tags: [demand, ew, debt_recovery, letter_before_claim]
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

Reference: **{{reference_number}}**

Dear Sir / Madam,

**LETTER BEFORE CLAIM - {{description_of_obligation}}**

**({{prejudice_basis}})**

1. We refer to {{description_of_obligation}}.

2. The sum of **{{currency}} {{amount_owed}}** (the **"Sum Due"**) remains owing to us and is overdue.

3. We hereby formally demand payment of the Sum Due in full by **{{deadline}}** (the **"Deadline"**).

4. **PLEASE TAKE NOTICE** that, if the Sum Due is not paid in full by the Deadline, we will commence legal proceedings against you in the appropriate court without further notice. Such proceedings may include a claim for the Sum Due, interest under the Late Payment of Commercial Debts (Interest) Act 1998 (where applicable) or section 35A Senior Courts Act 1981, our reasonable legal costs, and any other relief available to us in law or equity.

5. This letter is intended to comply with the Pre-Action Protocol for Debt Claims (or, where applicable, the relevant Civil Procedure Rules pre-action conduct guidance). Please respond within 30 days, either disputing the debt with reasons or proposing repayment, failing which we will be entitled to issue proceedings.

6. We urge you to seek independent legal advice without delay. Free or low-cost advice is available from organisations such as Citizens Advice (citizensadvice.org.uk).

Yours faithfully,

_____________________________
**{{sender_name}}**

---

**Notes for the user (delete before sending):**
- For consumer debts in England and Wales, the Pre-Action Protocol for Debt Claims requires a 30-day response window and a prescribed information sheet (PAP form) to accompany this letter.
- Limitation period for simple contract claims in E&W is 6 years from breach (Limitation Act 1980 s 5). For debts under deed, 12 years (s 8).
- Have a qualified solicitor review the letter before sending if the dispute is material or contested.
