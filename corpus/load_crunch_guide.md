# How Load Crunch works: a complete guide

Nov 29, 2026 · @Tosh

## The short version
Load Crunch asks one question: if data center demand keeps arriving faster than power plants can be built, what happens to reliability, prices, household bills, emissions and politics in a PJM-sized region between 2025 and 2045?
It is a system dynamics model. It doesn't optimize or forecast. It writes down how each part of the system reacts to the others (planners, builders, the interconnection queue, the capacity market, regulators, households and voters), then plays those reactions forward in eighth-of-a-year steps. The results come from feedback and delay. Plants take years to build, so the system overshoots and undershoots. Prices and politics then push back on what gets built.
The one-paragraph version for an audience:
Demand is growing faster than at any time in decades, mostly from data centers. Planners forecast that growth and order new plants, but gas turbines are sold out, the interconnection queue is slow and local opposition is rising. So for several years supply lags demand, the reserve margin shrinks and capacity prices hit their political cap. Those costs reach household bills, which erodes public tolerance. Lower tolerance slows siting, slows data center hookups and can flip clean-energy policy at elections, which raises the cost of capital. The simulator lets you change each of these levers and see which loops dominate.
What it is good for: comparing scenarios, finding which feedback loops matter, and stress-testing intuitions. What it isn't: a forecast. It is not calibrated to history, so its numbers are illustrative, not predictions.

## The big picture
The whole model is one cycle with four feedbacks. Demand drives forecasts. Forecasts drive investment, which bottlenecks slow. The resulting margin sets prices, which land on bills. Bills move public tolerance, which pushes back on demand, siting and policy.

Tell it in 60 seconds by following the cycle clockwise from Demand. Then point to the four ways it pushes back. High prices pull in more building (B3). Low tolerance slows both data center hookups (B4) and siting of everything (R4). Low tolerance can flip policy and raise capital costs (R3). High bills push customers off the grid, which raises bills for those left (R2). Learning (R1), cannibalization (B1) and the queue (B5) act inside the investment and bottleneck boxes.

## Demand and forecasting
Peak demand starts at about 150 GW and has two parts that behave differently. Planners see only a smoothed, optimistic version of it.
Ordinary load (homes, businesses, industry) grows 0.6% a year on its own. It uses its peak capacity about 62% of the time on average (its load factor).
Data center load starts at zero above today's level and grows by the "Data center load added" slider (default 3 GW a year). Three things can slow it:

Public tolerance. New hookups are multiplied by tolerance to the power 0.7. At 60% tolerance, hookups run at about 70% of the requested pace. This stands in for local pushback, permitting fights and moratoria.
The hookup gate ("Slow data center hookups when tight"). Connections slow when the reserve margin expected three years out falls below 8%, and stop near zero. The margin is smoothed over a year so one bad quarter doesn't freeze them.
A bust ("AI boom fades in 2030"). New additions stop in 2030 and 5% of existing data center load leaves each year.
Data centers run flat out, at an 85% load factor. So each GW of data center peak brings more energy (MWh) than a GW of ordinary peak. That matters later for who pays.
Flexible data center load. The slider sets the share of data center load that agrees to curtail at peak. That share counts as demand response, which earns 85% capacity credit.
Load leaving the grid. As bills rise relative to the cost of rooftop solar plus a battery, some households and businesses self-supply. This shaves about 70% of their peak and all of their grid energy (see People and politics).
How planners forecast. Planners don't see the future. They watch how fast peak load has been growing, smoothed over about 18 months, and project that rate forward. They multiply it by "Forecast optimism" (default ×1.3, meaning they extrapolate 30% more growth than they've seen). They also add any load changes already scheduled. The result is a 3-year and a 5-year forecast of peak. This is how a boom gets over-built: planners extrapolate the boom's growth rate just as it ends.
Planners who learn ("Planners learn from forecast errors"). Each step, the model compares the forecast made five years ago with the load that actually arrived. If forecasts ran high, optimism falls; if they ran low, it rises. Optimism also drifts slowly back toward its starting value and stays between ×0.9 and ×2.2.

## Supply and capacity credit
The reserve margin, the model's headline measure, is accredited supply divided by peak load, minus one. The region plans to 15%. "Accredited" means each GW counts only for the share it can reliably deliver at peak: its capacity credit.

| Resource | 2025 nameplate | Capacity credit | Leaves the fleet |
|---|---|---|---|
| Gas | 95 GW | 86% | 1% a year |
| Coal | 40 GW | 86% | 2.6 GW a year (0.6 if "Delay coal retirements" is on and the forward margin is under 15%) |
| Nuclear | 33 GW | 95% | Never; restarts add 0.8 GW a year from 2026 to mid-2028 |
| Solar | 13 GW | 22%, falling fast as more is added | 2% a year |
| Wind | 11 GW | 50%, falling slowly as more is added | 3% a year |
| Storage | 6 GW | 78–92%, falling as more is added (slower for long-duration) | 5% a year |
| Demand response | 7.5 GW | 85% | Grows with capacity prices |
| Imports | 10 GW of lines | 60%, less when the region is short | Lines are added by the transmission slider |

Why credit falls with penetration. The first solar panels cover the summer afternoon peak. Once there's a lot of solar, the riskiest hours move to evenings and winter mornings, so each extra panel helps less. The model multiplies each resource's credit by an exponential decay in its share of peak. Solar decays fastest, then storage, then wind.
Long-duration storage (the slider) both starts higher and decays more slowly.
Average versus marginal credit. The fleet as a whole gets the average credit. A new project gets the marginal credit, what one more GW adds. That can fall to zero, at which point builders stop choosing that resource.
Demand response drifts toward a level that rises with the capacity price, over about two years. High capacity prices recruit more customers willing to cut use at peak.
Imports and neighbors. Neighbors face the same data center boom and the same weather. So when this region's own margin is short, import capability is worth up to 50% less. In a cold snap it loses another half.
Outages. Two kinds of shock cut firm supply:
User outages, added as a change ("Firm capacity knocked out"), remove that many GW of coal and gas for the window you set.
Cold snaps appear only in the 40 uncertain runs. Each winter carries a 12% chance. A cold snap knocks out 8–20% of the coal and gas fleet for that quarter, halves imports and multiplies gas prices by 2.5.
The headline reserve margin line includes your outages but not random cold snaps.

## Investment: who builds what, and why
Firm capacity (gas and storage) is built to close a forecast shortfall. Wind and solar are built when they pay. Both go through pipelines that take years.
Step 1: how much firm capacity is needed. Each step, builders work out:
1. Replacement: the accredited capacity expected to retire this year.
2. Growth: 1.15 × the forecast growth in peak (the 15% reserve on top of new load).
3. Minus the accredited wind and solar already leaving the queue for construction.
4. Plus half of today's gap to a 15% margin.
5. Plus a third of the gap between the pipeline they want and what is already under construction or queued.
This is the standard "stock and supply line" rule from system dynamics. Leaving out the last term is the classic cause of boom-and-bust overbuilding.
Step 2: who acts on it. The "Utility-owned share" slider (default 40%) splits builders into two types.
Regulated utilities build the full amount, because they recover costs in rates whatever the market price.
Merchants build it scaled by the capacity price against the cost of new entry (CONE).
At 80% of CONE they build exactly the need; at zero they build nothing; at 160% or more they build double. With the political price cap below CONE, merchants under-build. This is why the default run dips to about 12% in 2028.
Step 3: gas or storage. Builders compare the cost of one accredited MW of each.

Gas costs $1.4bn per GW, up to 60% more when turbine orders outrun supply. It's financed at the interest rate plus 2.5 points over 25 years, with 86% credit.
Storage costs $1.2bn per GW. That's reduced by learning and the 25% storage tax credit, raised by tariffs, financed over 15 years at the storage cost of capital, and divided by storage's marginal credit.
The cheaper resource takes most of the build. The split follows the cost ratio cubed, so it shifts quickly once one is clearly cheaper. As storage saturates, its marginal credit falls, its cost per accredited MW soars and gas takes over.
Step 4: from wanting to building. Gas starts are the wanted amount times a siting factor, capped by turbine supply. Storage goes into the interconnection queue (next section).
Wind and solar follow a different rule. Builders compare revenue per MWh with the levelized cost per MWh (LCOE):
Revenue = energy price × capture rate × (1 − curtailment) + capacity revenue spread over each MWh.
LCOE. Solar costs $1.15bn/GW at a 22% capacity factor. Wind costs $1.6bn/GW at 33%.
Both last 30 years and both use the wind-and-solar cost of capital. Tax credits cut cost by 30% while they're on.
Proposals = a base rate × (revenue ÷ LCOE) cubed × siting. The base is 3.5 GW a year for solar, capped at 25, and 0.8 GW a year for wind, capped at 10. A project that barely breaks even draws little interest; one that clears its cost by half draws more than three times as much.
Tax credits for wind and solar are on through 2027 and lapse in 2028, unless you restore them or an election does.
Learning. Solar, wind and battery costs fall as cumulative global production grows, so US policy doesn't change the learning rate. Global production grows fastest at first (solar 22% a year, batteries 30%, wind 10%) and slows over time. Each doubling cuts cost by about 19% for solar, 22% for batteries and 10% for wind.
Build times. Gas takes 3.5 years, solar 1.5, wind 2, storage 1, and nuclear and transmission 7. Each pipeline is a three-stage delay, so completions spread out rather than arriving in one block. The model starts with every pipeline already flowing at the rate the investment rule calls for, so early behavior comes from the scenario, not from empty pipelines filling.

## The bottlenecks: queue, turbines and siting
Three bottlenecks stand between wanting a plant and building it. Each has its own control, and each pushes back differently.
The interconnection queue (loop B5). Every solar, wind and storage proposal must clear the queue before construction starts. The queue processes up to the "Interconnection processing" slider's GW per year (default 14). New transmission adds 0.4 GW a year of processing for each GW of import capability built. Each project waits at least a year. When proposals pile up beyond what the queue can process, the wait grows as queue size ÷ processing capacity. Solar, wind and storage share the queue in proportion to what's waiting. Planners see the same wait, so a long queue makes them order earlier.
Gas turbines. Gas construction starts can't exceed "Gas turbine supply" (default 5 GW a year), which stands in for manufacturers' order books. When sited gas orders exceed that supply, the cost of a new gas plant rises by up to 60% as slots get bid up. That raises the cost of new entry, which raises the capacity price. Only plants that have cleared local siting compete for turbine slots.
Local siting (loop R4). Public tolerance, on a 0–100 scale, multiplies what actually moves forward. Each resource has its own sensitivity:
| Resource | Moves forward at 100 tolerance | At 50 | At 20 |
|---|---|---|---|
| Nuclear | 100% | 80% | 68% |
| Gas plants | 100% | 75% | 60% |
| Solar, storage | 100% | 70% | 52% |
| Wind, transmission | 100% | 65% | 44% |

Tolerance starts at 80, so at the start everything moves at about 85–92% of the requested pace.
Transmission. The slider sets GW of import capability proposed each year, before siting. Lines take seven years to build. Each finished GW adds 0.6 GW of accredited imports and more queue processing. It also adds $2.5bn to the transmission rate base, which households pay through wires charges.
New nuclear. The slider sets GW started each year from 2030, before siting, with a seven-year build. Restarts and uprates (a toggle) add 2 GW between 2026 and mid-2028. The utility-owned share of new nuclear enters the rate base at $10bn per GW, and restarts at $1.6bn per GW.

## Prices: capacity and energy
The capacity price pays for being available at peak. It is set by the margin expected three years ahead and anchored to the cost of a new gas plant. The energy price pays for each MWh and follows gas.
Cost of new entry (CONE). CONE is what a new gas plant must earn per MW per day to pay for itself: about $464/MW-day at default settings. It rises with interest rates and when turbines are scarce.
Capacity price. It follows an S-curve in the forward reserve margin:
P_{cap} = \mathrm{CONE} \times \left(0.1 + \frac{1.4}{1 + e^{(RM_{3yr} - 15\%)/2.5\%}}\right)

At a forward margin of exactly 15%, the price is 80% of CONE. A big surplus drives it toward 10% of CONE; a deep shortfall toward 150%. Most of the swing happens within about 5 points either side of 15%.
The forward margin mimics PJM's auction, held about three years ahead. It is today's accredited supply, plus what will arrive within three years, minus three years of expected retirements, divided by forecast peak three years out. Arrivals count:
gas and storage under construction; the queued storage, solar and wind likely to clear in time; nuclear under construction, restarts and any scheduled additions; transmission under construction; expected growth in demand response.
Because forecasts are optimistic, the forward margin usually sits below today's margin, and the capacity price runs hot.
The political cap (on by default) limits the capacity price to $330 × (0.75 + 0.25 × tolerance). That's about $314/MW-day at the starting tolerance of 80, falling to about $289 at 50. It stands in for negotiated price collars like PJM's. In most scenarios the cap binds, so merchants see less than CONE and under-build.
Gas price. It starts from the slider (default $3.50/MMBtu) and rises with regional gas burn: a 1% increase in burn above 2025 raises the price about 0.25%. In the uncertain runs it also takes a random walk, and it jumps 2.5× during cold snaps. It never falls below $0.50.

Energy price ($/MWh) is built from four parts:
1. Fuel cost: gas price × 7 MMBtu/MWh + $10.
2. Lowered by up to 35% as wind and solar share grows (they bid near zero).
3. Raised by $2.50 for each point the current margin falls below 12% (scarcity pricing).
4. Raised by up to $600 when energy actually goes unserved.

## Energy, emissions and shortages
Each step, the year's energy demand is met in a fixed merit order. Whatever no resource can supply is counted as unserved energy.
Energy demand = (ordinary peak × 62% + data center peak × 85%) × 8,760 hours, minus the energy of customers who've left the grid. The default 2025 region uses about 805 TWh.
Dispatch order:
1. Nuclear at 92% of the time.
2. Solar (22%) and wind (33%), minus curtailment. Curtailment starts when wind and solar exceed 25% of energy, eases as storage grows, and is capped at 90%.
3. Coal at its economic level. It runs 22% of the time at $3 gas, plus 9 points for each $1 of gas above that, within 8–75%. Cheap gas pushes coal off; expensive gas brings it back.
4. Gas, up to 85% of the time.
5. Extra coal, up to 85%, if gas can't cover the rest.
6. Imports, up to what stressed neighbors can spare.
7. Unserved energy, whatever is left.
Outages and cold snaps cut coal and gas output as well as their capacity credit, so a big outage can create real unserved energy.
Emissions count only in-region generation: 1.0 t CO₂/MWh for coal, 0.40 for gas. Imported power's emissions aren't counted. Health damages use rough per-MWh values: $40 for coal, $3 for gas, so coal is about 13× worse per MWh. That is why delaying coal retirements raises health damages much more than CO₂.
Shortage hours are the expected hours a year with too little supply. They rise steeply as the margin falls, roughly ×2.7 for every 3 points: about 2 hours at 15%, 15 at 9%, 110 at 3%, 290 at 0%, 1,300 at −5% and 3,500 at −10%. They then level off toward 4,000. The central run adds a 12% weight on a cold-snap-like case, because outages are correlated. If unserved energy implies more hours (unserved MWh ÷ the depth of the shortfall), that figure is used instead, up to 8,760.
Unserved energy also raises the energy price toward the cap and erodes public tolerance.
Blackouts have political consequences.

## Household bills and who pays
The household bill is a typical home using 900 kWh a month, in 2025 dollars, so any rise is a real rise. It starts at about $119 a month. In the default run it reaches about $140 by 2035.
| Part of the bill | 2025, default | What drives it |
|---|---|---|
| Energy | ~$30 | 0.9 MWh × the energy price |
| Capacity | ~$14 | Capacity price × the capacity bought in the market |
| Regulated generation | ~$5 | Returns and depreciation on utility-owned plants |
| Wires | ~$53 | Distribution, rising 1% a year, plus data center grid upgrades and transmission returns |
| Other fixed charges | $18 | Constant |

Capacity: bought once, not twice. The region must hold 1.15 × peak in capacity. The share owned by regulated utilities is paid through rates, so only the rest is bought at the market capacity price. Raising the utility-owned share shifts cost from the capacity line to the regulated line.
The rate base. Utilities own the same share of the 2025 fleet as of new build (the "Utility-owned share" slider). Older thermal plants enter at a written-down $0.5bn per GW; existing wind, solar and storage at $0.7bn per GW. New utility projects enter at their actual cost, only when finished. Customers pay the utility's cost of capital (the interest rate plus 2 points) plus depreciation over 30 years. Transmission has its own rate base, at $2.5bn per GW and 40 years.
Who pays: the large-load tariff. This is the most contested question in the model, so it is worth being precise.

Without the tariff (default): capacity and regulated generation costs are spread evenly over every MWh sold. Data centers use their capacity 85% of the time versus 62% for other load, so they buy more MWh per kW of peak and carry a larger share.
On top of that, households pay $0.45 a month for every GW of data center load, for the grid upgrades it requires.
With the tariff ("Data centers pay their own grid costs"): each class pays for the capacity its own peak needs, so households pay their share of peak spread over their own MWh. Data centers pay all their grid upgrades.
The result surprises people. Under the tariff, households can pay slightly more for capacity, because peak-based allocation stops data centers' high load factor from diluting household costs. But they stop paying for data center grid upgrades, and that saving is larger. In the default run the 2035 bill is about $130 with the tariff and $140 without. That's why the plausibility test reports the data center bill effect as information, not pass or fail: either direction can be right.
Fewer customers, same wires. As customers leave the grid, per-customer wires costs are spread over those who remain. This is the utility death spiral (loop R2).
Energy burden is the annual bill as a share of a $25,000 household income. 6% is the usual threshold for unaffordable.

## People and politics
Public tolerance is the model's political thermometer. Rising bills and blackouts cool it, and a cool public slows everything that needs consent.
Public tolerance runs from 0 to 100 and starts at 80. Each year:
it recovers a quarter of the way toward 85; it falls by 5 points for each point of real bill growth above 1% a year; it falls by 0.3 points for each 0.01% of energy that goes unserved.
It never drops below 5. In the default run it settles near 74 by 2035.
What tolerance controls:
Siting of every resource and transmission line (table in the bottlenecks section).
Data center hookups, multiplied by tolerance to the power 0.7.
The political price cap, which tightens as tolerance falls.
Elections, if enabled.

Elections (loop R3, "Voters punish the incumbent"). Elections fall in 2029, 2033, 2037 and 2041. If tolerance is below 66 and the real bill rose more than 2% over the term, the governing party loses and its wind and solar credit policy is reversed: credits that were on go off, and credits that were off come back. This is retrospective voting: voters punish whoever presided over rising bills, whichever side that was. Each reversal adds a 3-point risk-premium shock that fades over about a year. If you've locked the credits with your own change, voters can't reverse them, and no shock occurs.
Cost of capital. Storage pays the interest rate plus a 1-point policy risk premium, plus any election shock. Wind and solar pay another 0.5 points while their credits are off. Gas pays the interest rate plus 2.5 points. Utilities earn the interest rate plus 2 points on their rate base. Higher rates fall hardest on capital-heavy clean resources, whose costs are mostly upfront.
Customers leaving the grid (loop R2). Households compare their bill with the monthly cost of rooftop solar plus a battery.
That cost starts at $230 a month. 45% of it (installation, permits) never gets cheaper; the rest follows global solar and battery learning.
It's financed at the interest rate plus 3 points over 20 years, so high rates slow defection.
When the bill nears or exceeds that cost, more customers leave, up to 20% of ordinary load. Leaving takes about 8 years to build up and 15 to reverse.
Each departure removes all that customer's grid energy and 70% of their peak. Fixed wires costs are then spread over fewer remaining customers, which raises their bills and pushes more to leave. By 2045, defection reaches about 8% at a 3% interest rate, 6% at 5% and 3% at 9%.

## The feedback loops, one by one
Every result traces back to a handful of loops. A reinforcing loop (R) amplifies a change; a balancing loop (B) pushes back against it. The page switches each one off in turn to show how much it matters in your scenario. Here is each loop as a chain, with the label it carries in that table.

| Loop | The chain | What it does | Label in the page's table |
|---|---|---|---|
| B3 Scarcity response | Margin falls → forecast shortfall and capacity price rise → more building → margin recovers, years later | The main stabilizer; its delay causes overshoot | Investment responds to forecast shortfall |
| B4 Affordability backlash | Bills rise → tolerance falls → siting and hookups slow, price cap tightens | Slows both demand and supply | Affordability backlash |
| B5 Queue clearing | Proposals pile up → waits lengthen → planners order earlier, projects arrive later | Turns a surge of proposals into delay | Queue congestion |
| B1 Cannibalization | More wind and solar → they depress prices in their own hours → less revenue → fewer proposals | Caps renewable growth; storage softens it | Solar and wind price cannibalization |
| R1 Learning curve | More global build → lower cost → more build | Makes clean resources cheaper over time | Learning curve cost declines |
| R2 Utility death spiral | Bills rise → customers leave → fixed costs spread over fewer → bills rise | Amplifies affordability problems | Customers leave the grid when bills are high |
| R3 Policy whiplash | Low tolerance and rising bills → incumbent loses → credits reversed and risk premium jumps → costlier capital | Raises the cost of capital-heavy resources | Voters punish the incumbent on bills |
| R4 Siting opposition | Low tolerance → less built → tighter margins and higher bills → lower tolerance | Squeezes supply when it's most needed | Part of affordability backlash |
| Gas-burn feedback | More gas generation → higher regional gas price → higher energy prices, more coal | Balancing on fuel cost | Gas prices respond to regional gas burn |
| Demand response | Higher capacity price → more customers enroll → more capacity | Cheap capacity in a crunch | Demand response grows with capacity prices |
| Hookup gate | Forward margin falls → data center connections slow → demand eases | Protects reliability at the cost of growth | Data center hookups slowed when tight |
| Planner learning | Forecasts prove too high → optimism falls → less overbuilding | Damps boom-and-bust | Planners correct forecast bias |
| Turbine limit | Too many gas orders → starts capped and costs rise | A hard bottleneck, not a loop, but switched off the same way | Gas turbine supply limit |

Two loops from the variable atlas are only partly here. R5, gas lock-in, shows up only as long-lived gas plants. B2, storage arbitrage saturation, shows up only as storage's falling capacity credit, because there's no hourly price model.
Reading the loop table on the page. Each row is the same scenario re-run with that loop cut. It shows how much the tightest margin, the 2035 bill and 2045 CO₂ change. A big number means the loop is doing a lot of work in this scenario. The bullets under the headline are written from this table.

Pairs. Some loops cover for each other: cut one and the other picks up the slack, so each looks unimportant on its own. The page therefore also cuts two pairs together: turbine limit with queue congestion, and learning with cannibalization. It reports the "interaction," the effect of cutting both minus the sum of cutting each. A large interaction means the two loops mask or amplify each other.

## Uncertainty, tests and diagnostics
The page never shows a single number without a way to check it. One central run sets the headline. Forty uncertain runs show the spread. Seven structural tests confirm the machinery behaves sensibly.
The central run uses every setting as given, with no random shocks. It drives the headline, the solid lines and most KPIs.
The 40 uncertain runs. Each run draws its own values for:
data center growth (±35%), forecast optimism (±12%) and background load growth (0.2–1.0% a year); learning speed (±35%), capital costs (±20%), how fast capacity credit declines (±25%) and gas plant efficiency (±8%); coal retirement pace (±30%), tolerance sensitivity (±30%) and customer defection (±50%); a gas price random walk (about ±20% a year, held between 0.5× and 3× the slider); a 12% chance of a cold snap each winter.
The shaded bands cover the middle 80% (10th to 90th percentile) at each date. "Chance of dropping below 8%" is the share of runs whose tightest margin falls under 8%.
Why the headline can sit above the band. The central run has no cold snaps, and the uncertain runs do. Taking the worst year from a noisy path also gives a lower number than taking it from a smooth one. So the uncertain runs' tightest margin is usually lower than the central run's. The KPI card shows both: the central figure, then the uncertain runs' median and range.
Plausibility tests. These re-run on every change and check structure, not accuracy.

| # | Test | How it's checked |
|---|---|---|
| 1 | No new data centers and unbiased forecasts produce no shortage | Tightest margin at least 11%, on your sliders without your added changes. Can fail legitimately if turbines or queue are set too low to replace retirements |
| 2 | Removing supply bottlenecks never makes reliability worse | Unlimited turbines (25 GW/yr) and queue (60 GW/yr) |
| 3 | If builders stop responding to shortfalls, the margin erodes | Investment loop cut; 2045 margin below 2025 |
| 4 | Higher gas prices raise household bills | +$2 gas, with elections, hookups, tolerance and defection held fixed to isolate the direct effect |
| 5 | Energy supplied plus any shortfall equals demand | Mismatch under 0.1% at every step |
| 6 | An abrupt demand collapse produces a capacity overshoot | After a bust, the margin peaks above 17% |
| 7 | No stock goes negative and no plant exceeds its limits | Gas and coal within 85% capacity factor; imports within what neighbors can spare |
| Info | How extra data center load moves bills | Reported, not judged: it can go either way |

Passing shows the structure is sound. It doesn't show the numbers are right.
"What would it take?" (goal seek). Pick one goal and one lever:
Goals: tightest margin at least X%, 2035 bill at most $X, 2045 CO₂ at most X Mt, or shortage hours at most X.
Search: the page tries every setting of the lever, nearest to the current value first, and stops at the first that meets the goal. Everything else stays as it is.
Robust mode (on by default) requires the goal to hold in at least 32 of the 40 uncertain runs, and always reports the count.
No setting works: it says so and gives the best the lever can do alone.
Plain-language changes and "Ask the model". These appear only where the hosting page provides its built-in text feature.

Plain-language changes: a sentence ("heat pumps add 1 GW of winter peak a year from 2030") is translated into changes to the 18 listed targets. Each lands in a review list you can untick or remove. Anything the model can't represent is reported, not invented. Values are kept within plausible ranges, and the page warns when it limits one.
Ask the model: answers draw only on the current run's numbers and loop table, and say when a question goes beyond the model.
Other tools. "Pin this run" overlays a run as dashed lines for comparison. A scenario code captures every setting and change, to paste back later or send to someone. The CSV download saves the central run's numbers by quarter.

## Reading the page
The left panel sets assumptions. The top of the right side tells you the result and why. Everything below is evidence.
| Slider | Default | Range | What it changes |
|---|---|---|---|
| Data center load added | 3 GW/yr | 0–8 | New data center peak requested each year, before tolerance and the hookup gate |
| Forecast optimism | ×1.30 | 0.9–2.0 | How far planners extrapolate recent growth |
| Flexible data center load | 10% | 0–50% | Share of data center load that curtails at peak, counted as demand response |
| Interconnection processing | 14 GW/yr | 4–40 | How fast the queue clears solar, wind and storage |
| Gas turbine supply | 5 GW/yr | 1–12 | Cap on gas construction starts |
| Transmission build | 0.5 GW/yr | 0–4 | Import capability proposed each year (7-year build) |
| New nuclear from 2030 | 0 GW/yr | 0–2 | Reactors proposed each year (7-year build) |
| Long-duration storage share | 20% | 0–80% | Higher share keeps storage's capacity credit up as more is built |
| Gas price | 3.50 per MMBtu | 2–8 | Starting fuel price, in dollars |
| Interest rate | 5% | 2–9% | Base for every cost of capital |
| Tariff on solar and batteries | 25% | 0–100% | Raises solar and battery equipment costs (35% of the tariff passes through) |
| Utility-owned share | 40% | 0–100% | Share of the fleet and new build owned by regulated utilities |

Toggles (default in brackets)
AI boom fades in 2030 [off]: data center additions stop; 5% of that load leaves each year.
Restore wind and solar tax credits [off]: otherwise they lapse after 2027.
Voters punish the incumbent [off]: turns on elections (loop R3).
Planners learn from forecast errors [off]: adaptive optimism.
Data centers pay their own grid costs [off]: the large-load tariff.
Political cap on capacity prices [on].
Slow data center hookups when tight [on]: the hookup gate.
Delay coal retirements when tight [off]: coal retires at 0.6 GW a year instead of 2.6 while the forward margin is under 15%.
Nuclear restarts and uprates [on]: 2 GW back between 2026 and mid-2028.
Your assumptions. Changes you add (by hand or in plain language) adjust one of 18 targets from a start date, for a set window or permanently. Each can add to, multiply or replace the baseline value. Each sits in a list where you can switch it off or remove it.
Headline and bullets. The headline gives the tightest reserve margin (central run), the year it happens, and the 2035 bill with its real change since 2025. The bullets name the loop doing the most work, the bill range across uncertain runs, any important pair interaction, and whether turbines bound.
KPI cards

Tightest reserve margin: the central run, plus the uncertain runs' median and range.
Chance of dropping below 8%: share of uncertain runs.
Peak shortage hours: the worst year.
Household bill, 2035: with the uncertain runs' median and range.
Energy burden, 2035: the bill as a share of a 25,000-dollar income.
Clean share, 2040: nuclear, wind and solar as a share of energy.
CO₂ in 2045: compared with today.
Health damages, 2045: per year.
Charts
Reserve margin (hero): the central line, the 15% target, the 8% danger line and the 80% band.
Supply chasing demand: accredited GW stacked by resource (net of outages) against actual peak and the 5-year forecast. The gap between the dashed forecast and the solid peak is planner optimism at work.
What gets built: construction starts by resource, GW a year, with the turbine limit.
Dashed, on the right axis: new interconnection requests.
Prices: capacity price (per MW-day) and energy price (per MWh).
Bills and public tolerance: bill with its band, tolerance, and the share of load gone behind the meter.
Energy mix and emissions: TWh by source, stacked, with in-region CO₂.
Queue, capital and forecasting: queue wait, wind and solar cost of capital, and planner optimism.
When you change anything, the central run updates at once. "Updating uncertainty & checks…" pulses while the 40 runs, loop table and tests catch up, and the explanations dim until they do.

## The scenarios and what each teaches
The nine preset buttons are a ready-made talk track. Each changes a few settings from the defaults. The results below are from the central run.

| Scenario | What it changes | Tightest margin | 2035 bill | 2045 CO₂ | The lesson |
|---|---|---|---|---|---|
| Current path | Defaults | 11.9% (2028) | ~141 dollars | 311 Mt | Even moderate growth dips below target, because the price cap keeps merchants under-building |
| AI boom | 6 GW/yr of data centers, optimism ×1.6 | 9.7% (2027) | ~148 dollars | 385 Mt | Bottlenecks bind early; gas fills most of the gap, so emissions rise |
| AI bust | Boom, then additions stop in 2030 | 10.4% (2027) | ~135 dollars | 197 Mt | Plants ordered for the boom arrive after it ends, so the margin overshoots well above target |
| Bust, planners learn | Bust plus adaptive forecasting | 10.4% (2027) | ~135 dollars | 197 Mt | Learning barely helps: errors only show five years later, after the money is committed |
| Fast grid reform | Queue 30, turbines 8, transmission 2 GW/yr | 13.3% (2028) | ~143 dollars | 309 Mt | Clearing bottlenecks lifts reliability, but new transmission adds wires costs |
| Clean push | Credits restored, no tariff, queue 24, long-duration storage 50% | 12.2% (2028) | ~140 dollars | 260 Mt | Cleaner at about the same bill; doesn't solve the near-term crunch alone |
| Political backlash | 5 GW/yr, optimism ×1.5, elections on, 6.5% rates | 9.8% (2028) | ~146 dollars | 383 Mt | Higher rates plus policy whiplash make capital-heavy clean resources costlier |
| Shield households | Large-load tariff, 30% flexible data centers, 20% utility-owned | 12.5% (2028) | ~131 dollars | 325 Mt | Cost allocation moves the household bill more than most supply levers |
| Connect everything | Boom with no hookup gate | 6.9% (2040) | ~155 dollars | 423 Mt | Connecting load regardless of supply pushes reliability into danger and lifts bills |

A good order for a talk:
1. Current path, to set the baseline.
2. AI boom, then Connect everything, to show what the hookup gate is protecting.
3. AI bust, to show overshoot.

4. Fast grid reform and Clean push, as the supply-side answers.
5. Shield households, as the who-pays answer.
6. Political backlash, to show how affordability feeds back into policy and capital costs.
After each, point at the loop table to show which loop changed.

## Limits, tough questions and a glossary
The model is built to compare scenarios and expose feedback loops. It isn't a forecast, and its strongest defense is being clear about that.
What it doesn't do No calibration to history. Starting values approximate a PJM-sized region, but nothing is fitted to past data.
No hourly dispatch. Storage, solar and wind are judged by annual energy and peak credit. Energy-limited storage and B2 saturation are only approximated.
Neighbors are a proxy. They are not regions with their own fleets.
One household. There are no separate low-income or commercial classes.
No national gas market. Gas prices react only to regional burn.
Fixed vocabulary. Changes can only touch the 18 listed targets.
Tough questions and honest answers "Is 11.9% a prediction?" No. It's the shock-free central run of a stylized model. Look at the band, the 40-run range and how results move between scenarios, not the decimal.
"Why is the capacity price always near the cap?" Because forecasts are optimistic and the cap sits below the cost of a new gas plant. That mirrors the debate around PJM's recent auctions, and it's why merchants under-build here.
"Aren't data centers paying more than their share already?" Under energy-based allocation they often do, because of their high load factor. The real cost shift is grid upgrades and higher capacity prices for everyone. The tariff toggle lets you see both effects.
"Why do bills rise even when reliability recovers?" Rate base accumulates, wires costs grow, and customers leaving the grid spread fixed costs over fewer people. These outlast the shortage.
"How do I know the structure isn't broken?" The seven plausibility tests re-run on every change, and the loop table shows what each mechanism contributes.

"What would change the conclusions most?" Usually data center growth, forecast optimism, turbine supply, the price cap and the tariff toggle. Use goal seek to find the setting that meets a target.
### Glossary

| Term | Meaning |
|---|---|
| Accredited capacity | Nameplate × capacity credit: what a resource counts for at peak |
| Capacity credit (ELCC) | The share of a resource's nameplate that reliably helps at peak |
| Reserve margin | Accredited supply ÷ peak load − 1; target 15%, danger below 8% |
| Forward margin | The same, expected three years ahead; sets the capacity price |
| CONE | Cost of new entry: what a new gas plant needs per MW-day to break even |
| Capacity price | Payment for being available at peak, per MW-day |
| LCOE | Levelized cost: lifetime cost per MWh produced |
| Capture rate | The share of the average energy price a wind or solar farm actually earns |
| Curtailment | Wind and solar output thrown away because the grid can't use it |
| Rate base | Utility plant value on which customers pay a return |
| Large-load tariff | A rate that makes very large customers carry the costs they cause |
| Tolerance | Public willingness to accept rising costs, 0–100 |
| Stock and flow | A stock is an amount (GW installed); a flow changes it (GW a year) |
| Reinforcing / balancing loop | A loop that amplifies change / one that pushes back against it |
| Central run | The run with no random shocks; drives the headline |
| Uncertain runs | 40 runs with varied assumptions and shocks; drive the bands |

