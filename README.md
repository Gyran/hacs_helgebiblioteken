# Helgebiblioteken

![Helgebiblioteken logo](custom_components/helgebiblioteken/brand/logo.png)

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz)
[![Release](https://img.shields.io/github/v/release/gyran/hacs_helgebiblioteken)](https://github.com/gyran/hacs_helgebiblioteken/releases)
[![Lint](https://github.com/gyran/hacs_helgebiblioteken/actions/workflows/lint.yml/badge.svg)](https://github.com/gyran/hacs_helgebiblioteken/actions/workflows/lint.yml)
[![Validate](https://github.com/gyran/hacs_helgebiblioteken/actions/workflows/validate.yml/badge.svg)](https://github.com/gyran/hacs_helgebiblioteken/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/github/license/gyran/hacs_helgebiblioteken)](LICENSE)

A Home Assistant custom integration for HelGe-biblioteken that allows you to track your library loans, reservations, and due dates.

## Features

- Track active library loans and reservations
- Monitor loan and reservation counts
- View next loan expiry date
- Binary sensors for overdue loans, loans due soon, and reservations ready for pickup
- Custom Lovelace cards for loans and reservations
- Renew loans from Home Assistant or the loans card
- Manual refresh button
- Reauthentication flow and downloadable diagnostics for bug reports
- Automatic updates every hour

<!-- ha-marketplace:exclude-start -->
## Installation

Requires Home Assistant 2026.11 or newer.

### Marketplace (Recommended)

1. In Home Assistant, go to **Settings → Marketplace**
2. Search for "Helgebiblioteken" and install it
3. Restart Home Assistant

If it is not listed yet, add it from its link: in **Settings → Marketplace**, select **Add from link** (upper right), enter `gyran/hacs_helgebiblioteken`, select **Add**, then open it in the list and install it. The Marketplace asks you to connect GitHub the first time you add a repository this way.

### Manual Installation

1. Download the latest release
2. Copy the `custom_components/helgebiblioteken` folder to your Home Assistant `custom_components` directory
3. Restart Home Assistant

<!-- ha-marketplace:exclude-end -->

## Configuration

1. Go to Settings → Devices & Services
2. Click "Add Integration"
3. Search for "Helgebiblioteken"
4. Enter your HelGe-biblioteken username and password
5. Complete the setup

## Lovelace Cards

The integration registers the cards as dashboard resources. They show up in the card picker.

- Loans card: **type** `custom:helgebiblioteken-loans-card`, **entity** `sensor.helgebiblioteken_loan_count`
- Reservations card: **type** `custom:helgebiblioteken-reservations-card`, **entity** `sensor.helgebiblioteken_reservation_count`

After an update, the Android companion app can keep the old frontend. In the app: **Settings → Companion app → Troubleshooting → Reset frontend cache**, then force-stop and open the app again.

YAML-mode dashboards cannot be updated from storage. Add the resources yourself:

```yaml
lovelace:
  resources:
    - url: /helgebiblioteken/helgebiblioteken-loans-card.js?v=0.7.2
      type: module
    - url: /helgebiblioteken/helgebiblioteken-reservations-card.js?v=0.7.2
      type: module
```

Example:

```yaml
type: custom:helgebiblioteken-reservations-card
entity: sensor.helgebiblioteken_reservation_count
```

## Services

### `helgebiblioteken.refresh`

Manually refresh account data for all configured accounts or a specific account.

**Service Data:**
- `entry_id` (optional): The config entry ID to refresh. If not provided, all entries will be refreshed.

### `helgebiblioteken.renew_loan`

Renew one loan by loan ID from the loan list attributes.

**Service Data:**
- `loan_id` (required)
- `entity_id` (optional): Helgebiblioteken sensor used to resolve the integration instance
- `entry_id` (optional)

### `helgebiblioteken.renew_due_soon`

Renew renewable loans that are overdue or due within the selected number of days.

**Service Data:**
- `days` (optional, default `3`)
- `entity_id` (optional)
- `entry_id` (optional)

## Entities

The integration creates the following entities:

- `sensor.helgebiblioteken_loan_count` - Number of active loans
- `sensor.helgebiblioteken_reservation_count` - Number of active reservations
- `sensor.helgebiblioteken_next_loan_expiry` - Date of the next loan expiry
- `sensor.helgebiblioteken_last_update` - Last update timestamp (diagnostic)
- `binary_sensor.helgebiblioteken_loans_overdue` - On when at least one loan is overdue
- `binary_sensor.helgebiblioteken_loans_due_soon` - On when at least one loan is due soon
- `binary_sensor.helgebiblioteken_reservations_ready_for_pickup` - On when at least one reservation is ready for pickup (`next_pickup_expiry_date` attribute = earliest pickup deadline)
- `button.helgebiblioteken_refresh` - Button to manually refresh account data

## Automations

Example notification when a reservation is ready for pickup:

```yaml
automation:
  - alias: Bibliotek - reservation ready for pickup
    triggers:
      - trigger: state
        entity_id: binary_sensor.helgebiblioteken_reservations_ready_for_pickup
        to: "on"
    actions:
      - action: notify.notify
        data:
          title: Bibliotek
          message: >-
            {% set ready = state_attr('binary_sensor.helgebiblioteken_reservations_ready_for_pickup', 'reservations') %}
            {% if ready %}
            {{ ready | length }} reservation(er) att hämta:
            {% for item in ready %}
            - {{ item.title }} (löpnummer {{ item.pickup_number }}, hämtas senast {{ item.pickup_expiry_date }})
            {% endfor %}
            {% else %}
            Du har en reservation redo att hämtas.
            {% endif %}
```

Example notification when loans are due soon:

```yaml
automation:
  - alias: Bibliotek - loans due soon
    triggers:
      - trigger: state
        entity_id: binary_sensor.helgebiblioteken_loans_due_soon
        to: "on"
    actions:
      - action: notify.notify
        data:
          title: Bibliotek
          message: Du har lån som snart går ut.
```

## Support

- [Issue Tracker](https://github.com/gyran/hacs_helgebiblioteken/issues)
- [Documentation](https://github.com/gyran/hacs_helgebiblioteken)

## Brand & logo

Icons and logos live in [`custom_components/helgebiblioteken/brand/`](custom_components/helgebiblioteken/brand/). Home Assistant **2026.3+** loads them automatically (see [brand images](https://developers.home-assistant.io/docs/core/integration/brand_images)).

They are generated from the **official** HelGe assets on Axiell’s CDN (square + wide logo). Details and refresh steps: [`brand/README.md`](custom_components/helgebiblioteken/brand/README.md).

To **re-download and resize** after upstream changes:

`uv pip install --python .venv-ha/bin/python -r scripts/requirements-brand.txt` then `.venv-ha/bin/python scripts/generate_brand_images.py`

## Development

Requires [uv](https://docs.astral.sh/uv/) (`brew install uv`).

```bash
scripts/setup         # create .venv-ha (Home Assistant + ruff)
scripts/develop       # run Home Assistant on http://localhost:8123 with ./config
scripts/lint          # format and fix in place
scripts/lint --check  # read-only, same as CI
scripts/test          # pytest in its own .venv-test
```

Releases: `bin/release X.Y.Z` opens a release PR that bumps the manifest; after merging, `bin/release --tag X.Y.Z` tags main (tags have no `v`) and the Release workflow publishes it.

## License

This project is licensed under the MIT License.
