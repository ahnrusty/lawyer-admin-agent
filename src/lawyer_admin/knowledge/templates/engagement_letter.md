---
type: template
template_kind: engagement_letter
jurisdiction: SG
aliases: ["lawyer engagement letter", "retainer letter"]
complexity: simple
tags: [client_intake, sg]
required_variables:
  - firm_name
  - firm_address
  - client_name
  - matter_description
  - fee_basis
  - hourly_rate
  - estimate
  - retainer
  - letter_date
---

**{{firm_name}}**
{{firm_address}}

{{letter_date}}

**{{client_name}}**

Dear {{client_name}},

**RE: ENGAGEMENT IN RESPECT OF {{matter_description}}**

Thank you for instructing **{{firm_name}}** in connection with **{{matter_description}}** (the **"Matter"**). This letter sets out the basis on which we will act for you.

## 1. Scope of Work

We will act for you in the Matter, including providing legal advice, preparing necessary documents, and (where applicable) representing you in negotiations and proceedings. The scope of work is limited to the Matter and does not extend to any other matter unless agreed in writing.

## 2. Fees

Our fees will be charged on the following basis: **{{fee_basis}}**, currently **{{hourly_rate}}**. Our current estimate for the Matter is **{{estimate}}**, which is non-binding and may change as the Matter develops. Disbursements (such as filing fees, courier costs, and external counsel fees) are payable separately.

We require an initial retainer of **{{retainer}}**, which will be held in our client account and applied against our invoices.

GST is charged in addition where applicable.

## 3. Confidentiality

All information you provide to us will be treated as strictly confidential, subject to our professional duties (e.g., to comply with court orders or anti-money-laundering law).

## 4. Conflicts of Interest

We have run a conflict-of-interest check and to the best of our knowledge no conflict exists. If a conflict arises, we will inform you and discuss next steps.

## 5. Termination of Engagement

You may terminate our engagement at any time. We may terminate the engagement on reasonable notice for good cause, including non-payment of fees, conflicts of interest, or instructions that would breach our professional rules.

## 6. Use of Technology and AI Tools

We may, where appropriate and consistent with our professional obligations, use technology tools (including artificial intelligence-assisted drafting and review tools) to deliver services more efficiently. We always supervise and verify the output of any such tools, and we do not delegate professional judgment to them.

## 7. Limitation of Liability

Our liability for any claim arising out of this engagement is limited to **the amount of fees paid by you in respect of the Matter** or such higher amount as is agreed in writing.

## 8. Governing Law

This engagement is governed by the laws of Singapore. Any dispute arising out of it shall be subject to the exclusive jurisdiction of the Singapore courts.

## 9. Acknowledgement

Please sign and return a copy of this letter to confirm your acceptance of these terms.

Yours sincerely,

_____________________________
For and on behalf of **{{firm_name}}**

**ACKNOWLEDGED AND ACCEPTED:**

Signed: _____________________________
**{{client_name}}**
Date:
