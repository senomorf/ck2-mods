# Commissioned Books

Pay others to fill your library: have a learned author write a new book for you, or have a book that already exists copied. Issue #75.

**Status:** v0.1, built 2026-12-24 from the design in #75. The in-game tests in `tests/game/commissioned_books/` pass without DLC, and its UI tests with every DLC and without ([run 51763281691](https://github.com/senomorf/ck2-mods/actions/runs/51763281691) is the latest year). No player has tried it. Later results: #97.

## What it does

- **A new book.** You choose a subject (war, the conduct of a ruler, estates and rents, faith, or the history of your family) and an author. Two to three years later the book is in your library, with the author's name on it.
- **A copy.** You choose a book another ruler owns, or one of your own, and scribes copy it within a year. A quarter of the price goes to the owner, who has to be willing. A copy does half of what the book does.

You start from the decision **Commission a Book**, or from a character's own menu: **Commission a Book** on a scholar, **Order a Copy of a Book** on a ruler who owns one you want.

## Why

In the base game a ruler gets a new book only by writing it, which takes good learning and years of the ruler's own time (Jade Dragon's "Compose a Book", decision `write_a_book`), or by luck in events. Medieval rulers mostly got books the other way round: they paid for them.

- **Commissioned works.** Nizam al-Mulk wrote his *Book of Government* when the sultan Malik Shah asked for books on ruling ([Siyasatnama](https://en.wikipedia.org/wiki/Siyasatnama)). Vincent of Beauvais wrote on the education of princes at the request of Queen Marguerite of France, and on royal conduct for Louis IX and Thibaut V ([Vincentius Belvacensis](https://www.vincentiusbelvacensis.eu/vincent-and-the-royal-family)). Such "mirrors for princes" were written for the Carolingians, the Staufen and Henry V of England ([Mirrors for princes](https://en.wikipedia.org/wiki/Mirrors_for_princes)). Dukes had their family's history written: Dudo of Saint-Quentin did it for the dukes of Normandy ([Dudo](https://en.wikipedia.org/wiki/Dudo_of_Saint-Quentin)).
- **Copies.** Louis IX sent money for a copy of Vincent's encyclopedia (same source). A scribe managed two or three pages a day. Monasteries did most of the work at first; in later cities a stationer took the order, shared the pages among scribes and painters, and had them bound ([Bibliothèque nationale de France](https://www.bnf.fr/sites/default/files/2023-08/medieval_book_production_manufacturing_manuscripts.pdf)).
- **Paying the owner.** Stationers in university towns rented out approved books in sections for copying, at regulated fees ([Manuscript culture, pecia](https://en.wikipedia.org/wiki/Pecia)). Owners were careful: Louis XI had to leave silver plate and a nobleman's guarantee to borrow one medical book from the Paris faculty (*Old and New Paris*, [ch. on the faculty](https://mirror.csclub.uwaterloo.ca/gutenberg/4/2/2/3/42231/42231-h/42231-h.htm)). Paying a ruler a share for lending a book is this mod's own simplification of the two.

## How it works

### A new book

1. **Subject.** Each needs an author with 10 or more in its attribute: martial for war, diplomacy for a ruler's conduct, stewardship for estates, learning for faith and for family history. A work of faith needs an author of your religion.
2. **Author.** The game offers the best you can pay in three places: your court, the rest of your realm, and other courts within diplomatic range. Hovering an option shows the price and the chances. Picking a scholar from their own menu skips this search.
   - Any grown, free character with learning 8 or more may write, women included. Rulers don't write to order, except clergy up to a count's rank, since bishops and abbots were many of the period's authors.
   - Authors refuse if they think very badly of you (below -25), are your rival, or live at the court of someone at war with you. Each writes once on a subject, and one book at a time.
3. **The author's letter.** After 8 to 16 months the author asks for more money. Paying makes a better book likely.
4. **The book arrives** one to two years after that. You both gain prestige, and the author is grateful.

If the author dies, a pupil finishes the book: later, and seldom well. If you die, your heir gets the book within a year, unless they already have one on order.

### A copy

1. **Book.** You see two at a time, best first, from every ruler in range who would lend, from one ruler's library, or from your own. Each shows its price.
2. **Owner.** An AI ruler lends if they don't dislike you (opinion 0 or more), aren't your rival and aren't at war with you. A player gets a letter and has 60 days to answer; you pay only once they agree.
3. **The copy arrives** in 6 to 12 months. It does nothing for you while you hold the book itself, but you can give it away or leave it to another heir.

Books that can be copied: this mod's works, except family histories, and the books rulers write themselves in the base game, 91 in all. Left out are forbidden and mad books, a dynasty's own books (useless to anyone else), the base game's unique and Chinese books, one book too slight to halve, and copies themselves.

### The books

Effects and pictures follow the base game's books of the same quality. Only your best work on a subject counts (the game sets the older ones aside two days after a better one arrives), and the same copy never counts twice, so orders can't be stacked. The base game's four library slots remain the real limit.

| Subject | Quality 1 | Quality 4 |
| --- | --- | --- |
| War | a little defensive morale | martial +2, land morale +5%, siege speed +5% |
| Conduct | vassal opinion +2 | diplomacy +2, vassal opinion +5 |
| Estates | tax +1% | stewardship +2, tax +2%, building cost -2.5% |
| Faith | piety +0.1 a month | learning +2, piety +0.5 a month, church opinion +5 |
| Family | kin opinion +2, prestige +0.1 a month | kin opinion +10, children +5, prestige +0.5 a month |

## Balance

Prices are shares of your yearly income, as for the base game's own book writing, which costs one year's (50 to 1002 gold). Each price below is also held between 50 and 1000 gold times its share.

| Order | Price | To someone else |
| --- | --- | --- |
| New work, able author (10 to 13) | 0.6 of a year | 0.2 to the author |
| New work, skilled author (14 to 18) | 0.8 | 0.4 |
| New work, master (19 or more) | 1.1 | 0.7 |
| The author's request for more | 0.2 | nothing |
| Copy of a book of quality 1 / 2 / 3 / 4 | 0.16 / 0.24 / 0.4 / 0.64 | a quarter to the owner |
| Copy of your own book | three quarters of that | nothing |

| Author | Quality 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| Able | 50% | 40% | 10% | |
| Skilled | 15% | 50% | 30% | 5% |
| Master | | 30% | 50% | 20% |
| Master, sent more money | | 10% | 55% | 35% |
| A dead author's pupil | 70% | 30% | | |

- **A master costs more than writing yourself**, but takes none of your time and needs no learning of your own.
- **One order at a time**, so money can't fill a library in a year.
- **A second work on a subject is worth ordering:** if it would match one you own, it comes out one better.
- **Copies are cheap and weak:** half the effects, rounded down, and one quality lower. They suit a ruler with money and no scholars, and pay the ruler who has the books.
- **AI rulers don't order books.** They do lend them, and get paid.

## Choices made without asking

The owner asked for new works and copies together, with a share for the book's owner, and accepted a DLC requirement. The rest are defaults, easy to change: the five subjects, the prices and odds above, a quarter as the owner's share, clergy allowed as authors, copies of originals only, an owner's opinion of 0 as the line, heirs taking over an order, and no orders by AI rulers.

## What must hold

What the design and the owner's decisions promise, the in-game check, menu test (`ui/`) or tool test that fails when a promise breaks, and what that check would not notice (found by reading the tests, 2026-12-25).

| Rule | Check that goes red | What it misses |
| --- | --- | --- |
| Prices are shares of the payer's income, as under Balance | `a work by an author of grade 1 costs 0.6 of a year's income, 0.2 of it the author's` and its likes, against the game's yearly income of a middling and a poor payer; `tests/test_commissioned_books_tables.py` holds this page's shares and chances to the tables | the greatest price: no ruler's income reaches it in 1067 |
| A quarter of a copy's price goes to the owner, who has to be willing | `a copy of a book of quality 1 costs 0.16 of a year's income, a quarter of it the owner's`, `a ruler who dislikes the patron does not lend` | that the menu leaves out the unwilling |
| A better author writes better books | `an author of grade 1 writes books of the right qualities` and its likes | how often each quality comes out |
| One order at a time | `a patron with a book on order can't order another`, `a patron with a copy on order can't order another` | an order while a book's owner has not answered |
| A dead author's book is finished by a pupil, and a dead patron's goes to the heir | `a pupil takes over from a dead author`, `the heir gets the book`, `the heir gets the copy` | |
| The game doesn't clear away an author at work | `the game keeps an author whose patron is an AI ruler`, `an author is alive after 330 days`, `an author outlives the patron's court` | a court that ends because its ruler loses the last title |
| Only the best work on a subject counts, and a copy does nothing beside its book | `only the best work on subject 1 counts`, `a copy does nothing beside one's own book` | |
| AI rulers lend books, their own works too, and never order any | `a ruler who thinks well of the patron lends`, `a book a ruler wrote is in the menu of books to copy`, `the copy names the ruler who wrote the book`, `a copy names who wrote the book, not who owns it`, `took cbk_commission_book == 0`, `took cbk_commission_author == 0`, `took cbk_copy_book == 0` | whether AI rulers take up writing: the test starts at the base game's event that hands over the finished book |
| Closing or leaving a menu orders nothing | `leaving the first page or the authors orders nothing`, `closing the second page orders nothing`, `not now orders nothing` | |
| A player can order a work or a copy, and lend a book, through the menus | `ui/commission_book`, `ui/commission_author`, `ui/copy_book`, `ui/lend_book` | |

## Caveats

- **DLC.** No script here asks for a DLC, and a test game with none active ordered, delivered and inherited books and copies. The base game's own book writing needs Jade Dragon, and without it other rulers write no books, so there is less to copy. With it they do: two were at work on one at the end of a 20-year test game ([run](https://github.com/senomorf/ck2-mods/actions/runs/51849670110), 2026-12-26). The treasury in the character window shows your books without a DLC too.
- A payment to an author or owner is a share of the payer's income, whatever the receiver earns (tested in game). [Inference] An author hired from the court of a mercenary captain without land doesn't keep theirs: in a test, gold given to a courtier there went back to the captain (#140). You pay the same.
- Copies keep the conditions of their book: a copy that works only for a religion or culture does nothing for others.
- A few titles in the base game are made from the reader's name or government, and so are their copies'.
- If an author changes court after taking the order, nothing changes: the book still comes.
- The game quietly removes older, lesser courtiers from computer-played rulers' large courts: in a test, all ten scholars placed at such courts were gone within a year. Your author would vanish with them, and your money would buy a pupil's work. So the mod marks an author at such a court as someone the game keeps. The mark can't be taken off: should that author join your court later, you can't ask them to leave.
- When a ruler dies and the heir already rules elsewhere, the dead ruler's court can end and its lesser courtiers vanish. An author at work there moves to the heir's court instead.
- A scholar whom an event or a decision has just created is often sickly: in a test, 10 of 27 of them aged 45 and in the worst health were dead within a year, against none of 25 courtiers in their forties who had been at court before. For a book that takes two or three years, someone you have known for a while is the safer author.
- The search looks through every character in your realm when you pick a subject. [Unverified] A very large realm may pause for a moment.

## Save and multiplayer

New files only; no base game file is replaced. Existing saves should load with it [Inference: nothing is renamed or removed]. [Inference] Removing the mod from a running game removes its books. It changes the multiplayer checksum, so every player needs the same version. Two players can order at the same time without seeing each other's choices.

## Files

| File | What |
| --- | --- |
| `decisions/cbk_decisions.txt` | The menu decision and the two in a character's menu |
| `events/cbk_events.txt` | The menus, letters, checks and deliveries (list at the top) |
| `common/scripted_triggers/cbk_triggers.txt` | Who may order, write and lend |
| `common/scripted_effects/cbk_effects.txt` | The steps of an order, and what state it keeps |
| `common/on_actions/cbk_on_actions.txt` | The death of a patron, or of a ruler with an author at court |
| `common/event_modifiers/cbk_modifiers.txt` | The marks for a book on order |
| `cbk_gen_*` in `common/` and `localisation/` | Books, prices, odds and searches, written by `tools/gen/commissioned_books.py` from its tables |

To change a price, a chance or a book, edit the tables in `tools/gen/commissioned_books.py` and run it. It needs the game's files in `vanilla/`.

## Tests

`tests/game/commissioned_books/` runs in the campaign test. It walks AI rulers through every menu and option, checks each price and the owner's share, makes all 91 copies and all 20 works, rolls the odds, and lets authors and patrons die mid-order. The UI tests in its `ui/` folder play King Svend II of Denmark and click the three decisions, the menus and a book owner's letter.
