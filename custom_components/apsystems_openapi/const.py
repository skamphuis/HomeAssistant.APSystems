"""Constants for the APSystems OpenAPI integration."""

DOMAIN = "apsystems_openapi"

CONF_APP_ID = "app_id"
CONF_APP_SECRET = "app_secret"
CONF_SYSTEM_ID = "system_id"
CONF_UPDATE_INTERVAL = "update_interval"

API_BASE_URL = "https://api.apsystemsema.com:9282"
API_TIMEOUT = 30
SIGNATURE_METHOD = "HmacSHA256"

FREE_MONTHLY_CALLS = 1000
MIN_UPDATE_INTERVAL = 300
DEFAULT_UPDATE_INTERVAL = 3600

ATTR_TODAY = "today"
ATTR_MONTH = "month"
ATTR_YEAR = "year"
ATTR_LIFETIME = "lifetime"
ATTR_POWER = "current_power"
ATTR_CAPACITY = "capacity"
ATTR_STATUS = "status"
ATTR_HOURLY = "hourly"
ATTR_INVERTERS = "inverters"
ATTR_ECU_ID = "ecu_id"
ATTR_MODEL = "model"
ATTR_CHANNELS = "channels"
