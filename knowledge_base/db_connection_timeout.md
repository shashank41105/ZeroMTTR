# Incident: Database Connection Timeout (Error 504)
**Severity:** High
**Symptoms:** Application logs show `ConnectionTimeoutError` and users see "Internal Server Error".
**Root Cause:** Usually caused by a connection leak in the pooling layer or a sudden spike in traffic.
**Resolution Steps:**
1. Check the active connection count in RDS.
2. If connections > 90%, restart the `connection-pooler` service.
3. Scale the DB instance if CPU usage is > 80%.
**Warning:** Do not reboot the primary DB instance without verifying the failover replica is healthy.
