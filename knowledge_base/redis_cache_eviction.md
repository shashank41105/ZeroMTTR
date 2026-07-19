# Incident: Redis Cache Eviction Spike
**Severity:** Medium
**Symptoms:** Increase in API latency; DB load spikes because cache misses are high.
**Root Cause:** Memory limit reached; Redis is evicting keys too aggressively.
**Resolution Steps:**
1. Check `info memory` command in Redis CLI.
2. Identify the largest keys using `redis-cli --bigkeys`.
3. Increase the `maxmemory` setting in `redis.conf`.
