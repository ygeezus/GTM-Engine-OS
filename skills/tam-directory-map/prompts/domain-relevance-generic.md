# Domain relevance check (generic adaptation, NOT verbatim)

Source: adapted from article section 3. "government contract" -> {record_kind}, "won this contract" -> "same company as this record". Used only for non-gov sources (directories, people search). The user has not reviewed this wording yet.
Use: 03_find_domain.py when the market profile record_kind is not "government contract".

---PROMPT---
Here is the homepage text of a website and a {record_kind} record.
Record: {company_name}, {address}, {record_description}
Homepage: {homepage_text}
Is this website the same company as this record? Answer yes, no or unsure, then give one sentence of reasoning.
