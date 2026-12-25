# Own standards on three fictional companies

Three notebooks, run in order, test "bring your own standard" end to end with two independent roles,
and a fourth measures how much the outcome varies between runs:

1. **Generate** (writer role): a model writes the documents of three fictional companies from a plan
   written by hand, with a versioned prompt; the gold answers come from the plan.
2. **Scan via the API** (scanner role): the product's own API imports the customer's norm document,
   sets the scope and scans each company five times, each run in a fresh workspace.
3. **Compare**: accuracy against the gold answers and run-to-run agreement per company.
4. **Variance**: five or more runs per pack on the same inputs (the framework sets and the three
   companies): which requirements keep their state, which planted contradictions are found every time,
   and which step varies.

Everything here is synthetic: the companies, their documents and the standard (the fictional Nordkade
baseline in `eval/own-standard/`). How to run: `docs/how-to/own-standards-lab.md`.
