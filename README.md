# APSystems OpenAPI Integration for Home Assistant

[![GitHub Release][releases-shield]][releases]
[![GitHub Activity][commits-shield]][commits]
[![License][license-shield]](LICENSE)
[![hacs][hacsbadge]][hacs]

A custom integration for Home Assistant to monitor APSystems solar production using the APSystems OpenAPI.

## Why this integration

Home Assistant ships with an [APsystems](https://www.home-assistant.io/integrations/apsystems/) integration for EZ1 microinverters that use the local API. That built-in integration covers the EZ1 family. Other APSystems inverter types, including the system this project was built for, need a different connection.

This integration reads production from the APSystems EMA OpenAPI. Systems that report to EMA and have OpenAPI credentials can be monitored in Home Assistant, including inverter types the built-in integration does not support.

[releases-shield]: https://img.shields.io/github/release/skamphuis/HomeAssistant.APSystems.svg?style=for-the-badge
[releases]: https://github.com/skamphuis/HomeAssistant.APSystems/releases
[commits-shield]: https://img.shields.io/github/commit-activity/y/skamphuis/HomeAssistant.APSystems.svg?style=for-the-badge
[commits]: https://github.com/skamphuis/HomeAssistant.APSystems/commits/main
[license-shield]: https://img.shields.io/github/license/skamphuis/HomeAssistant.APSystems.svg?style=for-the-badge
[hacs]: https://github.com/hacs/integration
[hacsbadge]: https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge

## Features

- System, ECU, inverter, and DC-channel solar sensors
- Today, month, year, and lifetime energy
- Current power and hourly production
- UI configuration flow
- Quota-aware polling for the free OpenAPI tier
- Home Assistant Energy Dashboard support through lifetime energy

### System sensors

| Sensor | Description | Unit | Device Class |
|--------|-------------|------|--------------|
| **Current Power** | Latest system power | W | power |
| **Today Energy** | Energy generated today | kWh | energy |
| **Month Energy** | Energy generated this month | kWh | energy |
| **Year Energy** | Energy generated this year | kWh | energy |
| **Lifetime Energy** | Total energy generated | kWh | energy |
| **Current Hour Energy** | Energy generated in the current hour | kWh | energy |
| **System Capacity** | Installed system size | kW | |
| **System Status** | ECU status: `normal`, `alarm`, `offline`, `no_data` | | |

`Today Energy` also exposes `hourly_kwh` and `hours` attributes for the current day.

### ECU, inverter, and channel sensors

| Device | Sensors |
|--------|---------|
| **ECU** | ECU id, plus inverter membership attributes |
| **Inverter** | Current Power (W), Today Energy (kWh), Lifetime Energy (kWh) |
| **Inverter channel** | Channel N Power (W), Channel N Today Energy (kWh) |

Entity IDs include the system or inverter id, for example `sensor.apsystems_<system_id>_current_power`. Check **Developer Tools → States** for the exact IDs on your system.

## Quick Start

See the [Quick Start Guide](QUICKSTART.md).

### Prerequisites

- Home Assistant 2024.12.0 or newer
- APSystems solar system with EMA monitoring
- APSystems OpenAPI credentials (App ID, App Secret, System ID)

> **Need API credentials?** See the [Quick Start Guide](QUICKSTART.md#getting-api-credentials).

## Installation

### HACS (Recommended)

1. Open HACS in Home Assistant
2. Go to "Integrations"
3. Click "⋮" → "Custom repositories"
4. Add repository: `https://github.com/skamphuis/HomeAssistant.APSystems`
5. Category: "Integration"
6. Search for "APSystems OpenAPI" and install
7. Restart Home Assistant

### Manual Installation

1. Download the [latest release](https://github.com/skamphuis/HomeAssistant.APSystems/releases)
2. Copy `custom_components/apsystems_openapi` to your `custom_components` directory
3. Restart Home Assistant

Install only one APSystems OpenAPI integration. The repository also contains `custom_components/apsystems`, which talks to the same API.

For detailed instructions, see [INSTALLATION.md](INSTALLATION.md).

## Configuration

1. Go to **Settings** → **Devices & Services**
2. Click **+ Add Integration**
3. Search for **APSystems OpenAPI**
4. Enter your credentials:
   - **App ID**: Your APSystems OpenAPI App ID
   - **App Secret**: Your APSystems OpenAPI App Secret
   - **System ID**: Your system ID from EMA portal

The default refresh interval is calculated to stay inside the free OpenAPI quota of 1,000 calls per month. You can change it later in the integration options.

## Documentation

- [Quick Start Guide](QUICKSTART.md)
- [Installation Guide](INSTALLATION.md)
- [Examples & Usage](EXAMPLES.md)
- [Architecture](ARCHITECTURE.md)
- [API Reference](API.md)
- [Contributing](CONTRIBUTING.md)

## Dashboard Examples

### Simple Entities Card
```yaml
type: entities
title: Solar Power
entities:
  - sensor.apsystems_<system_id>_current_power
  - sensor.apsystems_<system_id>_today_energy
  - sensor.apsystems_<system_id>_lifetime_energy
```

### Power Gauge
```yaml
type: gauge
entity: sensor.apsystems_<system_id>_current_power
name: Solar Power
min: 0
max: 5000
needle: true
```

See [EXAMPLES.md](EXAMPLES.md) for more dashboard and automation examples.

## Related Links

- [APSystems OpenAPI Documentation](https://file.apsystemsema.com:8083/apsystems/resource/openapi/Apsystems_OpenAPI_User_Manual_End_User_EN.pdf)
- [APSystems EMA Portal](https://ema.apsystemsema.com)
- [Home Assistant](https://www.home-assistant.io)
- [HACS](https://hacs.xyz)

## Disclaimer

This is an unofficial integration and is not affiliated with or endorsed by APSystems. Use at your own risk.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
