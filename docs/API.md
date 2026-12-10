# API Reference

<br/>

## Health Check

<br/>

### GET /healthz

Liveness and readiness probe. Answers for the process only and never calls Slack, so a Slack outage does not restart a healthy pod. The Helm chart and the manifests probe this path.

```json
{
  "code": 200,
  "message": "Service is alive",
  "data": { "status": "alive" },
  "payLoad": {}
}
```

<br/>

### GET /health

Diagnostic view of service health and the Slack connection. It calls Slack on every request, so do not use it as a probe.

#### Response (Healthy)

```json
{
  "code": 200,
  "message": "Service is healthy",
  "data": {
    "status": "healthy",
    "slack_connection": {
      "connected": true,
      "team": "My Workspace",
      "user": "bot",
      "bot_id": "B123456"
    }
  },
  "payLoad": {}
}
```

#### Response (Unhealthy)

```json
{
  "code": 503,
  "message": "Service degraded - Slack connection failed",
  "data": {
    "status": "unhealthy",
    "slack_connection": {
      "connected": false,
      "error": "invalid_auth"
    }
  },
  "payLoad": {}
}
```

| Status Code | Description |
|-------------|-------------|
| 200 | Service is healthy, Slack connected |
| 503 | Service degraded, Slack connection failed |

<br/>

## QR Code Generation

Every endpoint below answers with the HTTP status that matches the body's `code`, so a caller can rely on the status alone.

A request is rejected with `400` before anything is rendered or sent when:

- the body is not a JSON object, or a required field is missing
- `apk_url` is not a non-empty `http://` or `https://` URL of at most 2048 bytes
- `qr_options.box_size` is not an integer from 1 to 100, `qr_options.border` is not an integer from 0 to 32, or a colour is not one Pillow recognizes
- the whole image, `(modules + 2 x border) x box_size` pixels, would be wider than `QR_MAX_SIDE_PX` (see [configuration.md](configuration.md))

<br/>

### POST /generate-qr

Generate a QR code from an APK URL and send it to a Slack channel.

#### Headers

| Header | Required | Description |
|--------|----------|-------------|
| `X-API-Key` | No* | API authentication key |
| `Content-Type` | Yes | `application/json` |

> \* Required only when `API_KEY` environment variable is set

#### Request Body

```json
{
  "apk_url": "https://example.com/app.apk",
  "channel": "#apk-qr-generator",
  "build_number": "123"
}
```

| Field | Required | Description |
|-------|----------|-------------|
| `apk_url` | Yes | APK download URL (`http://` or `https://`, at most 2048 bytes) |
| `channel` | Yes | Slack channel name (`#channel`) or ID (`C0A4WE1RJNR`) |
| `build_number` | No | Build number (displays `latest` if not provided) |

#### Response

```json
{
  "code": 200,
  "message": "QR code sent to Slack",
  "data": {
    "file_id": "F07KP4R8E9S"
  },
  "payLoad": {}
}
```

| Status Code | Description |
|-------------|-------------|
| 200 | QR code sent successfully |
| 400 | Missing or invalid parameters (see the rules above) |
| 401 | API key required |
| 403 | Invalid API key |
| 500 | Slack API error |

<br/>

### POST /generate-qr/broadcast

Send QR code to multiple Slack channels.

#### Request Body

```json
{
  "apk_url": "https://example.com/app.apk",
  "channels": ["#channel1", "#channel2", "C0A4WE1RJNR"],
  "build_number": "123"
}
```

| Field | Required | Description |
|-------|----------|-------------|
| `apk_url` | Yes | APK download URL |
| `channels` | Yes | Array of channel names or IDs |
| `build_number` | No | Build number |

#### Response

```json
{
  "code": 200,
  "message": "Sent to 2/2 channels",
  "data": {
    "success_count": 2,
    "failed_count": 0,
    "results": [
      { "channel": "#channel1", "status": "success", "file_id": "F123" },
      { "channel": "#channel2", "status": "success", "file_id": "F456" }
    ]
  },
  "payLoad": {}
}
```

<br/>

### POST /generate-qr/custom

Generate a customizable QR code with color and size options.

#### Request Body

```json
{
  "apk_url": "https://example.com/app.apk",
  "channel": "#apk-qr-generator",
  "build_number": "123",
  "qr_options": {
    "box_size": 15,
    "border": 4,
    "fill_color": "#000000",
    "back_color": "#FFFFFF"
  }
}
```

| Field | Required | Description |
|-------|----------|-------------|
| `qr_options.box_size` | No | QR code box size, 1-100 (default: 10) |
| `qr_options.border` | No | QR code border size, 0-32 (default: 4) |
| `qr_options.fill_color` | No | QR code color (default: black) |
| `qr_options.back_color` | No | Background color (default: white) |

<br/>

### POST /generate-qr/broadcast-all

Send QR code to all channels the bot belongs to.

#### Request Body

```json
{
  "apk_url": "https://example.com/app.apk",
  "build_number": "123",
  "qr_options": {
    "box_size": 15
  }
}
```

| Field | Required | Description |
|-------|----------|-------------|
| `apk_url` | Yes | APK download URL |
| `build_number` | No | Build number |
| `qr_options` | No | QR customization options |

<br/>

## Channels

<br/>

### GET /channels

Retrieve list of channels the bot belongs to.

#### Response

```json
{
  "code": 200,
  "message": "Channels retrieved successfully",
  "data": {
    "channels": [
      {
        "id": "C0A4WE1RJNR",
        "name": "apk-qr-generator",
        "is_private": false,
        "num_members": 5
      }
    ],
    "count": 1
  },
  "payLoad": {}
}
```

<br/>

## Swagger UI

Interactive API documentation is available at `/api-docs` when the service is running.
