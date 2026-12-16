# Changelog

Release notes for each version are also published on the
[GitHub releases page](https://github.com/Gyran/hacs_helgebiblioteken/releases).

## 0.7.4

- The loans card now matches the reservations card: bold title, author, labeled due date and renewals left, and a highlighted "Försenad" badge on overdue loans.

## 0.7.3

- A single rejected login no longer asks you to log in again. Only an explicit "wrong personnummer/PIN" message from Arena, or three rejected logins in a row, starts reauthentication. Other failures retry at the next refresh.
- Log in again up front when the Arena session has been idle for 20 minutes, instead of first loading a page that says "not logged in". This removes the hourly "Session expired" warnings.

## 0.7.2

- Keep showing the last known loans and reservations when a refresh fails, instead of marking all entities unavailable.
- The "Last Update" sensor now keeps showing the time of the last successful refresh.

## 0.7.1

- Add downloadable, redacted diagnostics for bug reports.
- Add release workflow that publishes a GitHub release from a version tag.
- Use a minimum version for beautifulsoup4 so hassfest validation passes.

## 0.7.0

- Fix Lovelace card loading and match Arena's current account pages.
- Marketplace support and hardening.
