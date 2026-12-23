# Company type tag

Source: article section 4 (verbatim).
Use: 04_site_extract.py with the market profile's tag list (markets/<market>.json -> company_types).

---PROMPT---
Here is a company's homepage text: {homepage_text}
Pick the one company type from this list that fits best: {your_tag_list}
Return the tag and the sentence from the homepage that made you pick it.
