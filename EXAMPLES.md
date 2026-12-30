# Examples and Usage

Replace `<system_id>` and `<inverter_id>` with the IDs from **Developer Tools → States**.

## Available Sensors

### System

- `sensor.apsystems_<system_id>_current_power` - Latest system power in W
- `sensor.apsystems_<system_id>_today_energy` - Energy generated today in kWh
- `sensor.apsystems_<system_id>_month_energy` - Energy generated this month in kWh
- `sensor.apsystems_<system_id>_year_energy` - Energy generated this year in kWh
- `sensor.apsystems_<system_id>_lifetime_energy` - Lifetime energy in kWh
- `sensor.apsystems_<system_id>_current_hour_energy` - Energy generated in the current hour in kWh
- `sensor.apsystems_<system_id>_system_capacity` - Installed capacity in kW
- `sensor.apsystems_<system_id>_system_status` - `normal`, `alarm`, `offline`, or `no_data`

`today_energy` attributes:

- `hourly_kwh`: 24 hourly production values for the current day
- `hours`: matching labels `00:00` through `23:00`

### ECU, inverter, and channel

- `sensor.apsystems_ecu_<ecu_id>_ecu` - ECU id
- `sensor.apsystems_inverter_<inverter_id>_current_power` - Inverter power in W
- `sensor.apsystems_inverter_<inverter_id>_today_energy` - Inverter energy today in kWh
- `sensor.apsystems_inverter_<inverter_id>_lifetime_energy` - Inverter lifetime energy in kWh
- `sensor.apsystems_inverter_<inverter_id>_channel_1_power` - Channel 1 power in W
- `sensor.apsystems_inverter_<inverter_id>_channel_1_today_energy` - Channel 1 energy today in kWh

Additional channels appear as `channel_2`, `channel_3`, and `channel_4` when the inverter reports them.

## Dashboard Examples

### Simple Entities Card

```yaml
type: entities
title: Solar Power
entities:
  - entity: sensor.apsystems_<system_id>_current_power
    name: Current Power
  - entity: sensor.apsystems_<system_id>_today_energy
    name: Today's Energy
  - entity: sensor.apsystems_<system_id>_month_energy
    name: This Month
  - entity: sensor.apsystems_<system_id>_lifetime_energy
    name: Lifetime Energy
```

### Gauge Card for Current Power

```yaml
type: gauge
entity: sensor.apsystems_<system_id>_current_power
name: Solar Power
unit: W
min: 0
max: 5000
needle: true
```

### Inverter Overview

```yaml
type: entities
title: Inverter
entities:
  - entity: sensor.apsystems_inverter_<inverter_id>_current_power
  - entity: sensor.apsystems_inverter_<inverter_id>_today_energy
  - entity: sensor.apsystems_inverter_<inverter_id>_lifetime_energy
  - entity: sensor.apsystems_inverter_<inverter_id>_channel_1_power
  - entity: sensor.apsystems_inverter_<inverter_id>_channel_2_power
```

### Energy Dashboard Integration

1. Go to **Settings** → **Dashboards** → **Energy**
2. Add **Solar Panels**
3. Select `sensor.apsystems_<system_id>_lifetime_energy`
4. Configure and save

## Automation Examples

### Notify When Power Exceeds Threshold

```yaml
automation:
  - alias: High Solar Power Notification
    trigger:
      - platform: numeric_state
        entity_id: sensor.apsystems_<system_id>_current_power
        above: 3000
    action:
      - service: notify.mobile_app
        data:
          message: "Solar panels generating {{ states('sensor.apsystems_<system_id>_current_power') }}W!"
```

### Track Daily Energy Production

```yaml
automation:
  - alias: Daily Solar Report
    trigger:
      - platform: time
        at: "20:00:00"
    action:
      - service: notify.mobile_app
        data:
          message: >
            Today's solar energy: {{ states('sensor.apsystems_<system_id>_today_energy') }} kWh
```

### Monitor System Status

```yaml
automation:
  - alias: Solar System Alarm Alert
    trigger:
      - platform: state
        entity_id: sensor.apsystems_<system_id>_system_status
        to: "alarm"
    action:
      - service: notify.mobile_app
        data:
          message: "APSystems reports an inverter alarm or registration issue"
          title: "Solar System Alert"
```

## Lovelace UI Examples

### Power Flow Card

```yaml
type: custom:power-flow-card
entities:
  solar: sensor.apsystems_<system_id>_current_power
```

### Statistics Card

```yaml
type: statistics-graph
entities:
  - sensor.apsystems_<system_id>_lifetime_energy
stat_types:
  - change
period: day
```

## Template Sensors

```yaml
template:
  - sensor:
      - name: "Solar Capacity Factor"
        unit_of_measurement: "%"
        state: >
          {% set current = states('sensor.apsystems_<system_id>_current_power')|float %}
          {% set capacity_w = states('sensor.apsystems_<system_id>_system_capacity')|float * 1000 %}
          {% if capacity_w > 0 %}
            {{ ((current / capacity_w) * 100)|round(1) }}
          {% else %}
            0
          {% endif %}
```

## Tips

1. Use **Lifetime Energy** for the Energy Dashboard
2. Use `hourly_kwh` on **Today Energy** for a daily production chart
3. Compare inverter or channel power to spot a weak panel or microinverter
4. Keep the default poll interval unless your OpenAPI account has a higher monthly limit

## Advanced Configuration

### Custom Update Interval

Open the integration options and set **Update interval (seconds)**. The minimum is 300 seconds. A shorter interval updates sensors more often and uses the monthly API quota faster.

### Multiple Systems

Add the integration once per System ID.
