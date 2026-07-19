# Capability profiles implemented by the Foxy robot repository

These profiles define product behavior on top of FCP/1. They are deliberately separate from `FCP-v1.md`. A different FCP server may install a different set of profiles without changing the FCP core.

A client must call an operation only when it understands the corresponding profile and the server advertised that profile during `hello`.

# `device/1`

## `device.get`

Arguments: none.

```json
{"v":1,"id":2,"op":"device.get","args":{}}
```

```json
{"v":1,"id":2,"ok":true,"data":{"model":"jetson-nano-robot","serial":"1421320000000","software_version":"0.4.0","uptime_seconds":3821}}
```

# `config/1`

## `config.get`

Arguments: none.

```json
{"v":1,"id":3,"op":"config.get","args":{}}
```

```json
{"v":1,"id":3,"ok":true,"data":{"revision":12,"config":{"hostname":"foxy-184","ros_domain_id":42}}}
```

## `config.patch`

Applies a partial configuration update. Fields absent from `set` remain unchanged.

```json
{"v":1,"id":4,"op":"config.patch","args":{"if_revision":12,"set":{"hostname":"foxy-07","ros_domain_id":31}}}
```

`if_revision` is optional. When supplied, it prevents overwriting configuration that changed after the client called `config.get`.

```json
{"v":1,"id":4,"ok":true,"data":{"revision":13,"changed":["hostname","ros_domain_id"],"reboot_required":false,"services_restarted":["robot-bringup.service"]}}
```

Conflict:

```json
{"v":1,"id":4,"ok":false,"error":{"code":"conflict","message":"Configuration changed since it was read","details":{"current_revision":13}}}
```

Validation:

- `hostname`: 1–63 lowercase letters, digits, or hyphens; no leading or trailing hyphen.
- `ros_domain_id`: integer from `0` through `232`.
- Unknown fields under `args` or `args.set` are rejected.

# `wifi/1`

The current provider uses NetworkManager. Passwords are accepted only by `wifi.connect`; they are never returned or included in protocol logs.

## `wifi.scan`

Arguments: none.

```json
{"v":1,"id":5,"op":"wifi.scan","args":{}}
```

```json
{"v":1,"id":5,"ok":true,"data":{"networks":[{"ssid":"FoxyLab","security":"wpa2","signal":91},{"ssid":"Guest","security":"open","signal":52}]}}
```

Security values are `open`, `wep`, `wpa`, `wpa2`, `wpa3`, `enterprise`, and `unknown`. Signal is an integer from `0` through `100`.

## `wifi.get`

Arguments: none.

```json
{"v":1,"id":6,"op":"wifi.get","args":{}}
```

```json
{"v":1,"id":6,"ok":true,"data":{"state":"connected","connection":{"ssid":"FoxyLab","ipv4":"192.168.10.84"},"saved":[{"id":"e75e1b3a-62d8-4b8e-b770-9dafafcdcc9e","ssid":"FoxyLab","autoconnect":true}]}}
```

State values are `disconnected`, `connecting`, `connected`, `failed`, and `unavailable`. Saved profile identifiers are opaque.

## `wifi.connect`

Connects and persists a profile. Use `wifi.forget` to remove it.

```json
{"v":1,"id":7,"op":"wifi.connect","args":{"ssid":"FoxyLab","password":"example-secret","hidden":false,"autoconnect":true}}
```

Arguments:

- `ssid`: required non-empty string, up to 32 UTF-8 bytes.
- `password`: optional; omit or send an empty string for an open network.
- `hidden`: optional boolean, default `false`.
- `autoconnect`: optional boolean, default `true`.

```json
{"v":1,"id":7,"ok":true,"data":{"state":"connected","ssid":"FoxyLab","ipv4":"192.168.10.84","saved":true}}
```

Failure:

```json
{"v":1,"id":7,"ok":false,"error":{"code":"operation_failed","message":"Wi-Fi connection failed","details":{"reason":"authentication_failed"}}}
```

Known reasons include `authentication_failed`, `network_not_found`, `connection_timeout`, `address_configuration_failed`, and `unknown`.

## `wifi.disconnect`

Disconnects Wi-Fi without deleting the profile.

```json
{"v":1,"id":8,"op":"wifi.disconnect","args":{}}
```

```json
{"v":1,"id":8,"ok":true,"data":{"state":"disconnected"}}
```

## `wifi.forget`

Deletes a saved profile by the opaque identifier returned by `wifi.get`.

```json
{"v":1,"id":9,"op":"wifi.forget","args":{"id":"e75e1b3a-62d8-4b8e-b770-9dafafcdcc9e"}}
```

```json
{"v":1,"id":9,"ok":true,"data":{"removed":true}}
```

# `system.reboot/1`

## `system.reboot`

Arguments: none.

```json
{"v":1,"id":10,"op":"system.reboot","args":{}}
```

```json
{"v":1,"id":10,"ok":true,"data":{"accepted":true,"delay_seconds":2}}
```

The client should expect the transport to disconnect shortly after the response.

# Future `system.shutdown/1`

Shutdown is not implemented in this repository. The server does not register `system.shutdown` and does not advertise `system.shutdown/1`. A future provider must integrate the computer and battery power-management daemon before registering the operation.
