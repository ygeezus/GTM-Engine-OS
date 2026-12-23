# Domain relevance check (gov sources)

Source: article section 3, verbatim (`source/how-to-find-every-company-and-contact.md` line 116).
Use: 03_find_domain.py on every candidate domain when the market profile record_kind is "government contract".
Placeholders keep the article's names: recipient_name, recipient_address, award_description.

---PROMPT---
Here is the homepage text of a website and a government contract record.
Contract: {recipient_name}, {recipient_address}, {award_description}
Homepage: {homepage_text}
Is this website the same company that won this contract? Answer yes, no or unsure, then give one sentence of reasoning.
