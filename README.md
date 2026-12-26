# Check-up partner planner

> **Which health labs should a start-up sign first?** Three chains reach 62% of workplaces. The eight best single labs reach 60%.

**A health start-up in Bengaluru wants to sell check-ups to companies. Which labs should it sign first, and what price should it walk away from?**

A planner built on 180 real labs, 2,283 real workplaces and 29 published price lists, with a page where you sign the labs yourself.

### [▶ Sign three labs](https://harshpaswanpro.github.io/checkup-partner-planner/) · [Open the full planner](https://harshpaswanpro.github.io/checkup-partner-planner/tool/)

[![A hospital scanner with the city of Bengaluru on its bed as a map of lights](assets/scanner.jpg)](https://harshpaswanpro.github.io/checkup-partner-planner/)

The patient is the city. Sign three labs, and every real workplace near them lights up. The numbers come from the full tool behind it:

[![Labs are signed, the city scan lights up, then list prices are compared as test tubes](assets/scan.gif)](https://harshpaswanpro.github.io/checkup-partner-planner/tool/)

The city is the patient. Click a lab on the scan to sign it and the workplaces it can serve light up. Then bargain over the list prices and read the weekly note it writes for the founder. The full tool is one file, [`docs/tool/index.html`](docs/tool/index.html), so it also works offline.

## The answer

**Sign chains, not single labs.** Three chain contracts reach 62% of workplaces. The eight best single labs reach 60%.

| Order | Contract | Branches | Workplaces reached so far |
|---|---|---|---|
| 1 | Neuberg Anand | 11 | 38% |
| 2 | Medall Clumax | 7 | 52% |
| 3 | Lupin Diagnostics | 4 | 62% |
| 4 | Apollo Diagnostics | 9 | 70% |
| 5 | Dr. Pal's Path Lab | 1 | 76% |
| 6 | Image Diagnostics | 1 | 79% |
| 7 | Metropolis | 5 | 82% |
| 8 | Oncore Diagnostics | 1 | 84% |

"Reached" means within 2 km of a partner lab in a straight line. Signing every lab in the city would reach 93%.

![Reach after each contract](assets/reach.png)

**The biggest chains are not the whole answer.** Signing the eight chains with the most branches reaches 75%. The plan does better because it swaps some of them for three small labs near offices the chains miss.

## Three things the data showed

**1. The same named check-up costs three times as much at one lab as at another.** The "Classic" package has a list price of ₹687 at the cheapest of 24 labs and ₹2,049 at the dearest. If an employer pays ₹999 and you keep 25%, the most you can pay is ₹749. Only two labs work at list price. Neuberg would need to give 24% off and Apollo Clinic 39%.

![One package at 24 labs](assets/prices.png)

**2. Home collection is cheaper than walking in.** The middle home price is 33% to 49% below the middle walk-in price, depending on the package. For a blood-only check-up, testing at the office may beat a lab visit. That is worth asking employers about before signing many labs.

**3. Some office areas need testing on site.** 164 workplaces have no mapped lab within 2 km. They include all 34 in Bommasandra and 29 of 53 in Pattanduru Agrahara.

## What a founder's office can use

[`results/founders_office.xlsx`](results/founders_office.xlsx) has five sheets:

- **Partners:** the eight contracts, then twelve back-ups, with a stage to update and the discount to ask for
- **Price talks:** change what the employer pays and every walk-away discount updates
- **Employers:** workplaces the plan can serve, each with its nearest partner and a map link
- **Interviews:** eight questions for company HR teams, with space for answers
- **Weekly report:** counts itself from the other sheets

## How sure is it?

The map is incomplete, so I removed 30% of labs and workplaces at random and planned again, 200 times.

| Contract | Chosen again |
|---|---|
| Neuberg Anand, Medall Clumax | 98% |
| Apollo Diagnostics | 77% |
| Dr. Pal's Path Lab | 69% |
| Lupin, Metropolis, Image Diagnostics | 51% to 54% |

**Start with the first two. The rest depend on what the map is missing**, so check them with a phone call or a visit.

## What is real and what is assumed

| Real | Assumed (change it in [`config.yml`](config.yml)) |
|---|---|
| Labs, workplaces and roads from OpenStreetMap, December 2026 | People will travel 2 km from work. The page also shows 1.5 and 3 km |
| List prices for five packages, read on 22 December 2026 | The employer pays ₹999 and you keep 25% |
| | One contract covers every branch of a chain |

**Limits**

- Each workplace counts once, because the map does not say how many people work there. A large campus counts the same as a small office.
- Franchise branches may need their own agreement. Ask each chain.
- I compared packages by name on one booking site. Two labs may run slightly different tests under one name.
- Lupin and Medall Clumax have no price in the list, so ask them first.
- No lab or employer has been contacted. These are places to start, not agreed partners.

## How it works

1. `scripts/build_extract.py` takes labs, workplaces, areas and main roads from the OpenStreetMap file. No phone numbers or addresses are kept.
2. `places.py` checks the data, groups branches into chains and removes branches mapped twice.
3. `network.py` picks the contract that adds most, eight times, then swaps contracts until no swap helps.
4. `terms.py` compares prices and works out the walk-away discount.
5. `kit.py` writes the workbook and `site.py` writes the page.

## Run it

```
pip install -e ".[dev]"
partnerplan run
pytest
```

`partnerplan run` takes a few seconds.

With Docker: `docker build -t partnerplan . && docker run partnerplan`

The 40 tests cover the data checks, chain matching, distances, planning, price sums, the workbook and the page. One compares the planner with a full search on 25 small cities. One fails if the published results stop matching the code.

## Credits

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), under the Open Database Licence. Price source and details: [`data/README.md`](data/README.md). Code: [MIT](LICENSE).

An independent project, not connected to any lab or company shown.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.

## The 3D place

The entrance page is written with three.js. Its code is in `web/`. Build it with `npm install && npm run build`.
