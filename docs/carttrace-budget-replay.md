# CartTrace-100k price-limit replay (exploratory)

**December 20, 2026.** We ran a small offline price-dimension evaluation of ProveCart's rules-only verifier using the independently published [CartTrace-100k dataset](https://huggingface.co/datasets/generalmachines/CartTrace-100k) from General Machines (CC BY 4.0). The dataset contains simulated stores, shoppers and checkout journeys. The projects are independent and no partnership or endorsement is implied.

## Scope

We retrieved the first 100 rows of the `messages` configuration, `validation` split, at offset 0 from the Hugging Face dataset viewer. Eight journey records (four distinct shopper tasks) met this initial filter:

- The opening shopper request had an explicit dollar spending ceiling (wording such as “spend up to”, “budget … is”, “spend no more than”, or “under … all in”).
- A proposed final cart in USD was present, with line quantities and prices consistent with its subtotal and a total at least as large as that subtotal.

We compared the initial stated spending ceiling to the recorded final total in integer cents. We replayed the price dimension through an isolated local verifier with model calls disabled. Combined non-merchandise charges were represented as an aggregate amount for arithmetic. No shopping agent was run and no payment was attempted.

## Observations

| Price-limit outcome | Journey records |
| --- | ---: |
| Within the initial ceiling | 7 |
| Above the initial ceiling | 1 |
| Price decision agrees with the arithmetic comparison | 8 of 8 |

In the above-ceiling case (`ep-89b173add533`), the initial cap was $30.00 and a recorded quote totaled $30.82 ($22.99 merchandise, $5.99 delivery, $1.84 tax). The verifier flagged the ceiling violation and returned BLOCK.

This evaluation covers the **price dimension only**. The budget-only mandate did not establish a complete authorized product, delivery or compatibility contract. Other verifier dimensions may stop a cart even when the price is within the ceiling. We did not score overall CartTrace outcomes, later shopper consent, user satisfaction, or production purchase success. Some tasks recur across journeys, and this small convenience sample does not establish population-level accuracy.

Source attribution: General Machines, [CartTrace-100k (CC BY 4.0)](https://huggingface.co/datasets/generalmachines/CartTrace-100k), [public replay repository](https://github.com/generalmachines/cartTrace-100k). The input snapshot was fetched December 20, 2026. No private shopper records, private verifier source, or raw trace contents are included here.

Building a shopping agent? [Try one buyer-authorized live check with ProveCart's free tier](one-cart-challenge.md).
