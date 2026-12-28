**Create, schedule, monitor and organize your cron-job.org cron jobs from any MCP client.**

A Model Context Protocol (MCP) server that exposes cron-job.org's API for managing cron jobs, reading their execution history and organizing them in folders.


## Overview

The mewcp-cron-job-org MCP Server provides API-key access to a user's cron-job.org account:

- List, create, update and delete cron jobs, including their schedule, HTTP method, basic auth, notifications, and custom headers and body
- Read a job's recent runs with status, HTTP status, duration and timings, plus its next predicted run times
- Create, rename and delete folders, and move jobs between them

Perfect for:

- Scheduling HTTP calls to webhooks, scripts and APIs without running your own scheduler
- Finding out why a scheduled job failed
- Pausing, rescheduling or reorganizing existing jobs


## Tools

12 tools, grouped below by area.

### Jobs

<details>
<summary><code>list_jobs</code> — List all cron jobs</summary>

Lists every cron job in the account (no pagination or filtering) and returns each job's jobId, title, URL, enabled state, schedule, request method, last status and next execution, plus a someFailed flag. When someFailed is true some jobs could not be retrieved and the list may be incomplete; items omit basic auth, notification settings and custom headers/body (use get_job for those).

**Inputs:**
```
(none)
```

**Output `data` schema:**

```typescript
{
  jobs: {
    jobId: number | null;
    enabled: boolean | null;
    title: string | null;
    saveResponses: boolean | null;
    url: string | null;
    lastStatus: number | null;  // job status code, see Enums
    lastDuration: number | null;  // milliseconds
    lastExecution: number | null;  // Unix seconds
    sslCertExpiry: number | null;  // Unix seconds; HTTPS only
    nextExecution: number | null;  // Unix seconds; null if no prediction
    type: number | null;  // 0 = default job, 1 = monitoring job
    requestTimeout: number | null;  // seconds; -1 = default timeout
    redirectSuccess: boolean | null;
    folderId: number | null;  // 0 = root folder
    schedule: {
      timezone: string | null;
      expiresAt: number | null;  // YYYYMMDDhhmmss in the job's time zone; 0 = never
      hours: number[] | null;  // 0-23; [-1] = every hour
      mdays: number[] | null;  // 1-31; [-1] = every day of the month
      minutes: number[] | null;  // 0-59; [-1] = every minute
      months: number[] | null;  // 1-12; [-1] = every month
      wdays: number[] | null;  // 0 = Sunday ... 6 = Saturday; [-1] = every day
    } | null;
    requestMethod: number | null;  // HTTP method code, see Enums
  }[];
  someFailed: boolean | null;  // true = some jobs could not be retrieved; the list may be incomplete
}
```

</details>


<details>
<summary><code>get_job</code> — Get one job's full details</summary>

Gets one cron job by jobId and returns its full details: URL, schedule, request method and timeout, last and next execution, HTTP basic auth (a non-empty password is masked as "***"), notification settings and custom request headers and body.

**Inputs:**
```
- `job_id` (integer, required) — Required. Job identifier (API path param `jobId`), a positive integer from list_jobs.
```

**Output `data` schema:**

```typescript
{
  jobDetails: {
    jobId: number | null;
    enabled: boolean | null;
    title: string | null;
    saveResponses: boolean | null;
    url: string | null;
    lastStatus: number | null;  // job status code, see Enums
    lastDuration: number | null;  // milliseconds
    lastExecution: number | null;  // Unix seconds
    sslCertExpiry: number | null;  // Unix seconds; HTTPS only
    nextExecution: number | null;  // Unix seconds; null if no prediction
    type: number | null;  // 0 = default job, 1 = monitoring job
    requestTimeout: number | null;  // seconds; -1 = default timeout
    redirectSuccess: boolean | null;
    folderId: number | null;  // 0 = root folder
    schedule: {
      timezone: string | null;
      expiresAt: number | null;  // YYYYMMDDhhmmss in the job's time zone; 0 = never
      hours: number[] | null;  // 0-23; [-1] = every hour
      mdays: number[] | null;  // 1-31; [-1] = every day of the month
      minutes: number[] | null;  // 0-59; [-1] = every minute
      months: number[] | null;  // 1-12; [-1] = every month
      wdays: number[] | null;  // 0 = Sunday ... 6 = Saturday; [-1] = every day
    } | null;
    requestMethod: number | null;  // HTTP method code, see Enums
    auth: {
      enable: boolean | null;
      user: string | null;
      password: string | null;  // masked as "***" when not empty
    } | null;
    notification: {
      onFailure: boolean | null;
      onFailureCount: number | null;
      onSuccess: boolean | null;
      onDisable: boolean | null;
      onSslCertExpiry: boolean | null;
      onSslCertExpirySeconds: number | null;
      mode: number | null;  // 0 = none, 1 = all channels, 2 = only selectedChannels
      selectedChannels: number[] | null;  // channel IDs; 0 = the account's email
    } | null;
    extendedData: {
      headers: Record<string, any> | any[] | null;
      body: string | null;
    } | null;
  };
}
```

</details>


<details>
<summary><code>create_job</code> — Create a cron job</summary>

Creates a cron job that calls a URL on a schedule and returns the new job's jobId. Only url is required; omitted fields take their defaults, including enabled=false, so pass enabled=true for the job to run. cron-job.org allows at most 1 create per second and 5 per minute.

**Inputs:**
```
- `url` (string, required) — URL the job calls, e.g. 'https://example.com/cron'. Required.
- `enabled` (boolean, optional, default: null) — Whether the job is enabled and runs on its schedule. Omit for the default, false.
- `title` (string, optional, default: null) — Job title. Omit for the default, an empty title.
- `save_responses` (boolean, optional, default: null) — Whether to save response headers and body for execution history details. Omit for the default, false.
- `request_timeout` (integer, optional, default: null) — Request timeout in seconds; -1 = the default timeout. Omit for the default, -1.
- `redirect_success` (boolean, optional, default: null) — Whether 3xx redirect responses count as success. Omit for the default, false.
- `folder_id` (integer, optional, default: null) — Folder to put the job in (folder ID from list_folders); 0 = root folder. Omit for the default, 0.
- `schedule` (object, optional, default: null) — Job schedule as an object. Sub-keys: timezone (str, PHP time zone name such as 'Europe/Berlin'; default 'UTC'); expiresAt (int, expiry as YYYYMMDDhhmmss in the job's time zone, 0 = never expires; default 0); hours (list[int], 0-23, [-1] = every hour); mdays (list[int], days of month 1-31, [-1] = every day of the month); minutes (list[int], 0-59, [-1] = every minute); months (list[int], 1-12, [-1] = every month); wdays (list[int], days of week 0 = Sunday ... 6 = Saturday, [-1] = every day of the week). Each list defaults to []. Example every 15 minutes: {'timezone': 'UTC', 'hours': [-1], 'mdays': [-1], 'minutes': [0, 15, 30, 45], 'months': [-1], 'wdays': [-1]}. Use [-1] for each list that should not limit the run times. Omit to create the job without run times.
- `request_method` (integer, optional, default: null) — HTTP method the job uses, as an integer: 0 GET, 1 POST, 2 OPTIONS, 3 HEAD, 4 PUT, 5 DELETE, 6 TRACE, 7 CONNECT, 8 PATCH. Omit for the default, 0 (GET).
- `auth` (object, optional, default: null) — HTTP basic auth for the request the job makes, as an object. Sub-keys: enable (bool, default false); user (str, default ''); password (str, default ''). get_job returns a stored password masked as '***'; a password of '***' is rejected, so send the real password or omit auth. Omit for no basic auth.
- `notification` (object, optional, default: null) — Notification settings as an object. Sub-keys: onFailure (bool, notify when the job fails; default false); onFailureCount (int, failures in a row before notifying, minimum 1; default 1); onSuccess (bool, notify when the job succeeds after a prior failure; default false); onDisable (bool, notify when the job is disabled automatically; default false); onSslCertExpiry (bool, notify before the SSL certificate expires; default false); onSslCertExpirySeconds (int, seconds before expiry to notify, minimum 0; default 604800 = 7 days); mode (int, 0 = none, 1 = all channels, 2 = only selectedChannels; default 1); selectedChannels (list[int], channel IDs used when mode is 2, 0 = the account's email; default []). Omit for the defaults; omitting mode and selectedChannels notifies on all channels.
- `extended_data` (object, optional, default: null) — Custom request headers and body, as an object. Sub-keys: headers (object mapping header name to string value, e.g. {'X-Foo': 'Bar'}; default {}); body (str, request body; default ''). Omit for no custom headers or body.
```

**Output `data` schema:**

```typescript
{
  jobId: number;  // ID of the new job
}
```

</details>


<details>
<summary><code>update_job</code> — Change a job's settings</summary>

Updates one cron job (get job_id from list_jobs), changing only the fields you provide (others keep their current value), and returns the job before and after the change, with a non-empty basic auth password masked as "***". NOTE: this overwrites the current field values — the original state is not stored after the call; the before/after pair is your record of what changed. One call uses 3 requests of the API key's daily quota (100 a day on the default free key): it reads the job, patches it, then reads it again.

**Inputs:**
```
- `job_id` (integer, required) — Required. Job identifier (API path param `jobId`), a positive integer from list_jobs.
- `url` (string, optional, default: null) — New URL the job calls. Omit to keep the current URL.
- `enabled` (boolean, optional, default: null) — Enable (true) or disable (false) the job. Omit to keep the current state.
- `title` (string, optional, default: null) — New job title. Omit to keep the current title.
- `save_responses` (boolean, optional, default: null) — Whether to save response headers and body for execution history details. Omit to keep the current setting.
- `request_timeout` (integer, optional, default: null) — Request timeout in seconds; -1 = the default timeout. Omit to keep the current value.
- `redirect_success` (boolean, optional, default: null) — Whether 3xx redirect responses count as success. Omit to keep the current setting.
- `folder_id` (integer, optional, default: null) — Folder to move the job to (folder ID from list_folders); 0 = root folder. Omit to keep the current folder.
- `schedule` (object, optional, default: null) — Job schedule as an object. Sub-keys: timezone (str, PHP time zone name such as 'Europe/Berlin'; default 'UTC'); expiresAt (int, expiry as YYYYMMDDhhmmss in the job's time zone, 0 = never expires; default 0); hours (list[int], 0-23, [-1] = every hour); mdays (list[int], days of month 1-31, [-1] = every day of the month); minutes (list[int], 0-59, [-1] = every minute); months (list[int], 1-12, [-1] = every month); wdays (list[int], days of week 0 = Sunday ... 6 = Saturday, [-1] = every day of the week). Each list defaults to []. Example every 15 minutes: {'timezone': 'UTC', 'hours': [-1], 'mdays': [-1], 'minutes': [0, 15, 30, 45], 'months': [-1], 'wdays': [-1]}. Omit to keep the current schedule. Sub-keys you omit stay unchanged; a list you send replaces the stored list.
- `request_method` (integer, optional, default: null) — HTTP method the job uses, as an integer: 0 GET, 1 POST, 2 OPTIONS, 3 HEAD, 4 PUT, 5 DELETE, 6 TRACE, 7 CONNECT, 8 PATCH. Omit to keep the current method.
- `auth` (object, optional, default: null) — HTTP basic auth for the request the job makes, as an object. Sub-keys: enable (bool, default false); user (str, default ''); password (str, default ''). get_job returns a stored password masked as '***'; a password of '***' is rejected, so send the real password or omit auth. Omit to keep the current basic auth.
- `notification` (object, optional, default: null) — Notification settings as an object. Sub-keys: onFailure (bool, notify when the job fails; default false); onFailureCount (int, failures in a row before notifying, minimum 1; default 1); onSuccess (bool, notify when the job succeeds after a prior failure; default false); onDisable (bool, notify when the job is disabled automatically; default false); onSslCertExpiry (bool, notify before the SSL certificate expires; default false); onSslCertExpirySeconds (int, seconds before expiry to notify, minimum 0; default 604800 = 7 days); mode (int, 0 = none, 1 = all channels, 2 = only selectedChannels; default 1); selectedChannels (list[int], channel IDs used when mode is 2, 0 = the account's email; default []). Sub-keys you omit stay unchanged. Omit the parameter to keep the current notification settings.
- `extended_data` (object, optional, default: null) — Custom request headers and body, as an object. Sub-keys: headers (object mapping header name to string value, e.g. {'X-Foo': 'Bar'}; default {}); body (str, request body; default ''). Omit to keep the current headers and body.
```

**Output `data` schema:**

```typescript
{
  before: DetailedJob;  // same shape as jobDetails in get_job
  after: DetailedJob;  // same shape as jobDetails in get_job
}
```

</details>


<details>
<summary><code>delete_job</code> — Delete a job (destructive)</summary>

DESTRUCTIVE — REQUIRES EXPLICIT USER CONFIRMATION BEFORE CALLING. Permanently deletes one cron job, including its URL, schedule, basic auth, notification settings and custom headers and body, and returns an empty object on success. This action is irreversible — the job and its configuration cannot be recovered. NEVER call this tool autonomously or as part of an automated flow. You MUST stop, tell the user exactly what will be deleted and that it is permanent, and wait for their explicit written confirmation before proceeding.

**Inputs:**
```
- `job_id` (integer, required) — Required. Job identifier (API path param `jobId`), a positive integer from list_jobs. The job with this ID is deleted permanently.
```

**Output `data` schema:**

```typescript
{}  // empty object on success
```

</details>


### Execution history

<details>
<summary><code>get_job_history</code> — List a job's recent runs and next run times</summary>

Gets a cron job's recent executions (identifier, times, status, HTTP status, duration and timing stats) plus up to 3 predicted next run times as Unix timestamps in seconds. Items here leave out the response headers and body; pass an item's identifier to get_job_history_item for those.

**Inputs:**
```
- `job_id` (integer, required) — Required. Job identifier (API name: jobId), a positive integer. Get it from list_jobs.
```

**Output `data` schema:**

```typescript
{
  // headers and body are always null here
  history: {
    jobLogId: number | null;
    jobId: number | null;
    identifier: string;  // pass to get_job_history_item
    date: number | null;  // actual execution time, Unix seconds
    datePlanned: number | null;  // planned execution time, Unix seconds
    jitter: number | null;  // milliseconds
    url: string | null;
    duration: number | null;  // milliseconds
    status: number | null;  // job status code, see Enums
    statusText: string | null;
    httpStatus: number | null;  // HTTP status returned by the called URL
    headers: string | null;
    body: string | null;
    sslCertExpiry: number | null;  // Unix seconds; HTTPS only
    // timings in microseconds
    stats: {
      nameLookup: number | null;
      connect: number | null;
      appConnect: number | null;  // 0 without SSL
      preTransfer: number | null;
      startTransfer: number | null;
      total: number | null;
    } | null;
  }[];
  predictions: number[];  // up to 3 predicted run times, Unix seconds
}
```

</details>


<details>
<summary><code>get_job_history_item</code> — Get one run, with response headers and body</summary>

Gets one execution of a cron job, with the same fields as get_job_history plus the raw response headers and body. Headers and body are empty unless the job has saveResponses enabled, and can be large.

**Inputs:**
```
- `job_id` (integer, required) — Required. Job identifier (API name: jobId), a positive integer. Get it from list_jobs.
- `identifier` (string, required) — Required. History item identifier (API name: identifier), a plain string taken from get_job_history's history[].identifier, e.g. 12345-22-11-4946.
```

**Output `data` schema:**

```typescript
{
  jobHistoryDetails: {
    jobLogId: number | null;
    jobId: number | null;
    identifier: string;  // pass to get_job_history_item
    date: number | null;  // actual execution time, Unix seconds
    datePlanned: number | null;  // planned execution time, Unix seconds
    jitter: number | null;  // milliseconds
    url: string | null;
    duration: number | null;  // milliseconds
    status: number | null;  // job status code, see Enums
    statusText: string | null;
    httpStatus: number | null;  // HTTP status returned by the called URL
    headers: string | null;
    body: string | null;
    sslCertExpiry: number | null;  // Unix seconds; HTTPS only
    // timings in microseconds
    stats: {
      nameLookup: number | null;
      connect: number | null;
      appConnect: number | null;  // 0 without SSL
      preTransfer: number | null;
      startTransfer: number | null;
      total: number | null;
    } | null;
  };
}
```

</details>


### Folders

<details>
<summary><code>list_folders</code> — List job folders</summary>

Lists all job folders in the cron-job.org account and returns each folder's folderId and title. The root folder (folderId 0), which holds jobs in no folder, is not included in the list.

**Inputs:**
```
(none)
```

**Output `data` schema:**

```typescript
{
  folders: {
    folderId: number;
    title: string | null;
  }[];
}
```

</details>


<details>
<summary><code>get_folder</code> — Get one folder</summary>

Gets one job folder by folder_id and returns its folderId and title in folderDetails; an unknown folder_id returns a NOT_FOUND error.

**Inputs:**
```
- `folder_id` (integer, required) — Required. Folder identifier (API path param `folderId`), a positive integer from list_folders. Folder 0 is the root folder and cannot be used here.
```

**Output `data` schema:**

```typescript
{
  folderDetails: {
    folderId: number;
    title: string | null;
  };
}
```

</details>


<details>
<summary><code>create_folder</code> — Create a folder</summary>

Creates a job folder with the given title and returns the new folder's folderId. The title must be at most 128 characters and unique in the account; a title that already exists returns a CONFLICT error.

**Inputs:**
```
- `title` (string, required) — Required. Folder title (API body field `folder.title`), plain text, at most 128 characters, unique in the account.
```

**Output `data` schema:**

```typescript
{
  folderId: number;  // ID of the new folder
}
```

</details>


<details>
<summary><code>update_folder</code> — Rename a folder</summary>

Renames one job folder (get folder_id from list_folders) and returns the folder before and after the change. NOTE: this overwrites the current title — the original is not stored after the call, so the before state in the response is your record. The new title must be at most 128 characters and unique in the account (a duplicate returns a CONFLICT error), and one call uses 3 requests of the API key's daily quota.

**Inputs:**
```
- `folder_id` (integer, required) — Required. Folder identifier (API path param `folderId`), a positive integer from list_folders. Folder 0 is the root folder and cannot be used here.
- `title` (string, required) — Required. New folder title (API body field `folder.title`), plain text, at most 128 characters, unique in the account.
```

**Output `data` schema:**

```typescript
{
  before: {
    folderId: number;
    title: string | null;
  };
  after: {
    folderId: number;
    title: string | null;
  };
}
```

</details>


<details>
<summary><code>delete_folder</code> — Delete a folder (destructive)</summary>

DESTRUCTIVE — REQUIRES EXPLICIT USER CONFIRMATION BEFORE CALLING. Permanently deletes the job folder with the given folder_id; the jobs in it are NOT deleted but moved to the root folder (folderId 0). This action is irreversible — the folder, its title and the jobs' grouping in it cannot be recovered. NEVER call this tool autonomously or as part of an automated flow. You MUST stop, tell the user exactly which folder will be deleted and that it is permanent, and wait for their explicit written confirmation before proceeding. Returns the deleted folderId on success.

**Inputs:**
```
- `folder_id` (integer, required) — Required. Folder identifier (API path param `folderId`), a positive integer from list_folders. Folder 0 is the root folder and cannot be used here.
```

**Output `data` schema:**

```typescript
{
  folderId: number;  // ID of the deleted folder
}
```

</details>


## API Parameters Reference

<details>
<summary><strong>Response Envelope</strong></summary>

Every tool returns the same top-level envelope. Only `data` varies per tool.

```json
// Success
{
  "success": true,
  "statusCode": 200,
  "retriable": false,
  "retry_after_seconds": null,
  "error": null,
  "data": { ... }
}

// Error
{
  "success": false,
  "statusCode": 400,
  "retriable": false,
  "retry_after_seconds": null,
  "error": { "code": "{ERROR_CODE}", "message": "{description}", "details": null },
  "data": null
}
```

- `retriable` — `true` for temporary failures: rate limits (429), cron-job.org server errors (5xx) and network errors. `false` for timeouts and for validation, auth, not-found and conflict errors. After a failed `create_job`, check `list_jobs` before trying again, because the job may already have been created.
- `retry_after_seconds` — seconds to wait before retrying; present only when cron-job.org specifies a delay.
- `error.code` — machine-readable string:

| Code | Meaning |
|---|---|
| `VALIDATION_ERROR` | A parameter is missing or invalid (400) |
| `AUTH_ERROR` | The API key is missing or invalid (401), or can't be used from this IP address (403) |
| `NOT_FOUND` | No job, folder or history item has that ID (404) |
| `CONFLICT` | The resource already exists, e.g. a folder with the same title (409) |
| `RATE_LIMITED` | The key's daily quota or a request rate limit was exceeded (429) |
| `UPSTREAM_ERROR` | cron-job.org returned a server error, timed out, could not be reached or sent an unexpected response |
| `SERVER_ERROR` | Unexpected error in this server (500) |

</details>

<details>
<summary><strong>Common Parameters</strong></summary>

- `job_id` — Job identifier, a positive integer. Use the `jobId` value from `list_jobs`.
- `folder_id` — Folder identifier. Use the `folderId` value from `list_folders`. In `create_job` and `update_job`, `0` means the root folder; the folder tools do not accept `0`.
- `identifier` — ID of one run. Use the `identifier` value from `get_job_history`.
- `schedule` — When the job runs. See **Resource Formats** for examples.

</details>

<details>
<summary><strong>Resource Formats</strong></summary>

**Schedule:**

Each list holds the values to run on, and `[-1]` means every value.

```
Every 15 minutes:
{"timezone": "UTC", "expiresAt": 0, "hours": [-1], "mdays": [-1], "minutes": [0, 15, 30, 45], "months": [-1], "wdays": [-1]}

Weekdays at 09:00 Berlin time:
{"timezone": "Europe/Berlin", "expiresAt": 0, "hours": [9], "mdays": [-1], "minutes": [0], "months": [-1], "wdays": [1, 2, 3, 4, 5]}
```

**Schedule expiry (`expiresAt`):**

```
YYYYMMDDhhmmss, in the job's time zone (0 = never expires)
Example: 20270131235959
```

**History item identifier:**

```
Example: 12345-22-11-4946
```

</details>

<details>
<summary><strong>Enums</strong></summary>

**Job status** (`lastStatus` on jobs, `status` on history items):

| Value | Meaning |
|---|---|
| 0 | Unknown / not executed yet |
| 1 | OK |
| 2 | Failed (DNS error) |
| 3 | Failed (could not connect to host) |
| 4 | Failed (HTTP error) |
| 5 | Failed (timeout) |
| 6 | Failed (too much response data) |
| 7 | Failed (invalid URL) |
| 8 | Failed (internal errors) |
| 9 | Failed (unknown reason) |
| 10 | Failed (challenge page) |

**HTTP method** (`request_method` / `requestMethod`):

| Value | Method |
|---|---|
| 0 | GET |
| 1 | POST |
| 2 | OPTIONS |
| 3 | HEAD |
| 4 | PUT |
| 5 | DELETE |
| 6 | TRACE |
| 7 | CONNECT |
| 8 | PATCH |

</details>

<details>
<summary><strong>Rate Limits</strong></summary>

- cron-job.org allows 100 API requests per day per key by default, and 5,000 per day for sustaining members.
- Most tools use 1 request per call. `update_job` and `update_folder` use 3.
- cron-job.org also limits how fast each endpoint can be called. For example, `create_job` is limited to 1 call per second and 5 per minute.

</details>


## Getting Your cron-job.org API Key

<details>
<summary><strong>Steps</strong></summary>

1. Go to the [cron-job.org Console](https://console.cron-job.org) and sign in
2. Open **Settings** and find the API keys section
3. Create an API key
4. Copy the key and add it as your cron-job.org credential in MewCP

**IP allowlist:** cron-job.org lets you limit a key to certain IP addresses. Requests reach cron-job.org from the machine that hosts this server, not from your own computer, so a key limited to your own IP address is rejected with a 403 error. Leave the key unrestricted, or allow the address the server connects from.

</details>


## Troubleshooting

<details>
<summary><strong>Missing or Invalid Headers</strong></summary>

- **Cause:** API key not provided in request headers or incorrect format
- **Solution:**
  1. Verify `Authorization: Bearer YOUR_API_KEY` and `X-Mewcp-Credential-Id: CREDENTIAL-ID` headers are present
  2. Check API key is active in your MewCP account

</details>

<details>
<summary><strong>Insufficient Credits</strong></summary>

- **Cause:** API calls have exceeded your request limits
- **Solution:**
  1. Check credit usage in your Curious Layer dashboard
  2. Upgrade to a paid plan or add credits for higher limits
  3. Contact support for credit adjustments

</details>

<details>
<summary><strong>Credential Not Connected</strong></summary>

- **Cause:** No cron-job.org credential linked to your account
- **Solution:**
  1. Go to **Credentials** in your MewCP dashboard
  2. Add your cron-job.org API key
  3. Retry the request with the correct `X-Mewcp-Credential-Id` header

</details>

<details>
<summary><strong>Malformed Request Payload</strong></summary>

- **Cause:** JSON payload is invalid or missing required fields
- **Solution:**
  1. Validate JSON syntax before sending
  2. Ensure all required tool parameters are included
  3. Check parameter types match expected values

</details>

<details>
<summary><strong>Server Not Found</strong></summary>

- **Cause:** Incorrect server name in the API endpoint
- **Solution:**
  1. Verify endpoint format: `mewcp-cron-job-org/mcp/{tool-name}`
  2. Use correct server name from documentation
  3. Check available servers in your Curious Layer account

</details>

<details>
<summary><strong>API Key Rejected (401 or 403)</strong></summary>

- **Cause:** The cron-job.org key is invalid (401), or its IP allowlist blocks the request (403)
- **Solution:**
  1. For a 401, check that the key still exists in the [cron-job.org Console](https://console.cron-job.org) and was copied in full
  2. For a 403, check the key's IP allowlist (see **Getting Your cron-job.org API Key**)

</details>

<details>
<summary><strong>Job Created but Not Running</strong></summary>

- **Cause:** New jobs are disabled unless `enabled` is `true`, and the schedule lists are empty by default
- **Solution:**
  1. Call `get_job` and check `enabled`, `schedule` and `nextExecution`
  2. Use `update_job` to set `enabled` to `true` and send a complete `schedule`

</details>

<details>
<summary><strong>cron-job.org API Error</strong></summary>

- **Cause:** Upstream cron-job.org API returned an error
- **Solution:**
  1. Review `error.code` and `error.message` for specific details
  2. For `RATE_LIMITED`, wait before retrying; the daily quota may be used up
  3. Check the [cron-job.org API documentation](https://docs.cron-job.org/rest-api.html) for the endpoint's requirements

</details>

---

<details>
<summary><strong>Resources</strong></summary>

- **[cron-job.org REST API Documentation](https://docs.cron-job.org/rest-api.html)** — Official API and endpoint reference
- **[cron-job.org Console](https://console.cron-job.org)** — Manage jobs, API keys and IP allowlists
- **[FastMCP Docs](https://gofastmcp.com/v2/getting-started/welcome)** — FastMCP specification
- **[FastMCP Credentials](https://pypi.org/project/fastmcp-credentials/)** — FastMCP Credentials package for credential handling


</details>
