# Production planning harbour

> **How much should a factory make next week?** A simple weekly rule cut the jumps in output by 16%, but held more stock.

[![tests](https://github.com/harshpaswanpro/production-planning-harbour/actions/workflows/ci.yml/badge.svg)](https://github.com/harshpaswanpro/production-planning-harbour/actions/workflows/ci.yml)

How much should a factory make next week? I built a weekly planner and tested it on **221 days of real orders and production** from a large consumer goods maker. On weeks it had never seen, it cut the jumps in weekly output by 16%, but held more stock.

**[Open the live page](https://harshpaswanpro.github.io/production-planning-harbour/)**: a 3D harbour at dawn. Each glass tank is the stock of one product. Plan eight weeks yourself and see if you can beat the factory.

![A tour of the page](assets/tour.gif)

## What it found

The data covers 41 products, 25 plants and 118,850 tonnes of orders. I planned the 27 products with at least 100 tonnes.

**1. A simple rule gives steadier production.** Each week it forecasts orders, then makes that amount plus or minus most of the gap in stock. I chose its two settings on weeks 9 to 20 and checked them on weeks 21 to 31:

| Weeks 21 to 31 | Factory | Planner |
|---|---|---|
| Average jump from one week to the next | 1,178 t | 989 t (16% less) |
| Stock needed at the start to never run short | 1.39 weeks of orders | 1.03 weeks (26% less) |
| Average stock | 0.62 weeks of orders | 0.75 weeks (21% more) |

![Tonnes made each week](assets/weeks.png)

**2. Steady production has a price.** The calmest setting cut the jumps by 74%, but average stock rose by 41%. Which one is right depends on what a changeover costs and what storage costs, and the data has neither.

![The trade-off](assets/trade_off.png)

**3. Small products often wait longest.** Products with under 1,000 tonnes of orders waited 7.1 days on average for delivery, against 3.5 days for the rest. One 25 kg pack waited 16.5 days. I would check first whether these are made too rarely or at too few plants.

![Waiting times](assets/waits.png)

**4. Weekly orders are hard to forecast.** Repeating last week's orders misses by 36%. A running average misses by 34%. So the rule works mainly by correcting its stock each week, not by guessing better.

**5. No product depends on a single plant.** The most exposed of the 27 can be made at 3 plants, and the biggest one at 12.

## What you can do on the page

- **The harbour:** play the weeks and watch the tanks fill and drain, under the factory's plan or mine
- **Plan it yourself:** set production for eight weeks, then compare with the planner and the factory
- **Find the balance:** move the two settings and the weekly limit
- **Who waits?** See the late products as boats far from the quay
- **Close a plant:** shut any plant and see which products lose their last home

Three parts show their SQL. It works with a keyboard, on a phone, and with reduced motion turned on. The 3D is plain WebGL with no libraries.

## What this does not show

- **Stock is not in the data.** I give each plan the least opening stock that never runs short, then compare. That uses hindsight, but in the same way for both.
- **Capacity is not in the data.** I use the best week each product group ever had as its limit.
- **The factory may have had good reasons** for its jumps, such as changeovers, repairs or raw material arriving late. The planner knows none of this.
- **Only 11 weeks were left for the final check.** That is enough to be interesting, not enough to be sure.
- **Waiting times are estimates.** There are no order numbers, so I match each delivery to the oldest open order.
- The product names are hidden. Reading "SOS 5L x4" from a code is my guess.

## Run it

```bash
pip install -e ".[dev]"
harbour run      # writes reports/, assets/ and docs/index.html in a few seconds
harbour next     # prints how much to make of each product next week
pytest           # 42 tests
```

Or with Docker: `docker build -t harbour . && docker run --rm harbour`

| Path | What it holds |
|---|---|
| `config.yml` | Every setting |
| `src/harbour/queries.sql` | The weekly, daily and plant tables, in DuckDB SQL |
| `src/harbour/planner.py` | The forecast, the weekly rule and the fair comparison |
| `src/harbour/waits.py` | Waiting times |
| `src/harbour/site.py`, `site.html` | The 3D page |
| `reports/production_plan.xlsx` | Next week's plan in Excel. Change a yellow cell and it recalculates |

The tests plant known answers in a made-up factory and check that the analysis finds them. One more test checks the numbers above on the real files. GitHub runs them on Python 3.11 and 3.13 on each push. The page repeats the planning sums in JavaScript. I compared 80 plans with Python, 49,923 numbers in all, and every one matched.

## Credit

The data is the [SCG dataset](https://doi.org/10.5281/zenodo.13652826) by Azmine Toushik Wasi, MD Shafikul Islam, Adipto Raihan Akib and Mahathir Mohammad Bappy, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [More about the files](data/README.md).

The code is under the MIT License. This is a personal practice project, not connected to the company in the data or to any other.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.
