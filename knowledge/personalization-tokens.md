# Personalization Tokens — When and How to Use Them

Personalization is a multiplier on a working campaign, not a fix for a broken one. Use it only after the offer and list are confirmed to work.

---

## The Inferred Knowledge Principle

The best personalization shows understanding without explicitly stating it. The goal is to make the prospect "read between the lines and feel like I understand them without having to tell them that I understand them."

**Bad (creepy/obvious AI):**
> "Hey Joe, I noticed you commented on a post about scaling your marketing team last week and saw you worked at Google for 5 years."

**Good (inferred knowledge):**
> "We built a tool that lets you know when marketing directors are on your site."

The second version doesn't reference any specific data — it just demonstrates you understand who their customer is.

**Key principle: showing > telling.** If your personalization has to SAY "I understand your business," it doesn't. Personalization that actually demonstrates understanding never needs to say it.

---

## Token Type 1: ICP Variable (The RB2B Method)

**What it is:** AI researches who the prospect's customers are, inserts that as a variable into the email.
**Use case:** Any product where value can be described in terms of the prospect's customers/audience.

### Verbatim Clay Prompt
```
Determine the job type or type of customer that this company usually sells to using the two inputs for a guide as they do.

The first input is this, their company LinkedIn URL. And the second input is the company's website.

Who gets the most value out of the product and what is their usual job title?

Give me up to three job titles or types of customers. Do not include any numbers or extra information. Just a comma separated, i.e. X, Y, Z list of titles or types of customers in a plural tense. Do not get any data from a website that is not the input.

Please think thoroughly through your process and take your time. It's very important that this is accurate and well done. My job is on the line that this needs to be done correctly.

Your output should be a maximum of 10 words and not mention the company at all, but focus 100% on who their customer is.
```

**Inputs:** `{{company_linkedin_url}}` and `{{company_website}}`
**Model:** GPT-5 Nano (best cost/quality ratio for this use case)
**Accuracy:** read a sample yourself before you send.

**Output example:** "sales managers, business managers, and bakers"

**In email:**
> "We built a tool that lets you know when {{icp_variable}} are on your site."

---

## Token Type 2: Time-Context Variable (The Fyxer Method)

**What it is:** Multi-step AI chain that researches the prospect's role and generates a custom one-liner about what "an extra hour in their day" would mean for them.
**Use case:** Time-saving or productivity products.

**Critical structure:** Two separate prompts — never combine into one. "If you give AI two tasks, it usually sucks at that."

### Step 1: Research Prompt
```
What are some ways that a {{title}} who works at {{company_name}} could use [Product]?

Task one: Research the prospect thoroughly. If you are unable to find an answer, make your own assumptions.

Perform in-depth research using advanced boolean search. Use: person's LinkedIn, company LinkedIn, company domain. Also run Google searches for job descriptions of their role, recent press releases, partnerships, awards, or any public data.

The goal is NOT to directly mention anything you find, but rather to draw conclusions from the data and use it to inform your response.

Respond with a short paragraph. Do not include any symbols.
```

### Step 2: Copywriting Prompt (takes Step 1 output)
```
You are an AI sales assistant and excellent cold email copywriter.

Here's all the information about the person: {{step_1_output}}

Here's an example output: "{{first_name}}, if you had an extra hour in your day, where would you spend it? Calls with top clients. Team strategy. Actually leaving the office on time."

Please think deeply and produce the final presentation.
```

**Output example:** "Fixer saves most people an hour a day. So that would leave you more time to meet with investors, start your next company, or pick up your cup of coffee earlier in the day."


---

## Token Type 3: Colleague Name Drop

**What it is:** Mention a relevant colleague at the prospect's company in the email or PS line.
**Use case:** Incremental lift on campaigns that already work. Not a standalone fix.

### Company Size Routing Logic

| Company Size | Name-Drop Target |
|---|---|
| Under 50 employees | CEO or Founder |
| 50–200 employees | Director or Head of relevant department |
| 200+ employees | VP or C-suite in same department |

### Clay Setup
1. Run a "find people" search on the same company domain
2. Filter: same company, seniority level above target contact, same department
3. Extract: colleague first name, last name, title

### Critical: Clean the First Name
**Always** strip emojis and special characters from the `colleague_first_name` field before inserting.

Why: "Some people have emojis in their LinkedIn names. If you don't clean it, the email sends with '...I also wanted to reach out to Bruce 🎸' — that's a dead giveaway it was automated."

Use a formula column in Clay to strip non-alphanumeric characters from the name field.

### Placement Options (use one, not both)

**Intro placement:**
> "Not sure if you're the right person or if I should be speaking with {{colleague_first_name}}, but {{rest of email}}."

**PS placement (use last name for recognition effect):**
> "P.S. — Wasn't sure if I should reach out to you or {{colleague_first_name}} {{colleague_last_name}}. Happy to loop them in if that makes sense."

### Handling Empty Results
Some contacts will have no senior colleague findable. Two options:
1. **Conditional logic in Smartlead:** If colleague_name does not exist, skip the name-drop sentence
2. **Split into two campaigns:** One with name-drop variable, one without; split test to confirm it lifts performance

### Validation
Always run as a split test: Variant A with name drop, Variant B without. Set Smartlead to auto-optimize to winner based on positive reply rate. If the name drop variant doesn't win → the logic isn't adding value for this ICP.

---

## When NOT to Use AI Personalization

| Situation | Action |
|---|---|
| Campaign has no positive replies yet | Fix the offer first; personalization won't save it |
| Generic AI first lines ("Hey, I saw you help X") | Remove. It reads as automated |
| Test shows no lift from personalization vs. control | Drop it; save the cost |
| Copy fatigue / AI spam filters targeting you | Use cleaner copy with zero personalization |
| Enterprise targeting | Often no personalization wins; test to confirm |

**The personalization trap:** Most operators think more personalization = better results. The data consistently shows this is false. Personalization only multiplies what already works.
