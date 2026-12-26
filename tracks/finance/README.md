# Finance track: money that never loses a cent

> **The language on one page:** [Fuji on one page](../../docs/reference.md) has all
> the syntax (variables, functions, `type`, `Result`, tests, units) with examples
> that run. Keep it open on the side.

In almost every language, `0.1 + 0.2` gives `0.30000000000000004`. In a payment system,
that leftover becomes a difference at closing time. `fuji.finance` keeps money in whole
cents and stops when a calculation makes no sense, the same way Fuji already stops when
you add meters and seconds.

```fuji
import fuji.finance as fin

let bill = fin.money("100.00", "USD")
print(bill.split(3))                        // [US$ 33.34, US$ 33.33, US$ 33.33]
print(fin.rate(1.99, "month").to("year"))   // 26.675055% per year

print(bill + fin.money(10, "EUR"))          // stops with an error: USD and EUR
```

Money, rates, loans and the ledger work in any of the five currencies. The documents,
instant payments, bank slips and business days are **Brazilian**: CPF, CNPJ, Pix, boleto
and the national bank calendar.

## What is here

| File | What it is |
|---|---|
| `examples/digital-account.fj` | A service with deposits, transfers and reversals. A request that arrives twice doesn't pay twice, and nobody spends what they don't have. |
| `examples/loan.fj` | Fixed installments with due dates on business days, the real cost with a fee and a late installment. |
| `examples/billing.fj` | Checks CPF and CNPJ, creates and reads a Pix code and reads a boleto. |
| `examples/finance_tests.fj` | 9 native tests. |

```bash
fuji examples
cd fuji-examples
fuji tracks/finance/examples/digital-account.fj
fuji --test tracks/finance/examples
```

## What exists

**Money**

| Function | What it does |
|---|---|
| `money(v, "USD")`, `cents(1050, "USD")`, `reais(v)` | Creates it. Takes `"1,234.56"`, `"1234.56"`, whole numbers and numbers with up to 2 decimals. Currencies: BRL (the default), USD, EUR, GBP and JPY |
| `read_money(text, "USD")` | The same, for what came from outside: `Ok` or `Err`. Refuses `"1.234"`, which can be read two ways |
| `+` `-` `<` `==`, `* whole number` | Only between money of the same currency |
| `v.split(3)`, `v.allocate([70, 20, 10])` | Parts that add up to the total |
| `v.times(1.05)`, `v.percent(10)`, `v.convert("BRL", 5.43)` | Round to the cent. The last value chooses how: `"even"` (default), `"up"` or `"truncate"` |
| `v.cents`, `v.decimal`, `v.currency` | To store in a database or send through an API |
| `total(list)` | Total of a list |

**Interest**

| Function | What it does |
|---|---|
| `rate(2, "month")` | A rate with a period: `"month"`, `"year"` or `"business day"` (252 per year). `.to("year")` gives the equivalent one |
| `simple_interest(v, rate, n)`, `compound_interest(v, rate, n)` | The value at the end |
| `price(v, monthly_rate, n)`, `sac(v, monthly_rate, n)` | List of installments: fixed installments (`price`) or fixed principal (`sac`). The last one settles the cents |
| `total_cost(received, date, payments)` | Total effective cost per year |
| `late_fee(v, 2, 1, days)` | 2% fine and 1% per month, counted by day |
| `cdi(v, yearly_rate, 100, days)` | Gross return of X% of the CDI, Brazil's interbank rate, with the rate standing still |

**Brazilian documents, Pix and boleto** (return `Ok` or `Err`)

| Function | What it does |
|---|---|
| `cpf(text)`, `cnpj(text)` | Checks and formats the tax ID of a person or a company. The new CNPJ with letters already works |
| `mask(text)` | `***.982.247-**`, for screens and logs |
| `pix_key(text)` | Says the kind and returns the key in the Pix format |
| `pix_code(key, name, city, value, id)` | The static Pix code (the text behind the QR code) |
| `read_pix(text)` | Opens the code, static or dynamic, and checks if it was changed |
| `boleto(text)` | Value, due date and bank, from the typed line or from the barcode |

**Business days** (dates as `"YYYY-MM-DD"`)

`holidays(year)`, `is_business_day(date)`, `next_business_day(date)`,
`add_business_days(date, n)` and `business_days(from, until)`. These are the national
holidays on the ANBIMA list, checked for the years 2025 to 2027.

**Ledger**

| Function | What it does |
|---|---|
| `ledger()`, `open_ledger("ledger.jsonl")` | A ledger in memory or saved to a file |
| `ledger.account(name, kind, can_go_negative, currency)` | `asset`, `liability`, `equity`, `income` or `expense`. A customer's balance is a liability. The last two values are optional |
| `ledger.post(id, description, debits, credits)` | Debits and credits have to match |
| `ledger.transfer(id, from, to, value)` | Between two accounts on the same side |
| `ledger.reverse(id, new_id, reason)` | Undoes without erasing |
| `ledger.balance(name)`, `ledger.statement(name)`, `ledger.trial_balance()`, `ledger.has_account(name)` | Queries |
| `ledger.check()`, `ledger.seal` | Rebuilds the whole ledger. The seal is the hash of the last line |

Repeating an `id` with the same data returns `Ok` without posting again. In the file,
each line goes to disk before it counts and carries the hash of the previous one.

## What it doesn't do

- **It doesn't talk to a bank.** It doesn't send Pix, register a boleto or check a balance.
  That needs a contract and the API of an authorized institution.
- **It doesn't say whether something is real.** A CPF can be mathematically right and not
  exist. A fake Pix code or boleto also passes the digit check: who really gets the money
  is what the bank shows before you confirm.
- **The CNPJ with letters has a gap that comes from the official rule:** swapping `A` for
  `6`, for example, gives the same check digits. Check the company name too.
- **It doesn't calculate taxes** and doesn't check whether a contract is within the law.
- **It doesn't know state or city holidays.**
- **The ledger is for one program at a time** and rebuilds everything when it opens. It is
  good for prototypes, internal tools and learning; bank volume needs a database.
- **The hash shows an edit in the middle of the file, not someone who rebuilt the whole
  file.** Keep `ledger.seal` somewhere else and check with `ledger.check(seal)`.
- **Nobody from outside has audited it.** Before using it with real money, ask for a review.
