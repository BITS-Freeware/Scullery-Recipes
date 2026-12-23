# STYLE.md: the writing standard

This is the library's writing standard. `tools/check.py` enforces its rules; this file is the source of truth they mirror. A recipe that breaks a rule here fails the build.

## Voice

- US English, plain words, imperative steps ("Brown the onions").
- Sentences under 30 words; steps three sentences at most.
- The serial comma everywhere ("red, white, and blue").
- Headnotes say what the dish is and why the method works. No filler ("delicious," "easy"), no invented history. An origin or history claim needs a source in `provenance`, or it is left out.
- English only for now. Native dish names appear in titles; the cuisine tree knows German names for later localization.

## Ingredient lines

Scullery's parser is a heuristic, so the library writes one fixed grammar it reads reliably:

    AMOUNT UNIT ITEM, PREPARATION

- `text` is the line as written; `amount`, `amountHigh`, `unit`, `item`, `preparation`, `note`, `optional`, and `toTaste` are the parsed fields.
- Item in lowercase. One ingredient per line, in the order used.
- Amounts are plain strings ("2", "1.5", "14.5"). A range puts the low end in `amount` and the high end in `amountHigh` ("1 to 2 jalapeños").
- `toTaste` marks a line with no amount ("flaky salt, to taste").
- Salt for cooking water needs no ingredient line; "salted water" in the step is the usual convention.

| `text` | `amount` | `unit` | `item` | `preparation` |
| --- | --- | --- | --- | --- |
| 2 tablespoons unsalted butter, softened | 2 | tbsp | unsalted butter | softened |
| 500 g bread flour | 500 | g | bread flour | |
| 1 to 2 jalapeños, seeded and minced | 1 (`amountHigh` 2) | | jalapeños | seeded and minced |
| 14.5 ounces canned diced tomatoes | 14.5 | ozm | canned diced tomatoes | |
| 1 lemon, juiced | 1 | | lemon | juiced |
| flaky salt, to taste | | | flaky salt | (`toTaste`) |

Banned forms:

- Parenthetical equivalents ("1 (14-ounce) can"), because they become unscaled notes.
- "juice of" and "zest of" phrasings; write "1 lemon, juiced."
- Units on whole items ("2 piece eggs").

Preparation words come from the parser's own list.

## Units

- Everyday cooking uses US cups and spoons; the app converts for metric cooks.
- Baking and bread weigh dry ingredients in grams.
- Weight in ounces is `ozm`; `oz` is the fluid ounce, and the checks flag `oz` on a solid.
- Oven temperatures read "375°F (190°C)," Fahrenheit first, because the app's temperature reader takes the first one in a step. Pan sizes are in inches and centimeters.
- Units come only from the app's unit catalog.
- Every °C is within 3° of its °F.

## Steps

- One stage of work per step, three sentences at most.
- Every step that heats or waits gives a cue a cook can see, smell, or measure, plus a time ("until deep golden, 8 to 10 minutes"). The timer uses the lower bound, so the cook checks early.
- When a step uses part of a line, it repeats the line's unit ("add 1 cup of the stock"), because the app scales an amount in a step only when it matches a line's unit.
- Every step that heats names a temperature or a heat level.
- Deep-frying oil runs 325 to 400°F; cooler oil gives a greasy crust, and hotter oil nears its smoke point.
- Every timer equals the lower bound of the time in its step's text.

## Times

- Whole seconds. `total` is at least `prep` + `cook` and includes resting, rising, or marinating.
- Step durations add up to within 25% of `cook` (resting and marinating count toward `total`, not `cook`).

## Food safety

Scullery keeps a safety table keyed by ingredient-tree nodes: poultry 165°F, ground meat 160°F, whole cuts of beef, pork, and lamb 145°F with a 3-minute rest, fish 145°F, egg dishes 160°F. Tier 2 requires the matching number in a step for every recipe with one of those nodes. The one way around it is the `rawOrUndercooked` class, which the reviewer confirms for each recipe.

- **Which dishes.** Tartare, carpaccio, ceviche, gravlax, crudo and poke, carbonara, Caesar dressing, mayonnaise, tiramisù, mousse, runny-yolk eggs, and duck breast or burgers served below the USDA minimum. Without the class, such a dish is left out.
- **The advisory**, shown above the steps in the app and on the site: "This dish uses raw or undercooked eggs, meat, or fish. Eating raw or undercooked eggs, meat, poultry, or seafood may increase your risk of foodborne illness, especially for young children, older adults, pregnant people, and anyone with a weakened immune system." The first sentence is adapted to the dish. Egg dishes add "Pasteurized eggs lower the risk."
- **Raw or cured fish** also says to "use fish sold for eating raw (previously frozen to kill parasites)," because acid (ceviche) and salt curing (gravlax) don't make raw fish safe.
- **Eggs cooked whole.** A fried, poached, or boiled egg cooked until the white and yolk are firm needs no 160°F figure; that cue is the USDA's own. A whole egg served with a runny or soft yolk (sunny-side up, over easy, soft-boiled, or soft-poached) takes the `rawOrUndercooked` class, and its advisory adds "Pasteurized eggs lower the risk." The 160°F figure is for mixed egg dishes such as quiche, custard, and casseroles.

Hard stops the checks reject outright: water-bath or pressure canning; nitrite curing; raw milk; foraged wild mushrooms; garlic, herbs, or chiles kept in oil at room temperature; stuffing cooked inside whole poultry below 165°F; bitter cassava without the soaking and cooking it needs.

Required steps:

- **Infused oils and confits** (chili oil, garlic confit, some chimichurri and pesto) are stored in the refrigerator and used within 4 days, or frozen.
- **Dried red kidney beans** are soaked and boiled hard before any slow cooking, per FDA guidance.
- **Raw flour and raw dough** are never served uncooked; an "edible dough" recipe uses flour sold as heat-treated, never flour treated at home.
- **Honey** carries "not for babies under 1 year old" wherever it appears, in Family Favorites especially.
- **Make-ahead notes** follow the 2-hour cooling rule, with shallow containers for rice and big batches.

Sous vide below USDA temperatures, deep-fried whole turkey, and room-temperature fermentation (kimchi, sauerkraut, injera, dosa batter) go to the maintainer before any recipe is written. Sous vide, smoking, and fermented recipes otherwise wait until a human food-safety reviewer exists.

## Scope

- Food only: drinks beyond coffee, tea, and non-alcoholic basics belong to Jigger, the home bar app.
- Four servings by default.
- No health or weight claims ("healthy," "low-carb") until the library has nutrition data.

## Testing and disclosure

- Every recipe starts with `provenance.kitchenTested: false`.
- "Kitchen-tested" is used only when a person cooked the recipe as written, and `provenance` records who tested it and on what date.
- The README, each module's description, and the site say the recipes were written for the library with help from AI tools and reviewed by people, and which are kitchen-tested.

## Words

The deny list, the allow list, the banned filler, the certification terms, and the banned forms live in `tools/check.py` (the `DENY_LIST`, `ALLOW_LIST`, `FILLER_WORDS`, `CERTIFICATION_TERMS`, and banned-form checks). This file is the source of truth; the lists mirror it. When this file changes, the lists change with it.

- **No brands, people, shows, or events.** The deny list starts with: Michelin; Crock-Pot and Instant Pot (slow cooker, electric pressure cooker); Microplane (fine rasp grater); Bundt (fluted tube pan); KitchenAid, Vitamix, Cuisinart, Pyrex, Ziploc, Saran; Nutella, Velveeta, Ro-Tel, Bisquick, Cool Whip, Crisco, Jell-O, Old Bay, Tabasco, Kahlúa; Oreo, Rice Krispies, Fritos ("corn chip pie"), Tater Tots, Spam; brands in dish names (cola-glazed ham, soda-braised ribs, stout beef stew); Super Bowl and March Madness; Top Chef, Iron Chef, Barefoot Contessa, Food Network, Chef's Table; Whole30 and Weight Watchers. No "copycat" recipes of chain dishes.
- **Traditional names are fine.** An allow list covers dish names that carry a person's or place's name: Caesar salad, beef Stroganoff, pavlova, Beef Wellington, Peach Melba, chicken cordon bleu.
- **Protected names name only the real product.** Parmigiano Reggiano, Champagne, Roquefort, or Prosciutto di Parma appear only when the recipe calls for that product, with a generic option ("or another aged hard cheese"); a substitute never takes the protected name.
- **No certification terms.** No recipe is labeled "kosher" or "halal"; holiday modules describe dishes as traditional for the holiday.
- **Banned filler.** No "delicious," "easy," or other filler in titles, headnotes, or steps.