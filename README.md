
<img align="left" width="96" height="96" src="https://raw.githubusercontent.com/lhw/cloudweatherproxy/main/media/transparent.png" alt="Cloud Weather Proxy logo">

# Cloud Weather Proxy

[![GitHub Release][releases-shield]][releases]
[![GitHub Activity][commits-shield]][commits]
![Installs][installs]
[![Project Maintenance][maintenance-shield]][maintainer]
[![Mastodon][mastodon]][mastodon_profile]

## Description

The Cloud Weather Proxy integration allows you to locally retrieve weather information from a weather station, that supports either Weather Underground or Weathercloud, and display it in Home Assistant.

To use the integration an additional local setup including DNS and a forwarding HTTP server is required, as the destination URLs for the weather station need to be spoofed.

This whole setup really only works with weather stations that use HTTP, i.e. unencrypted traffic. Any weather station that uses HTTPS will require a lot of more effort, unless they do not check the certificates.

Generally though these weather stations use such simple TCP/HTTP libraries that they go for HTTP.  Give it a try!

Optionally the weather data can be passed to its indended destination.

## HomeAssistant

**This integration will set up the following platforms.**

| Platform | Description                         |
| -------- | ----------------------------------- |
| `sensor` | Show info from weather station API. |

## Bound combined sensor profile

In the existing sensor-source selector, **Wunderground + Weathercloud** explicitly
selects `sensor_source: combined`. It requires the existing numeric physical
station address binding; only traffic verified against that address can contribute.
Use the existing trusted-proxy setting only for an explicitly trusted single hop.
The two cloud-forwarding switches remain independent of sensor selection.
Forwarding preserves decoded query values, including literal percent sequences, duplicate keys, and blank values.

Fixed owners (see `source.py`) never change on packet arrival, missing fields or
expiry:

- Wunderground: outdoor temperature/humidity/dewpoint, pressure, wind and gusts,
  rolling past-60-minute rain depth, daily/weekly/monthly rain counters.
- Weathercloud: indoor temperature/humidity, heat index (including indoor when
  transmitted), UV, solar radiation in W/m², and current Rain Rate in mm/h.

Weathercloud daily rain is deliberately excluded from this profile. No offsets,
last-packet-wins merge or missing-source fallback are used. Each accepted finite,
correctly dimensioned owner field renews only its own timeout (default 900 seconds).
The single-source selections retain their strict protocol filtering.

Rain Rate has the distinct `rain_intensity` unique-ID suffix; past-hour depth uses
`rain_1h`, or a dimensionally compatible explicitly bound legacy `rain` registry
record. Daily rain retains `dailyrain`. Solar radiation uses `irradiance`, never the
old mixed-unit `solarradiation` series. Existing custom names/renamed entity IDs
remain registry-owned. This integration does not rename, delete, repair or purge
registry records, history or statistics.

Loaded diagnostics expose `sensor_source.selected`,
`ownership_implementation: combined.1`, `quantity_owners`, and
`protocol_accepted_fields`. These provide a privacy-safe loaded-policy/acceptance
contract, not proof that the console transmits every display item. Counts contain
no identifiers, addresses, credentials or measurements.

Coverage limits: no console Feels Like formula is invented; sunrise, sunset and
forecast are not mirrored. Rain Rate is the transmitted rate, not a synthesized
instantaneous derivative of the rolling-hour depth. Pressure absolute-versus-relative
reference remains unconfirmed; existing pressure metadata is unchanged. No lux
conversion is inferred from the console's selectable light display units, and the
undocumented camel-case Wunderground solar field remains ignored.

## Accepted external data timestamps

**Last external data update** is a timestamp sensor for this integration entry
(Italian: **Ultimo aggiornamento dati esterni**). It records the UTC acceptance
time of the latest valid external field, after station identity, selected-source,
fixed ownership, finite-value and unit validation. An identical valid value,
including zero, renews it. Indoor-only packets and rejected fields do not.

Each measurement internally retains an aware UTC `last_valid_received_at` for
that individual field. Field expiry retains that receipt and the summary
timestamp; expiry itself never advances either. The summary stays readable when
measurements become unavailable. This is receipt/acceptance time on the Home
Assistant clock, not the station's observation time or a guarantee that every
external field was present in the latest packet.

Receipt timestamps are runtime-only: after integration reload or Core restart,
the summary is **unknown** until the first valid external field is accepted.
No time is reconstructed from old states, expiry deadlines or startup time. This
avoids presenting historical guesses as accepted receipts; it does not promise
restart or crash persistence. Existing measurement IDs, histories, source
selection and timeouts are unchanged. Changed Python modules require a Core
restart after updating the integration.

The summary is a diagnostic entity, but that category alone does **not** exclude
it from Recorder. To avoid storing a timestamp row for every accepted packet,
add its actual entity ID to the existing `recorder.exclude.entities` list (the
ID can be localized when the entity is first created). For an English-created
entity, the entry normally looks like:

```yaml
recorder:
  exclude:
    entities:
      - sensor.last_external_data_update
```

Merge this into existing Recorder settings rather than replacing them; leave
measurement entities included so their history is preserved. Per-field receipts
are intentionally **not** published as changing HA state attributes: excluding
an attribute from stored JSON alone still creates state rows for attribute-only
changes. Unchanged numeric reports therefore update the internal receipt and
summary, without creating measurement history rows. Numeric changes and genuine
availability changes continue to be recorded normally. The receipt key is also
marked unrecorded using Home Assistant's supported `_unrecorded_attributes`
mechanism as a defensive exclusion. None of these changes delete existing
history or change retention.

## Installation


### Manual

1. Using the tool of choice open the directory (folder) for your HA configuration (where you find `configuration.yaml`).
1. If you do not have a `custom_components` directory (folder) there, you need to create it.
1. In the `custom_components` directory (folder) create a new folder called `cloudweatherproxy`.
1. Download _all_ the files from the `custom_components/cloudweatherproxy/` directory (folder) in this repository.
1. Place the files you downloaded in the new directory (folder) you created.
1. Restart Home Assistant
1. In the HA UI go to "Configuration" -> "Integrations" click "+" and search for "Cloud Weather Proxy"

### HACS

#### Automatic installation

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.][hacs-repo-badge]][hacs-install]


#### Manual installation
1. Open the Home Assistant UI and navigate to the HACS section.
2. Click on "Integrations" in the HACS menu.
3. Click on the three dots in the top right corner and select "Custom repositories".
4. In the "Add custom repository" dialog, enter the URL of the custom component repository: `https://github.com/lhw/cloudweatherproxy`.
5. Select the category "Integration" and click "Add".
6. Once the repository is added, go back to the HACS menu and click on "Integrations" again.
7. Search for "Cloud Weather Proxy" and click on it.
8. Click on "Install" to install the custom component.
9. Restart Home Assistant to apply the changes.


### MITM/Spoofing Setup

As the destination URLs are hard coded into most weather stations we need to spoof the DNS records in the local network.

1. Setup a local DNS server that allows overriding single entries. Some routers can do this built-in. If not simple setups like PiHole, CoreDNS and others allow for this.
2. Set the DNS server as default in your DHCP settings, if its not your router.
3. Setup a proxying HTTP server that forwards the domains and adds additional information, such as the HomeAssistant access token.

An example setup is provided in the directory *examples*. It sets up a docker stack that uses Caddy and CoreDNS. Please ensure that port 80 and 53 are available on the IP you are assigning.

* [docker-compose.yml](examples/docker-compose.yml)
  * Set the `HA_ACCESS_TOKEN` envionment variable to a permanent access token from HomeAssistant.
* [Caddyfile](examples/Caddyfile)
  * Replace `<homeassistant>` with your HomeAssistant address and port
* [Corefile](examples/Corefile)
  * Replace `<yourip>` with your MITM IP address, i.e. the server running the Caddy and CoreDNS.
## Configuration is done in the UI

Use the integration's **Reconfigure** form to select **Sensor source** (**Sorgente dei sensori**): **Wunderground** or **Weathercloud**. Only that protocol creates or updates HA entities. Both cloud-forwarding flags remain independent; there is no first-packet selection or automatic fallback.

The default field-availability timeout is 900 seconds, including Weathercloud's ten-minute cadence. Blank station IDs require an explicit physical-station address binding and, behind a proxy, a verified integration-only proxy allowlist. Reusing the old anonymous device is a separate opt-in.

See [sensor-source configuration, physical units and history-preserving migration](SENSOR_SOURCE_MIGRATION.md) before upgrading. Rain amounts, rain intensity and irradiance use distinct semantic entities; old incompatible history is never rewritten. WU camel-case `solarRadiation` remains unsupported until its device-specific units are documented.

Unload, reload and shutdown reject new requests immediately and share a 30-second
deadline for accepted requests. Requests retain their callbacks and proxy session
while draining. At the deadline, only outstanding accepted requests are cancelled,
with up to one second for cancellation to settle. Listener cleanup has a five-second
limit and one further second for cancellation settlement.

If requests or cleanup do not settle, resources remain owned and ingestion stays
disabled. Unload returns failure; Home Assistant records `FAILED_UNLOAD` and refuses
normal reload until restart. The domain shutdown handler can retry quarantined
cleanup, and the setup hook retries cleanup before creating a replacement listener.
An unfinished cleanup task remains tracked; retries do not restart its deadline or
cancel it repeatedly. Diagnostics report the loaded policy, shared monotonic drain
deadline, request count and cleanup ownership. Permanently uncooperative work can
remain quarantined until process exit.

<!---->

## Contributions are welcome!

If you want to contribute to this please read the [Contribution guidelines](CONTRIBUTING.md)

***

[commits-shield]: https://img.shields.io/github/commit-activity/y/lhw/cloudweatherproxy.svg
[commits]: https://github.com/lhw/cloudweatherproxy/commits/main
[maintenance-shield]: https://img.shields.io/badge/maintainer-Lennart%20Weller%20%40lhw-blue.svg
[maintainer]: https://github.com/lhw
[releases-shield]: https://img.shields.io/github/release/lhw/cloudweatherproxy.svg
[releases]: https://github.com/lhw/cloudweatherproxy/releases
[mastodon]: https://img.shields.io/mastodon/follow/000048422?domain=https%3A%2F%2Fchaos.social
[mastodon_profile]: https://chaos.social/@lhw
[installs]: https://img.shields.io/badge/dynamic/json?logo=home-assistant&logoColor=ccc&label=usage&suffix=%20installs&cacheSeconds=15600&url=https://analytics.home-assistant.io/custom_integrations.json&query=$.cloudweatherproxy.total
[hacs-repo-badge]: https://my.home-assistant.io/badges/hacs_repository.svg
[hacs-install]: https://my.home-assistant.io/redirect/hacs_repository/?owner=lhw&repository=cloudweatherproxy&category=Integration
