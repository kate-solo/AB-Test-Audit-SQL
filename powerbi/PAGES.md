# Report pages

Three pages, 1280 x 720, one per check. Colour: orange for results that should not be trusted, violet for the rest.
The drawing on each page shows how the check works.

## 1. Fair split

Message: *15% of real tests should not be trusted.*

| Visual | Question it answers | Measures | By |
|---|---|---|---|
| Two figure tiles | How many tests and viewers? | Unfair Tests, Unfair Share, Viewers in Unfair Tests, Viewers | |
| Column chart | When did it break? | Unfair Share | Date[Period] |
| Area chart | Is it really one block? | Unfair Share Before, in Block, After | Date[Week Start] |
| Filters | | | Versions[Version Group], Fairness Limit[Limit] |

## 2. Daily checks

Message: *Half of the early wins were gone on the last day.*

| Visual | Question it answers | Measures | By |
|---|---|---|---|
| Two figure tiles | How many early wins last? | Gone Wins, Gone Share, Final Wins | |
| Line chart | What if nothing is different? | False Wins Daily, False Wins One Look | Day[Day] |
| Line chart | What did you see on each day? | Z Score | Day[Day], one comparison |
| Bar chart | Is it one metric? | Final Wins, Gone Wins | Comparison[Metric] |
| Filter | | Win Days, Last Score | Comparison[Pick] |

## 3. Many versions

Message: *39% of winners fade once every pair is counted.*

| Visual | Question it answers | Measures | By |
|---|---|---|---|
| Two figure tiles | How many winners last? | Lost Winners, Lost Share, Kept Winners | |
| Column chart | All versions equal, still a winner? | False Winners, False Winners Kept | Versions[Version Group] |
| Column chart | How many real tests have a winner? | Kept Share, Lost Share of Tests | Versions[Version Group] |
| Table | What is a fair limit? | Winners, Kept Winners, Lost Share | Versions[Versions], 2 to 8 |
