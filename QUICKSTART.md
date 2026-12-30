# Quick Start Guide

Get your APSystems solar system connected to Home Assistant.

The APsystems integration that ships with Home Assistant supports EZ1 microinverters on the local API. This integration uses the EMA OpenAPI, so it can read production from other APSystems inverter types as well, including systems the built-in integration does not support.

## Prerequisites

- Home Assistant 2024.12.0 or newer
- APSystems solar system with EMA monitoring
- APSystems OpenAPI credentials (App ID, App Secret, System ID)

> **Don't have API credentials yet?** Contact APSystems support to request OpenAPI access.

## Installation (Choose One Method)

### Method 1: HACS

1. Open **HACS** in Home Assistant
2. Go to **Integrations**
3. Click **⋮** (3 dots) → **Custom repositories**
4. Add: `https://github.com/skamphuis/HomeAssistant.APSystems`
5. Category: **Integration**
6. Search for **APSystems OpenAPI**
7. Click **Download**
8. **Restart Home Assistant**

### Method 2: Manual

1. Download the [latest release](https://github.com/skamphuis/HomeAssistant.APSystems/releases)
2. Extract the zip file
3. Copy `custom_components/apsystems_openapi` to your Home Assistant `custom_components` folder
4. **Restart Home Assistant**

## Configuration

### Step 1: Add Integration

1. Go to **Settings** → **Devices & Services**
2. Click **+ Add Integration**
3. Search for **APSystems OpenAPI**

### Step 2: Enter Credentials

- **App ID**: Your APSystems OpenAPI App ID
- **App Secret**: Your APSystems OpenAPI App Secret
- **System ID**: Your system ID from the EMA portal

### Step 3: Done

The integration will:

- Test the OpenAPI connection
- Create the solar system, ECU, and inverter devices
- Create system, inverter, and channel sensors
- Start polling on a quota-aware interval

## Your Sensors

Exact entity IDs include your system or inverter id. After setup, look in **Developer Tools → States** for names such as `sensor.apsystems_<system_id>_current_power`.

### System

| Sensor | What It Shows | Unit |
|--------|---------------|------|
| **Current Power** | Latest system power | W |
| **Today Energy** | Energy generated today | kWh |
| **Month Energy** | Energy generated this month | kWh |
| **Year Energy** | Energy generated this year | kWh |
| **Lifetime Energy** | Total energy ever generated | kWh |
| **Current Hour Energy** | Energy generated in the current hour | kWh |
| **System Capacity** | Installed system size | kW |
| **System Status** | `normal`, `alarm`, `offline`, or `no_data` | |

`Today Energy` includes `hourly_kwh` attributes for hours 00 through 23.

### Per inverter

| Sensor | What It Shows | Unit |
|--------|---------------|------|
| **Current Power** | Latest inverter power | W |
| **Today Energy** | Inverter energy today | kWh |
| **Lifetime Energy** | Inverter lifetime energy | kWh |
| **Channel N Power** | DC input power for that channel | W |
| **Channel N Today Energy** | DC input energy today | kWh |

## Quick Dashboard Setup

Replace `<system_id>` with your system ID.

```yaml
type: entities
title: Solar Power
entities:
  - entity: sensor.apsystems_<system_id>_current_power
    name: Current Power
  - entity: sensor.apsystems_<system_id>_today_energy
    name: Today's Production
  - entity: sensor.apsystems_<system_id>_lifetime_energy
    name: Total Production
```

```yaml
type: gauge
entity: sensor.apsystems_<system_id>_current_power
name: Solar Power
min: 0
max: 5000
needle: true
```

## Add to Energy Dashboard

1. Go to **Settings** → **Dashboards** → **Energy**
2. Click **Add Solar Production**
3. Select `sensor.apsystems_<system_id>_lifetime_energy`
4. Click **Save**

Lifetime energy is the increasing total used by the Energy Dashboard.

## Refresh Interval

The free OpenAPI tier allows 1,000 calls per month. The integration chooses a default interval from the number of ECUs and inverters so those calls last the month. For a 1 ECU system this is typically several hours. Change it in the integration options if you have a higher API tier.

## Troubleshooting

### "Cannot Connect"
- Check internet access from Home Assistant
- Verify App ID, App Secret, and System ID
- Confirm the system is online in the EMA portal

### "Invalid Authentication"
- Recheck credentials for extra spaces
- Confirm OpenAPI access is active

### Sensors show "Unavailable"
- Wait for the next scheduled refresh
- Check **Settings → System → Logs**
- Confirm the system is reporting to EMA

## Getting API Credentials

1. Email APSystems support and request end-user OpenAPI access
2. Include your EMA system ID
3. Use the App ID and App Secret from the approval email
4. Find the System ID in the [APSystems EMA portal](https://ema.apsystemsema.com)
