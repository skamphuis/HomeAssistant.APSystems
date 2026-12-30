# API Reference

Technical details for the APSystems OpenAPI Home Assistant integration.

## API Client

### APSystemsAPIClient

```python
APSystemsAPIClient(
    app_id: str,
    app_secret: str,
    system_id: str,
    session: aiohttp.ClientSession
)
```

#### Methods

| Method | Purpose |
|--------|---------|
| `get_system_details()` | System capacity, timezone, ECU ids, status light |
| `get_system_summary()` | Today, month, year, and lifetime energy |
| `get_system_hourly(date_range)` | 24 hourly kWh values for one day |
| `get_system_inverters()` | ECUs and nested inverter uid/model |
| `get_ecu_minutely(ecu_id, date_range)` | ECU power telemetry for one day |
| `get_ecu_batch(ecu_id, date_range, energy_level)` | Batch inverter `power` or `energy` |
| `get_inverter_summary(inverter_id)` | Per-channel today/month/year/lifetime energy |

## API Endpoints

### Base URL

```
https://api.apsystemsema.com:9282
```

### Authentication

Each request is signed with HMAC-SHA256. Headers:

- `X-CA-AppId`
- `X-CA-Timestamp`
- `X-CA-Nonce`
- `X-CA-Signature-Method`: `HmacSHA256`
- `X-CA-Signature`

The signature string is:

```
timestamp/nonce/appId/lastPathSegment/HTTPMethod/HmacSHA256
```

`lastPathSegment` is the final path element, for example the system id.

### Endpoints used

```
GET /user/api/v2/systems/details/{sid}
GET /user/api/v2/systems/summary/{sid}
GET /user/api/v2/systems/energy/{sid}?energy_level=hourly&date_range=YYYY-MM-DD
GET /user/api/v2/systems/inverters/{sid}
GET /user/api/v2/systems/{sid}/devices/ecu/energy/{eid}?energy_level=minutely&date_range=YYYY-MM-DD
GET /user/api/v2/systems/{sid}/devices/inverter/batch/energy/{eid}?energy_level=power|energy&date_range=YYYY-MM-DD
GET /user/api/v2/systems/{sid}/devices/inverter/summary/{uid}
```

## Response Format

```json
{
  "code": 0,
  "data": {}
}
```

Success is integer `code` `0`. Useful error codes:

- `1001`: No data
- `2001`: Invalid application account
- `2005`: Monthly access limit exceeded
- `4000`: Request parameter exception

## Coordinator

`APSystemsDataUpdateCoordinator` loads inventory once, refreshes inverter lifetime energy once per day, and polls:

1. System summary
2. Hourly system energy
3. ECU minutely power
4. Batch inverter power
5. Batch inverter energy

The default interval is calculated from the free-tier budget of 1,000 calls per month.

## Sensors

System sensors: current power, today/month/year/lifetime energy, current hour energy, capacity, status.

Per inverter: current power, today energy, lifetime energy.

Per channel: power and today energy.

Today energy exposes `hourly_kwh` and `hours`.

## Configuration Flow

1. User enters App ID, App Secret, and System ID
2. The integration calls system details to validate access
3. A config entry is created with unique ID = System ID
4. Devices and sensors are created from the inverter inventory

Options flow: update interval in seconds, minimum 300.

## Constants

- `DOMAIN`: `apsystems_openapi`
- `API_BASE_URL`: `https://api.apsystemsema.com:9282`
- `API_TIMEOUT`: 30 seconds
- `FREE_MONTHLY_CALLS`: 1000

## Logging

```yaml
logger:
  default: info
  logs:
    custom_components.apsystems_openapi: debug
```

## References

- [APSystems OpenAPI User Manual](https://file.apsystemsema.com:8083/apsystems/resource/openapi/Apsystems_OpenAPI_User_Manual_End_User_EN.pdf)
- [Home Assistant Developer Documentation](https://developers.home-assistant.io/)
