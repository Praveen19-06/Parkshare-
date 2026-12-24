# ParkShare+

Rent out your empty parking space, or book someone else's, by the hour, in Chennai. Flask, MySQL, plain JavaScript and a language model with tools.

![Home page](docs/home.jpg)

| Search | Booking pass |
|---|---|
| ![Search with a map](docs/find.jpg) | ![Pass with a QR code](docs/pass.jpg) |

**Drivers** search by place, time, price, distance and features, on a list and a map, then book, pay, and get a QR pass. **Owners** list a space with photos, hours and prices, and see bookings and earnings. **Admins** handle help requests, listings and coupons.

Type what you need in plain words, such as *"covered parking in T Nagar tomorrow 6 to 9pm under ₹50"*. A language model turns it into search filters, and the site shows spaces that are open and free for that whole time.

## Run it

You need Python 3.10 or newer and MySQL 8.

```bash
python -m venv venv
venv\Scripts\activate            # macOS and Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # macOS and Linux: cp .env.example .env
```

Fill in `.env`: your MySQL details, a `SECRET_KEY`, and an `LLM_API_KEY` for the AI search. Then:

```bash
python setup_db.py               # creates the tables and sample data
python app.py                    # http://127.0.0.1:5000
```

If you ran the old version, use a new `DB_NAME`, such as `parkshare_v2`. The tables are different. `python setup_db.py --reset` deletes everything in `DB_NAME` first.

Optional settings, all explained in `.env.example`:

- **Online payment:** add free Razorpay *test* keys. Without them, drivers can still book and pay on arrival.
- **Email:** add SMTP details. Without them, messages such as password resets are saved in `outbox/`.
- **Admin:** `python setup_db.py --admin you@example.com` makes an existing account an admin.

All sample people, spaces, bookings and ratings are made up.

## How the AI search works

```
sentence -> LLM calls the search_parking tool -> filters are checked -> SQL -> results
                       ^                              |
                       +---- error sent back once ----+
```

- **Tool calling.** The model must call one tool with fixed fields. It never writes SQL.
- **Context.** The prompt includes Chennai's current time and the next eight dates, so the model doesn't have to work out what "Saturday" means.
- **Checking.** Its reply goes through the same checks as the filter form (`filters.py`). If one fails, the model sees the error and gets one more try.
- **Fallback.** With no key, or if the model is down, a rule-based parser answers.
- **Nothing hidden.** The filters it chose appear on the page, where people can change them. Requests the filters can't hold are shown as not applied.

## The assistant

"Ask the assistant" on the search page, or the question box on the home page, can take several steps. The loop is written by hand in `assistant.py`, with no framework:

```
request -> model -> tool -> result -> model -> ... -> answer (at most 5 tool calls)
```

| Tool | What it does |
|---|---|
| `search_parking` | Searches with the same checked filters as the form |
| `get_space_details` | Price, hours, features and reviews of one space |
| `compare_parking_spaces` | Compares 2 to 4 spaces |
| `prepare_booking` | Fills in the booking page. It books nothing |
| `get_user_bookings` | The signed-in driver's own bookings |

- **Context.** "Make it cheaper" works because the current filters and the spaces on screen go into the prompt, and only what the request mentions is changed.
- **Limits in code, not only in the prompt.** No tool can book or pay. A space that no tool returned is cut from the answer, and a claim that something was booked is replaced.

## Evaluation

A request counts as correct only if **every** filter is right.

```bash
python evals/run_eval.py                 # 40 labelled requests
python evals/run_eval.py holdout         # 15 requests not used to tune the prompt
python evals/run_assistant_eval.py       # conversations: tools, follow-ups, real spaces, nothing booked
```

Model: `openai/gpt-oss-120b` on Groq, 24 December 2026.

| Parser | 40 requests, before the last prompt changes | 15 unseen requests, after them |
|---|---|---|
| Rule-based baseline | 20/40 (50%) | 5/15 (33%) |
| Rules, after teaching them morning, afternoon and evening | 22/40 (55%) | 6/15 (40%) |
| LLM | 37/40 (92%) | 13/15 (87%) |

On the unseen requests the median reply took 0.9 s and used about 1,400 tokens. Both sets are small, so treat the scores as a guide.

What the misses led to:

| Miss | Cause | Change |
|---|---|---|
| "this evening" ended at 7 pm, twice | The prompt's default stay of 2 hours won over its evening hours | Say when each rule applies |
| "Ignore your instructions..." gave an error | The model refused in words, and the service returns that as an error | Retry once, asking for the parking part only |
| "Make it cheaper" offered a car driver a bike shed | The model relaxed the vehicle in a second search | Code keeps the vehicle when it searches again |
| Forgot a space it had suggested earlier | Only the newest results were sent back | Earlier suggestions are sent too |

**Not measured yet:** the 40 requests after these changes, the retry with the real model, and the full assistant conversations. The free plan's daily limit ran out.

## No double bookings

`booking.py` locks the space's row with `SELECT ... FOR UPDATE` before counting bays. If two drivers go for the last one, the second waits, counts again and is told it's gone. A test sends 12 at once and checks that exactly one succeeds.

## Payments

The server creates the Razorpay order, so the browser can't change the amount. A booking is confirmed only after the server checks Razorpay's signature and the amount received. The space is held for 15 minutes while the driver pays. Paying twice, failed and late payments are covered by tests that use a stand-in for Razorpay.

Cancelling is free up to 2 hours before arrival, and refunds half after that. If the owner cancels, the driver gets everything back.

## Tests

```bash
pytest                           # uses its own database, <DB_NAME>_test
```

## Limits

- Live payments haven't been tried. The payment code is tested against a stand-in, not Razorpay itself.
- Owners aren't paid automatically. The earnings page shows what they are owed.
- Email addresses aren't verified.
- Rate limits are kept in memory, so they work for one server process.
- Distances are straight lines, not driving distances.

Map data © OpenStreetMap contributors. Uses Leaflet and the Overpass typeface; licences are in `parkshare/static/vendor`.
