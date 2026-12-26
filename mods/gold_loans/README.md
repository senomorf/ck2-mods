# Gold Loans

Rulers can lend each other gold on agreed terms: a sum, a time, interest and a pledge. A borrower who doesn't repay loses the pledge or a good name, and the lender can go to war for the debt.

**Status:** v0.1, built from issue #80. The in-game tests in `tests/game/gold_loans/` go through every page, answer and outcome in a running game, and its UI tests click through what a player sees. Both pass without DLC and with all of it, together with the other mods. No player has tried it.

## What it does

- **Offer a Loan** and **Ask for a Loan**, in another ruler's diplomacy menu. You choose the terms over a few pages, and the last one tells you whether an AI ruler would agree, and if not, why.
- **Repay Your Loan** and **Go Over Your Loans**, among your own decisions.
- When the debt is due, the borrower pays, gives up the pledge, asks for more time or refuses. The lender may give more time, insist, forgive, or collect by war.
- A new reason for war, **Collect a Debt**, against a ruler who refused to repay you.
- AI rulers short of gold sometimes write to a player for a loan.

## Why

**The problem.** In vanilla a ruler can borrow only from fixed lenders (Jewish moneylenders and the holy orders), always 300 gold, with no day to repay it. Rulers can give each other gold but not lend it, so a rich one can fund an ally's war or profit from a neighbour's need only by giving the money away.

**The history.** Rulers borrowed from rulers, cities and bankers, mostly against a pledge. Lenders held the pledge or gave more time far more often than they fought:

- **Land pledged.** By the Treaty of Lubowla (1412) Sigismund of Hungary pledged towns of Spiš to Władysław II of Poland for a loan; they stayed Polish until 1772 ([Treaty of Lubowla](https://en.wikipedia.org/wiki/Treaty_of_Lubowla)). In the Holy Roman Empire such pledges had a legal form: the creditor had the use of the land, the debtor stayed its owner and could redeem it by repaying ([Pfandherr](https://en.wikipedia.org/wiki/Pfandherr)).
- **Treasure pledged.** Baldwin II, Latin Emperor, pawned the Crown of Thorns about 1238 for 13,134 hyperpyra ([Baldwin II](https://en.wikipedia.org/wiki/Baldwin_II,_Latin_Emperor)); in 1343 Anna of Savoy pawned the Byzantine crown jewels to Venice for 30,000 ducats, and they were never redeemed ([Anna of Savoy](https://en.wikipedia.org/wiki/Anna_of_Savoy)).
- **More time, for a price.** In 1202 Venice put off the crusaders' debt of 34,000 marks in return for their help against Zara ([Siege of Zara](https://en.wikipedia.org/wiki/Siege_of_Zara)).
- **Debts of an office.** When Samson became abbot of Bury St Edmunds in 1182, Jews and Christians followed him about demanding what the abbey owed from before his time; he had paid it all by 1194 ([Jocelin of Brakelond's chronicle](https://www.gutenberg.org/ebooks/37780), with its editor's table of dates). So a debt here goes with the title, not with the family.
- **War.** Debts fed wars: in the War of Metz (1324–26) a league of princes burdened with debts attacked the city, though the quarrel was mostly over land and what its citizens owed for it ([War of Metz](https://en.wikipedia.org/wiki/War_of_Metz)). We found no clear case of a war fought only over an unpaid loan, so here war is the last step, after the pledge has been refused.
- **Interest as sin.** The Third Lateran Council (1179) denied notorious usurers Christian burial ([Third Council of the Lateran](https://en.wikipedia.org/wiki/Third_Council_of_the_Lateran)); Islamic law condemns interest, *riba* ([Usury](https://en.wikipedia.org/wiki/Usury)). Lenders charged it all the same.

The Wikipedia pages were read as summaries, not checked against their sources.

## How it works

1. **The terms.** One ruler proposes, over up to six pages:
   - the sum: 40, 100, 200, 500, 1000 or 2000 gold, as far as the lender has it;
   - the time: two, five or ten years;
   - the interest: none, or 5% or 10% of the sum for each year. The sum to repay is fixed at once, so paying early costs the same;
   - the pledge: none, one of up to three of the borrower's counties, or the borrower's finest artifact (quality 2 or better).
2. **The answer.** The other ruler agrees or refuses. A player who is asked can also send back terms of their own. If both agree the gold moves at once, and both rulers show it in their modifiers: the borrower to whom it owes gold, the lender that it has gold lent out. A pledged county is marked too.
3. **While it runs** the borrower can repay at any time. The borrower is reminded three months before the day.
4. **On the day** the borrower:
   - **pays**, and the lender thinks 10 better of it for five years;
   - **gives up the pledge**, and the debt is settled. A county passes with the baronies under it;
   - **asks for more time**. The lender gives two more years for a tenth more, or refuses and the borrower must choose again, or forgives the debt (the borrower thinks 25 better of it for ten years);
   - **refuses**. It loses 100 prestige and carries a broken promise for ten years or until it pays: −5 with every ruler, a little less prestige each month, and no AI ruler lends to it. The debt stands.
5. **Collecting.** A lender who is refused can go to war (Collect a Debt), offer more time, or forgive.
   - The game doesn't let a lender with less than 0 gold, or with levies already raised, declare this war (seen with AI lenders, 2026-12-26). The reason for war stays as long as the debt does, so they can do it later.
   - **Win:** the lender takes the pledge. Without one, or if the borrower no longer has it, the borrower pays the debt and a quarter more, into debt if need be.
   - **White peace:** the debt stands. **Lose:** it is struck out.
   - If the borrower pays during the war, the war ends.
   - A liege can't go to war with its own vassal, so a debt refused to a liege gives lawful cause to imprison the vassal or revoke one title.
6. **Deaths.** The borrower's heir takes over the debt, with the time left and the pledge. If the heir already has a loan of its own, the dead ruler's treasury pays instead. The lender's heir takes over the claim. Both go with the dead ruler's main title, a day after the death: a monastery's next abbot need not be the heir the game named, and a debt left with an heir who got no land would lapse within a month. Some rulers die without an heir the game can name, such as a pope before the next one is chosen. Someone at the other party's court then keeps the papers for that day. The debt ends if there is nobody to keep them, if nobody gets the title, if the borrower loses its land, or if lender and borrower become one. It also ends if a ruler without an heir is followed by one who already has a loan.

**Who can.** Counts and higher with land, not in prison, not at war with each other, in diplomatic range. Not mercenary captains or holy orders. A borrower has one of these loans at a time; a lender can have many. Loans between players and AI rulers, and between two players, are covered; AI rulers don't lend to each other.

### How the AI answers

It adds up a score, and agrees at 0 or more. Both start at −20.

| An AI borrower | Score |
| --- | --- |
| At war | +15 |
| In debt / little gold / plenty of gold (against its income) | +40 / +20 / −30 |
| Opinion of the lender: 50 or more / 0 or more / −50 or more / lower | +15 / +5 / −20 / −60 |
| Rival | −100 |
| No interest / 10% a year | +25 / −20 |
| Ten years / two years | +5 / −5 |
| Sum to repay: up to a year's income / over two years' / over four years' | +10 / −15 / −100 |
| Pledging an artifact / a county | −10 / −25, and never a county for less than 200 gold |
| Greedy / proud | +5 / −10 |

| An AI lender | Score |
| --- | --- |
| Would keep less than it lends | −200 |
| Has four times the sum | +10 |
| At war | −20 |
| Opinion of the borrower: 50 or more / 0 or more / −50 or more / lower | +20 / +5 / −20 / −60 |
| Rival / ally | −100 / +15 |
| The borrower broke a promise to repay | −100 |
| No interest / 5% / 10% a year | −20 / +10 / +20 |
| Ten years | −5 |
| Sum to repay, against the borrower's income | as above |
| An artifact / a county pledged | +15 / +30 |
| Greedy / charitable | +5 / +10 |

Income is last month's times twelve, but at least 20 gold for a count, 40 for a duke, 100 for a king and 250 for an emperor, so that a bad month doesn't decide.

An AI borrower repays early in the last year, or after breaking its word, once it is at peace and has one and a half times the sum. On the day it nearly always pays if it can; deceitful rulers, rivals and those who hate the lender break their word more often. An AI lender gives more time more often than not, but seldom a third time, and seldom forgives. One who was refused goes to war for the debt if it is at peace, a quarter stronger than the borrower or more, no coward, and has no alliance or pact with it: one chance in ten each month.

Once a year a player with 200 gold has one chance in three of a letter from an AI ruler who is short of gold, has an income of 20 or more a year and thinks well enough of them; vassals and allies come first. One answer to it stops such letters for good, and the decision **Hear Requests for Gold Again** brings them back.

## Balance

- **Interest is worth having but slow.** 100 gold for five years earns 25 or 50. Money put into buildings still competes with it.
- **Interest is a sin, not a ban.** A Christian or Muslim lender loses a point of piety for every 5 gold of interest, when the loan is signed. An interest-free loan costs none, and buys goodwill.
- **Fixed sums.** Six sums fit the four options of an event page. The AI's income test keeps them in scale: a count won't be lent, or take, what it can't earn in four years.
- **The pledge matters.** It swings an AI lender's answer by up to 30 points, and settles the debt without a war. A borrower can't pledge its capital, and never loses its last county.
- **Counties stay in their realm.** Only an independent borrower, or one in the lender's own realm, can pledge a county. Otherwise a loan would take land from a liege who had no say.
- **War costs more than the debt.** The quarter on top pays a little towards it, and the truce after it is ten years, as after most wars. It is a private quarrel: like vanilla's war between rivals, neither side can ask allies to join. The war can't be called for by a lender who hasn't been refused.
- **Refusing is a real choice.** A strong borrower can keep the gold and live with the shame; a weak one can't afford to.
- **No loop for free gold.** One loan at a time, and a broken promise closes every AI treasury for ten years.
- **Same rules for players and AI rulers.** Only the letters that ask for a loan are sent to players alone.

## Choices to check with the owner

War on a borrower who won't repay is what was asked for. The rest are ours, and can change after a try:

- Pledge first, war last. Where nothing is pledged, a won war takes gold and not land.
- One loan for each borrower at a time, and none between two AI rulers.
- Fixed sums, not shares of income.
- Interest of 5% or 10% a year, fixed when the loan is signed, with the cost in piety.
- More time is two years for a tenth more.
- An AI lender who was refused and is clearly the stronger goes to war by itself.
- Left for later: repaying by service, such as joining the lender's war.

## What must hold

What the design and the owner's decisions promise, the in-game check, menu test (`ui/`) or tool test that fails when a promise breaks, and what that check would not notice (found by reading the tests, 2026-12-25).

| Rule | Check that goes red | What it misses |
| --- | --- | --- |
| No gold moves until both agree | `a request the lender refuses changes nothing`, `an offer the borrower refuses changes nothing` | |
| A borrower has one loan at a time | `a borrower can't take a second loan`, `an heir with a loan keeps only its own` | |
| The answer an AI gives follows its score | `an AI borrower takes a loan it scores 0 or more`, `an AI lender refuses a loan it scores below 0` | a borrower who should refuse, a lender who should agree |
| Interest costs the lender piety, and a free loan costs none | `25 gold of interest costs a Christian lender 5 piety`, `a loan without interest costs no piety` | a Muslim lender |
| Giving up the pledge settles the debt | `a county given up settles the debt`, `an artifact given up belongs to the lender and settles the debt` | |
| War needs a refusal first (#80) | `no war can be declared before the borrower refuses`, `a war can be declared once the borrower refuses` | |
| A won war takes the pledge, or else the debt and a quarter; a lost one strikes the debt out | `a war won takes the pledged county`, `a war won without a pledge brings the debt and a quarter`, `a war lost strikes the debt out` | a pledged artifact |
| Debt and claim go with the main title, also when the dead ruler had no heir | `a debt follows the title, not the heir who missed it`, `a claim follows the title, not the heir who missed it`, `without an heir, a debt goes to whoever gets the title`, `without an heir, a claim goes to whoever gets the title` | a pledged artifact when nobody gets the title |
| A borrower can't pledge its capital, and never loses its last county | Nothing yet | `gln_can_pledge_county` asks for two counties, and no test tries a ruler with one |
| AI rulers don't lend to each other | Nothing yet | the decisions ask for a player |

## Caveats

- **Vassals of another realm** can borrow, but the game doesn't let you attack them, so a debt they refuse can't be collected by war until they are independent or in your realm. The letter that tells you they refused says so.
- **Two players:** the other player's letters wait for an answer like any other.
- **Artifacts:** which ones can be pledged depends on what vanilla lets their owner give away.
- **DLC:** none is needed. [Inference] Without the DLC that bring artifacts, few rulers have any to pledge.
- **China's governors** follow vanilla's rule for other wars: attacking one costs a lot of grace.
- **Old saves** should load [Inference]: the mod only adds files. Removing it leaves a few unused flags and modifiers in the save.
- **Multiplayer:** every player needs the same version; it changes the checksum.
- **Languages:** English only. Other languages show the English text.

## For developers

- Overrides no vanilla file. Everything is prefixed `gln`.
- A debt is kept on the borrower as flags, variables and two persistent event targets (lender, pledged county), listed at the top of `common/scripted_effects/gln_effects.txt`. That is why a borrower has one loan at a time.
- `gln_terms_effects.txt` settles the terms and scores them; `gln_effects.txt` is the loan's life; `gln_triggers.txt` has every condition; `gln_cb_types.txt` the reason for war. Events are listed by section in `events/gln_events.txt`.
- The flags `gln_test_*` serve only the in-game tests; nothing in play sets them.
- Each step logs a `gln:` line, visible in `game.log` only with `-debugscripts` or `-scriptlog`.
