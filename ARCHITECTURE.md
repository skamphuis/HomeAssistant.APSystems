# Architecture Overview

This integration talks to the APSystems EMA OpenAPI in the cloud. The APsystems integration that ships with Home Assistant talks to EZ1 microinverters over the local API, so it does not cover every APSystems inverter type.

## Integration Architecture

```
Home Assistant
  Config Flow → setup → Coordinator → API Client
                                         │
                                         │ HTTPS + HMAC-SHA256
                                         ▼
                               APSystems OpenAPI
                               api.apsystemsema.com:9282
                                         │
                                         ▼
                                    EMA cloud
                                         │
                                         ▼
                                  ECU / inverters
```

## File Structure

```
custom_components/apsystems_openapi/
├── __init__.py
├── config_flow.py
├── coordinator.py
├── sensor.py
├── api.py
├── const.py
├── manifest.json
├── strings.json
└── translations/en.json
```

## Setup Flow

1. User enters App ID, App Secret, and System ID
2. Config flow calls system details
3. Setup loads system details and inverter inventory
4. Coordinator performs the first refresh
5. Sensor platform creates system, ECU, inverter, and channel entities

## Data Update Cycle

Each refresh uses:

- `get_system_summary()` → today, month, year, lifetime
- `get_system_hourly()` → 24 hourly kWh values
- `get_ecu_minutely()` → current system power
- `get_ecu_batch(..., "power")` → latest channel power
- `get_ecu_batch(..., "energy")` → channel energy today

Once per day the coordinator also calls `get_inverter_summary()` for each inverter to refresh lifetime energy.

## Devices

- System device: `APSystems <system_id>`
- ECU device: `APSystems ECU <ecu_id>`
- Inverter device: `APSystems Inverter <uid>`, model from inverter type

## Sensors

### System
- Current Power, Today/Month/Year/Lifetime Energy
- Current Hour Energy
- System Capacity, System Status
- Today Energy attributes: `hourly_kwh`, `hours`

### Inverter
- Current Power, Today Energy, Lifetime Energy
- Channel N Power, Channel N Today Energy

## Update Strategy

- Default interval is quota-aware and usually several hours on the free 1,000-call tier
- Options flow can override the interval, minimum 300 seconds
- Coordinator keeps the last successful state
- Auth failures raise `ConfigEntryAuthFailed`
- Quota errors mark entities unavailable until the next successful poll

## Security

- App Secret stays in the Home Assistant config entry
- Requests send an HMAC signature, not the secret itself
- Communication uses HTTPS

## Energy Dashboard

Use **Lifetime Energy**. That sensor is `device_class: energy` and `state_class: total_increasing`.
