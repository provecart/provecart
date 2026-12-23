# Portage: optional ProveCart monitoring pilot

Monitor client 1.1.0.

The initial pilot observes an explicitly opted-in operator's native UCP
checkout. It covers one direct merchant, one product, a one-time purchase,
USD or EUR and UCP version 2026-08-25. Portage retains all native buyer
approvals, spend limits, checkout and settlement controls. The pilot adds
transaction-conformity observations using the public ProveCart API.

## 1. Register once

Copy the [checkout-guard client directory](../tools/checkout-guard/) into
your trusted host. The monitoring client uses Ruby and Python standard
libraries. Create a private state directory and use an existing ProveCart
key or register with the setup helper.

```sh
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
files. It reuses the saved account. If enrollment itself fails before a key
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

At the trusted native checkout hook after approval and quote reconciliation,
submit the host's immutable checkout snapshot and existing independently
created buyer mandate. The following call uses host-supplied variables and
requires the maintainer to connect them to Portage's native checkout flow.

```ruby
require_relative "portage_monitor"

observation_status = ProveCartPortageMonitor.submit(
  socket_path: File.join(Dir.home, ".local/state/provecart-portage/observer.sock"),
  state: native_confidence_state,
  checkout: native_ucp_checkout,
  mandate_id: buyer_authorized_mandate_id,
  attempt_id: opaque_approval_and_proposal_id,
  owner_enabled: owner_has_opted_in,
  native_approved: native_buyer_approval_is_current,
  complete_one_time_direct_sale: native_evidence_is_complete
)
# Continue using Portage's existing checkout and buyer-approval logic.
# Record observation_status with existing native telemetry outside checkout.
```

Create the mandate from the buyer's original confirmed requirements before
evaluating the merchant cart. Use an opaque attempt ID unique to the exact
approved proposal and approval generation. Reuse it for retries of that
same observation. Generate a fresh ID for a corrected cart or renewed
approval. Preserve separate native settlement identifiers.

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
