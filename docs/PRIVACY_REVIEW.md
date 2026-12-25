# DishNest production privacy review

This is an engineering record for publisher review. It does not certify compliance.

## Signed Android package

Run `python tools/production_privacy.py` after validating the signed production candidate. The [report](../artifacts/production-privacy.json) binds the results to the APK digest. Readiness and packaging repeat the inspection and compare the results with the recorded evidence.

| Compiled declaration | Intended use or control |
| --- | --- |
| INTERNET | Website imports, Amazon services and purchase verification |
| RECORD_AUDIO | Optional speech input. Check consent and provider behavior on supported hardware. |
| POST_NOTIFICATIONS and RECEIVE_BOOT_COMPLETED | Timer alerts and rescheduling |
| App-specific dynamic receiver permission | Signature protection |
| Exported activity and receivers | Launcher and boot receiver. Amazon purchase and DRM callbacks require their respective notification permissions. AndroidX profile installation requires DUMP. |
| Backup policy | Backup and full backup content disabled. Cloud backup and device transfer exclude the root, files, preferences, databases and external app files. |
| Network and build settings | Cleartext disabled. No custom network configuration, backup agent, debug mode or test-only flag. |

Static inspection cannot verify actual network traffic, vendor backup behavior or runtime consent. Test those separately. Manual exports may contain personal data and remain under the user's control.

## Receipt verification

The [Worker](../billing-server/worker.mjs) accepts verification requests only with the free-only cost setting and verification enabled. This configuration check cannot establish the provider account's actual plan. There was no deployment or plan change for this review.

* The Worker uses the edge-provided client IP address as a key in memory, alongside the start time and request count. Each isolate permits 30 requests per address per 60-second window and holds at most 2,048 entries. These limits apply separately to each isolate.
* The next eligible request removes entries at least 60 seconds old. An idle isolate may retain entries longer, until another eligible request or isolate disposal. Do not promise deletion exactly at 60 seconds.
* The handler returns generic errors, sets no-store and has no durable receipt database. Keep verification URLs, raw exceptions and request bodies out of diagnostics. Amazon verification URLs can contain secrets.
* Run `node --test tools/test_worker_privacy.mjs` for synthetic requests covering policy checks, error responses, address isolation, capacity and expiry. These tests use no customer data.

## Before public release

1. Confirm Cloudflare and Amazon processing, logs, retention, deletion and support procedures for the production configuration. Review third-party speech services and the licensing inventory.
2. Reconcile the [development privacy draft](../PRIVACY.txt) with the purchase-enabled production build. Review each published translation, in-app disclosures and store declarations together.
3. Record publisher approval and runtime results separately. Keep the privacy gate pending until the review is complete.
