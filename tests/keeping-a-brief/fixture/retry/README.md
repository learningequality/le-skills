# tallybook

Keeps a team's shared expense ledger and exports it to the sync service.

## Exports

Exports are queued and sent by `ExportQueue.drain`. A send that fails with `Retryable` is tried again after `RETRY_DELAY` seconds, up to `MAX_ATTEMPTS` times; the sync service's rate limiter spaces retries accross clients.

## Development

```
python -m pytest
```
