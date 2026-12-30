# APSystems OpenAPI

Home Assistant integration for APSystems solar production using the APSystems OpenAPI.

The APsystems integration that ships with Home Assistant supports EZ1 microinverters. This integration uses the EMA OpenAPI so other APSystems inverter types can be monitored as well.

## Features

- System sensors: current power, today/month/year/lifetime energy, current hour energy, capacity, status
- Inverter sensors: current power, today energy, lifetime energy
- Channel sensors: DC power and today energy
- Hourly production attributes on Today Energy
- Quota-aware polling for the free 1,000-call monthly tier
- HMAC-SHA256 OpenAPI authentication

## Installation

1. Copy `custom_components/apsystems_openapi` to Home Assistant `custom_components`
2. Restart Home Assistant
3. Add **APSystems OpenAPI**
4. Enter App ID, App Secret, and System ID

Install only one of the APSystems OpenAPI integrations from this repository.

## Sensors

Entity IDs include the system or inverter id. Typical names:

- Current Power, Today Energy, Month Energy, Year Energy, Lifetime Energy
- Current Hour Energy, System Capacity, System Status
- Inverter Current Power / Today Energy / Lifetime Energy
- Channel N Power / Channel N Today Energy

Use **Lifetime Energy** for the Energy Dashboard.

## API Documentation

[APSystems OpenAPI User Manual](https://file.apsystemsema.com:8083/apsystems/resource/openapi/Apsystems_OpenAPI_User_Manual_End_User_EN.pdf)
