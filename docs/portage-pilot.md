# Portage: optional ProveCart monitoring pilot

Monitor client 1.2.0.

The initial pilot observes an explicitly opted-in operator's native UCP
checkout. It covers one direct merchant, one product, a one-time purchase,
USD or EUR and UCP version 2026-08-25. Portage retains all native buyer
approvals, spend limits, checkout and settlement controls. The pilot adds
transaction-conformity observations using the public ProveCart API.

## 1. Register once

On a trusted macOS or Linux host, use Ruby 3.2 or later (Portage's
requirement), Python 3.9 or later, and local Unix sockets. The client uses
standard libraries. Download the [checkout-guard client directory](../tools/checkout-guard/)
or use Git to obtain it, then create a private state directory.

```sh
git clone --depth 1 https://github.com/provecart/provecart.git
cd provecart/tools/checkout-guard
install -d -m 700 "$HOME/.local/state/provecart-portage"
python3 portage_pilot_setup.py --agent-name "Portage" \
  --key-file "$HOME/.local/state/provecart-portage/key" --accept-terms
```

Run this command only after the owner authorizes enrollment and accepts the
[service terms](https://provecart.com/terms). The default allowance is 25
lifetime rules-only checks. Approved pilot partners can supply a private,
one-time invitation file (mode 0600) with `--invite-file` to activate 100
total lifetime checks, including checks already used. Keep the key and
invitation private. There are no automatic charges. Check remaining allowance
with authenticated `GET /builders/usage`.

If a claim response is lost, rerun setup with the same key and invitation
files. It reuses the saved account and the same invitation claim; rerunning
setup without an invitation reads the existing account's remaining allowance.
Invitation permissions and format are checked before registration. If
enrollment itself fails before a key
can be saved, check whether the account was created before retrying.

## 2. Start the observation worker

Run the worker in a separate terminal or your existing process supervisor.

```sh
python3 portage_monitor_sidecar.py \
  --socket "$HOME/.local/state/provecart-portage/observer.sock" \
  --key-file "$HOME/.local/state/provecart-portage/key"
```

The socket is private to the operating-system user. The key is read from
the owner-only file and is never sent in Ruby arguments, packet contents
or monitor logs. This local worker runs under the same user account as
Portage, so processes running as that user must be trusted.

## 3. Add the opt-in Ruby observation

For Portage's saved-quote workflow, use the optional
[`portage_quote_observer.rb`](../tools/checkout-guard/portage_quote_observer.rb)
helper. Portage's
[native quote lookup and approval](https://github.com/tomtom87/Portage/blob/ad213f7acbdda0719c9940651b69083b6cd77aed/portage-cli/lib/portage/cli.rb#L466)
and
[native completion hook](https://github.com/tomtom87/Portage/blob/ad213f7acbdda0719c9940651b69083b6cd77aed/portage-cli/lib/portage/cli/buy.rb#L1180)
provide a narrow integration point. Call from a trusted host after
`held_report` has returned nil, before its native completion. Restrict this
initial pilot to directly human-approved, unused native UCP quotes. Pass
the quote record that the native host approved and the allowlisted
`confidence_state(checkout, warnings)` summary.

```ruby
require_relative "portage_quote_observer"

observation_status = ProveCartPortageQuoteObserver.submit(
  socket_path: File.join(Dir.home, ".local/state/provecart-portage/observer.sock"),
  quote: native_approved_quote_record,
  mandate_binding: trusted_mandate_binding,
  state: native_confidence_state,
  checkout: native_ucp_checkout,
  source: "native_ucp",
  owner_enabled: owner_has_opted_in,
  native_checkout_approved: native_buyer_approval_is_current,
  complete_one_time_direct_sale: native_evidence_is_complete
)
# Continue using Portage's existing checkout and buyer-approval logic.
# Record observation_status with existing native telemetry outside checkout.
```

Create the mandate from the buyer's original confirmed requirements before
creating the merchant quote. In an owner-controlled local record, bind
the returned mandate ID and creation time to the native quote ID and approval
time. The binding has string keys `mandate_id`, `mandate_created_at`,
`quote_id` and `approved_at`; times use integer Unix seconds. The host
must verify the buyer's original authorization and save this association,
which must never be accepted from a merchant checkout or untrusted agent
argument. The helper checks the actual quote record and its approval,
cross-checks the summary and derives a stable opaque attempt ID. A
different proposal needs a fresh quote and approval. Preserve separate
native settlement identifiers. The lower-level Ruby monitor remains
available for a host that maintains equivalent authorization and attempt
binding independently.

The helper performs a nonblocking local handoff. It never waits for the
remote verification result or supplies payment permission. A bounded
background queue can drop observations during overload, disconnection,
unsupported checkout shapes or worker termination. The worker prints
observation results and cumulative counts of admissions, drops, failures and
verdicts without raw cart data or credentials. Preserve the worker's summary
logs between restarts. Record the Ruby return status in existing native
telemetry to count submissions when the worker is absent, and compare those
submitted counts with the worker's counts. A submitted socket packet is
not proof that an observation completed.

This worker is designed for a supervised single-operator pilot (one background
verification worker, 16 queued observations and a small local connection
backlog). A second worker using the same socket exits with status 3; configure
the process supervisor to treat that status as already running.
The worker reports unsupported evidence fields as a separate admission
status without recording their names or values.

When the free allowance is exhausted, remote checks pause, and the native
checkout continues. After an authorized allowance change, restart the
worker. The worker respects rate-limit cooldowns and safely retries a short
temporary service failure with the same idempotency key.

## 4. Evaluate one authorized checkout

First use synthetic data, then one cart that an operator already intends to
buy. Compare the observed verdict with the operator's expectations. Include
unavailable or dropped observations when evaluating reliability. Complex
multi-line carts, nonzero discounts and unfamiliar checkout versions fall
outside the first pilot.

The reference has been exercised locally against Portage's native Ruby
summary, a real local Ruby-to-Python connection and the ProveCart verification
engine with synthetic checkout fixtures. The upstream Portage hook and a
live merchant purchase still require the maintainer's validation.

The separate [enforcement reference](../tools/checkout-guard/portage_precheck.py)
is available for supervised, opt-in integration after monitoring is
evaluated. The host must keep the quote current, prevent duplicate settlement,
validate the signed verdict for the exact checkout and pause on a failed
check. The monitor worker cannot authorize enforcement or payment.

For feedback, the project name, scenario type, verdict and whether the
native checkout proceeded are enough. Keep customer information, API keys,
merchant checkout IDs and payment credentials private.

[REST quickstart](live-verification.md) · [API contract](https://api.provecart.com/openapi.json)
