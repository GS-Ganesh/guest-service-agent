# Make scenario: webhook to queue

```
[Webhook trigger: message received]
        |
   Filter: author == guest
        |
   Filter: message age < 6 hours
        |
[Google Sheets: append row to Webhook Queue, status=PENDING]
```

- 2 modules, roughly 2 operations per guest message
- No PMS credentials stored in Make
- Property filtering is done by the monitor
- Dedup is by post ID in the monitor, not in Make
