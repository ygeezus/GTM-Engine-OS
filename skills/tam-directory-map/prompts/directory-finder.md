# Directory finder (reverse search)

Source: "How to find every company and contact in your entire market", section 1 (verbatim).
Use: paste into any model with web search (Exa, Keenable, Firecrawl search). Run on 5-10 best customers or
known fits, not one. Directories that show up more than once get scraped first.

---PROMPT---
You are helping me find directories and lists that contain companies like this one.
Known company: {company_name}
Website: {company_website}
What they do: {one_line_description}

1. Search the web for pages that mention this company or link to its website, excluding the company's own site.
2. Keep only pages that list several companies, like directories, association member lists, vendor lists, award lists, licensing databases or "top companies" roundups.
3. For each one return: the directory name, the URL, roughly how many companies it lists, whether it can be filtered or exported, and the exact search query you used to find it.
4. Then suggest five more queries I should run to find similar directories for this market.
Only include pages you opened and confirmed list this company or companies like it.
