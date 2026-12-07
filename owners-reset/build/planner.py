"""Generates the undated Owner's Planner section (print/docx version and a condensed ebook version)."""

MONTHS = [
    ("Momentum", "The first month sets the tone for the whole year. Your only job is to work through the 30-Day Kickoff and protect your new habits while they're still fragile. Don't add anything new. Just show up.",
     "Which new habit felt most natural this month, and which one needs more support?"),
    ("Price With Confidence", "Revisit your pricing decision from Chapter 6. If new prices aren't live yet, this is the month. Watch what actually happens. It's usually far less dramatic than you feared.",
     "Where am I still undercharging, and what's really stopping me from changing it?"),
    ("Finish the Sprint", "It's the last month of your first 90-day sprint. Look at your three priorities and ask what it will take to finish them. Finishing one completely beats finishing three halfway.",
     "What will I be proud to celebrate at my first quarterly review?"),
    ("Build the Machine", "Now that your rhythm is set, it's time to document and delegate. Aim to write up four processes this month (one a week) and hand off at least one recurring task for good.",
     "Which task did I do this month that someone else should be doing next month?"),
    ("Customer Love", "Spend this month on your A customers. Call them, thank them, ask what they'd love you to offer, and ask who else they know who'd value your work.",
     "How could I make my best customers feel genuinely appreciated, and what did they teach me?"),
    ("The Midpoint Reset", "You're halfway through. Use Worksheet 13.1 at the end of this month. Recommit, adjust, or release, deliberately and without guilt.",
     "Is my Big Goal still the right goal? What needs to change for the second half?"),
    ("Recharge", "This is the month to take real time off, if you haven't already, and to rebuild your Green Minutes habit from Chapter 10. Rest regularly: research shows the benefits of time off fade after you return.",
     "What did I notice about my business, or myself, while I stepped back?"),
    ("Invest in Your People", "Look at your Team Map. Who's ready for more responsibility? Who needs more support? Hold meaningful one-on-ones and update role scorecards.",
     "Who on my team is ready to grow, and how can I help them do it?"),
    ("Set Up a Strong Finish", "Plan your final sprint early. Look at the gap between where you are and your Big Goal, and decide what the last four months must deliver.",
     "What has to happen in the final months of my plan year to make it a success?"),
    ("Fill the Pipeline", "Don't let a busy season stop your marketing. The pipeline you build now becomes your revenue in the first months of your next plan year.",
     "Which marketing activity brought in my best leads this year, and how can I do more of it?"),
    ("Gratitude", "Thank the people who made this year possible: customers, team, partners, family. Specific, handwritten thanks is rare and remembered.",
     "Who made the biggest difference to my year, and have I told them?"),
    ("Review and Celebrate", "Close the loop with Chapter 14. Fill in your year's numbers, reread your Letter From the Future, count your wins, and celebrate properly.",
     "What will I carry into my next plan year, and what will I leave behind?"),
]

NUMBERS = ["Revenue", "Gross profit", "Owner's pay", "New customers", "Cash at month-end", "My key lead measure"]


def _num_table(cols):
    head = "| Key numbers | " + " | ".join(cols) + " |\n|:---|" + "|".join([":---:"] * len(cols)) + "|\n"
    return head + "".join(f"| {n} |" + " |" * len(cols) + "\n" for n in NUMBERS)


def print_md():
    out = ["#* The Owner's Planner\n",
           "These pages turn your plan into a monthly rhythm. They're undated, so Month 1 is whenever you begin. "
           "Each month has two pages: a **plan page** to fill in during the first week, and a **review page** for your Monthly Review at the end. "
           "After every third month, you'll find a **Quarterly Review**.\n",
           "Each month also has a **coaching theme**. The themes follow the natural arc of a business year, from building momentum to finishing strong. "
           "Treat them as a gentle nudge, not a rule.\n",
           "::: {.planner .month}\n### Year at a Glance\n\n**My Big Goal:**\n\n{{lines 2}}\n\n"
           "**My Owner's Number:** \\$\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_ **Weeks off this year:** \\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\n\n"
           "| | My three pillars | Done looks like in 12 months |\n|:---:|:---|:---|\n| 1 | | |\n| 2 | | |\n| 3 | | |\n\n"
           "| Sprint | Dates | Theme or focus |\n|:---:|:---|:---|\n| Q1 | | |\n| Q2 | | |\n| Q3 | | |\n| Q4 | | |\n\n"
           "**My Weekly CEO Hour:** \\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_ **My Monthly Review:** \\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\n:::\n"]
    for i, (theme, coach, q) in enumerate(MONTHS, 1):
        out.append(f"""
::: {{.planner .month}}
### Month {i}: {theme}

**Month and year:** \\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_

::: {{.theme}}
*{coach}*
:::

**This month's focus, in one sentence:**

{{{{lines 1}}}}

**My top three priorities** (connected to my sprint):

{{{{numlines 3}}}}

**Key dates, deadlines, and appointments:**

{{{{lines 3}}}}

{_num_table(["Target"])}
:::

::: {{.planner .month}}
### Month {i}: Review

{_num_table(["Actual", "On track?"])}

**Three wins this month:**

{{{{numlines 3}}}}

**What didn't go to plan, and what I learned:**

{{{{lines 2}}}}

**One thing to delete, delegate, or automate next month:**

{{{{lines 1}}}}

**Coach's question:** *{q}*

{{{{lines 2}}}}

**Rate this month (1–10):** Business \\_\\_\\_\\_\\_\\_ Energy \\_\\_\\_\\_\\_\\_ Progress on my Big Goal \\_\\_\\_\\_\\_\\_
:::
""")
        if i % 3 == 0:
            qn = i // 3
            nxt = ("Next sprint priorities" if qn < 4 else "Ideas to carry into my next plan year")
            out.append(f"""
::: {{.planner .quarter}}
### Quarterly Review: Q{qn}

| Sprint priority | Done? | Score (1–10) | Lesson |
|:---|:---:|:---:|:---|
| 1. | | | |
| 2. | | | |
| 3. | | | |

**Big Goal progress so far:**

{{{{lines 2}}}}

**What I'm most proud of this quarter:**

{{{{lines 2}}}}

**Keep, kill, or change, based on what I learned:**

{{{{lines 2}}}}

**{nxt}:**

{{{{numlines 3}}}}

**How I'll celebrate this quarter:**

{{{{lines 1}}}}
:::
""")
    out.append("""
::: {.planner}
### Weekly CEO Hour Template

*Copy this page, or use it as your guide each week. Sixty minutes, same time every week. Start with two minutes of slow breathing.*

**Week of:** \\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_

| Scorecard measure | Target | Actual | On track? |
|:---|:---:|:---:|:---:|
| Cash in bank | | | |
| Sales this week | | | |
| Pipeline | | | |
| Money owed to us | | | |
| Key lead measure | | | |
| | | | |

**Sprint priorities: on track?** 1. \\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_ 2. \\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_ 3. \\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_

**The biggest problem to solve, and my decision:**

{{lines 3}}

**Blocked on next week's calendar:** priorities, marketing, Owner Time

{{lines 2}}

**One thing to delete or delegate:** \\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_

**Win of the week:** \\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_\\_
:::
""")
    return "\n".join(out)


def ebook_md():
    out = ["#* The Owner's Planner\n",
           "In the paperback edition, this section contains fill-in planning pages for every month. "
           "In this edition, you'll find each month's coaching theme and the questions to answer in your notebook. "
           "The planner is undated, so Month 1 is whenever you begin.\n",
           "## Each Month: Your Plan Page\n\nIn the first week of every month, write down:\n\n"
           "- This month's focus, in one sentence\n- Your top three priorities, connected to your sprint\n- Key dates, deadlines, and appointments\n"
           "- Targets for your key numbers: revenue, gross profit, owner's pay, new customers, cash at month-end, and your key lead measure\n",
           "## Each Month: Your Review Page\n\nAt your Monthly Review, write down:\n\n"
           "- Your actual numbers, and whether each one is on track\n- Three wins from the month\n- What didn't go to plan, and what you learned\n"
           "- One thing to delete, delegate, or automate next month\n- Your answer to the month's coach's question\n"
           "- A rating from 1 to 10 for the business, your energy, and progress on your Big Goal\n",
           "## The Twelve Monthly Themes\n"]
    for i, (theme, coach, q) in enumerate(MONTHS, 1):
        out.append(f"### Month {i}: {theme}\n\n{coach}\n\n**Coach's question:** *{q}*\n")
    out.append("## Your Quarterly Review\n\nAfter Months 3, 6, 9, and 12, set aside half a day and answer:\n\n"
               "1. How did each of my three sprint priorities go? Score each from 1 to 10, and name the lesson.\n"
               "2. How much progress have I made on my Big Goal?\n3. What am I most proud of this quarter?\n"
               "4. What should I keep, kill, or change, based on what I learned?\n5. What are my three priorities for the next sprint?\n"
               "6. How will I celebrate this quarter?\n")
    out.append("## Your Weekly CEO Hour\n\nEvery week, at the same time, work through the seven steps from Chapter 12: arrive with two minutes of slow breathing, "
               "update your scorecard, check your sprint priorities, solve the biggest problem, block next week's calendar, "
               "find one thing to delete or delegate, and record your win of the week.\n")
    return "\n".join(out)
