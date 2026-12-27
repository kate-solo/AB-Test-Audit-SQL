# Report pages

One blue (#257DE0) for what the message is about, greys for the rest. Same look as the other reports in this portfolio.

**Page 1. Which tests can be trusted?** Message: *15% of real headline tests fail a basic fairness check, and 98% of those failures sit in one period.*
- Line chart: [Fail Rate] by Date[Week Start]. This is the main visual. Shade 25 June 2013 to 10 January 2014, or mark both ends with a line and a label.
- Bar chart: [Fail Rate] by Period, with [Tests Checked] in the tooltip.
- Cards: [Tests Checked], [Failed Tests], [Fail Rate]. Slicer: Version Group.

**Page 2. What happens if you look every day?** Message: *220 of 381 comparisons looked like a win or a loss on some day; 115 of them were gone on the last day.*
- Line chart: [Won So Far Share] and [Significant That Day Share] by Day[Day No], up to day 60 (few tests run longer).
- Bar chart: [False Win Share] by False Win Rates[Rule], only the two rows of "Looking every day". The title says that this part is a simulation.
- Cards: [Won on Some Day], [Vanished Wins], [Vanished Share]. Slicer: Metric.

**Page 3. Does more versions mean more winners?** Message: *counting every comparison removes 39% of the apparent winners.*
- Column chart: [Apparent Winner Rate] (grey) and [Confirmed Winner Rate] (blue) by Version Group.
- Bar chart: [False Win Share] by Rule, only the two rows of "Many versions at once". The title says that this part is a simulation.
- Cards: [Apparent Winners], [Confirmed Winners], [Lost Winner Share]. Slicer: Date[Year].

Small text on each page: "Upworthy Research Archive and ASOS Digital Experiments Dataset, both CC BY 4.0. Independent portfolio project." Page 1 also needs: "A failed check is a warning, not proof that a result is wrong."
