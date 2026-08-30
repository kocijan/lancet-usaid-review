# IHME GBD Cause-Specific Data Retrieval — Findings

## Summary

The core unblock for the disaggregated (cause-specific) analysis was retrieving
IHME Global Burden of Disease (GBD) mortality estimates for Tuberculosis,
HIV/AIDS, and Malaria — the same source as the existing all-cause file
(`IHME-GBD_2021_DATA-a7aeb2d1-1.csv`). After exhaustive investigation, **programmatic
retrieval of raw GBD cause-specific estimates is not possible without a
registered IHME account**, and the data is **non-redistributable** under IHME's
data-use terms. This document records exactly what was tried and why, so the
project's use of WHO Global Health Observatory data as a substitute is fully
justified and so future contributors do not repeat the same dead ends.

## What was tried

### 1. The existing pipeline's source
The all-cause file came from the **IHME GBD Results Tool**
(https://vizhub.healthdata.org/gbd-results/), delivered as an email-attached
CSV after building a query in the web UI. There is no documented public REST
API; delivery is asynchronous by email and tied to a registered session.

### 2. Undocumented JSON endpoints (ddf-utils `IHMELoader`)
The `ddf_utils` library (https://github.com/semio/ddf_utils) reverse-engineered
an undocumented IHME query flow against `vizhub.healthdata.org`. Key endpoints:

- Metadata (no auth, **still working**):
  - `https://vizhub.healthdata.org/gbd-results/php/metadata/` — returns cause/age/sex/location/version IDs
  - `https://vizhub.healthdata.org/gbd-results/php/version/` — returns available GBD rounds

  We used these to confirm the relevant cause IDs for the current round
  (GBD 2023, version id `8352`):
  - `297` Tuberculosis, `298` HIV/AIDS, `345` Malaria, `294` All causes
  - measure `1` Deaths, metric `1` Number, age `22` All ages, sex `3` Both

- Query submission (the `download.php` endpoint): **DEAD**
  - `https://vizhub.healthdata.org/sites/all/modules/custom/ihme_query_tool/gbd-search/php/download.php`
  - Returns **HTTP 404** ("404 page not found"). The old asynchronous
    "submit query → poll for a task hash → download from s3.healthdata.org"
    flow used by `ddf_utils` no longer exists. The site was rebuilt for GBD 2023.

### 3. Current GBD Results Tool (browser)
We drove the live GBD Results Tool in an isolated browser. Findings:

- The tool now serves **GBD 2023** only (the all-cause file in this repo is GBD 2021; the current portal no longer exposes the 2021 round as a downloadable query target).
- A **"Sign in"** button is present and downloads require a registered account:
  *"To download estimates and access other features, please register and sign in."*
- **Cloudflare bot protection** (Turnstile "Verify you are human") intercepts
  automated traffic before any query can be submitted.

Because the cloud browser has no saved sessions and we do not have the user's
IHME account credentials, authenticated retrieval is impossible from this
environment. Per the task's connector rules, we do not log into a personal
account without explicit user-provided credentials.

### 4. GHDx direct file downloads
GHDx catalog records allow direct file downloads **only after sign-in**; bulk
files too large for a catalog record are placed in an IHME cloud folder behind
the same auth wall. No unauthenticated bulk download path exists for GBD 2021
cause-specific death counts.

## Why not redistribute
Even with credentials, IHME GBD estimates are governed by a non-commercial
data-use agreement that prohibits redistribution. Committing raw GBD CSVs into
a public GitHub repo would violate those terms, which is why the all-cause file
was provided out-of-band rather than via the original repo.

## Conclusion / path forward
The disaggregated analysis therefore uses **WHO Global Health Observatory**
data (open, no key, automatable) as a faithful *directional* substitute. As
documented in `results.md` §7 and `likelihood_comparability.md`, WHO and GBD are
different estimation systems so absolute magnitudes and exact θ values are not
directly comparable — but the directional question the task poses (does
overdispersion worsen and does the USAID effect collapse under NB2 on
disaggregation?) is answered rigorously.

If exact replication of Goflaw's GBD-based θ values is later required, the only
viable route is: a registered user manually builds the cause-filtered query in
the GBD Results Tool (same locations/years/measure/metric as the all-cause
file, Cause = Tuberculosis / HIV/AIDS / Malaria), exports the CSV, and adds it
to `data/mortality_data/` out-of-band — exactly as the original all-cause file
was provided. No script can replace that manual step under the current portal.

## Artifacts
- `verify_dispersion.py` (sandbox-only) was used to independently reproduce the
  Cameron–Trivedi dispersion test statistics; see `INDEPENDENT_VERIFICATION.md`.
- The GBD metadata cause IDs recovered above are recorded here for any future
  authenticated download attempt.
