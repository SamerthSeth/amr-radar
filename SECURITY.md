# Security and responsible data handling

- Use aggregate surveillance data only; do not upload identifiable patient records or personal health data.
- Keep raw downloads and generated processed reports out of Git by default.
- Never commit secrets. Copy `.env.example` to `.env` and use non-default credentials for shared deployments.
- The local import workflow is a CLI tool. No unauthenticated public upload endpoint is enabled.
- Restrict CORS origins and API access appropriately before deployment.
- Keep dependencies current and review source data reuse terms before redistribution.
- The interface must retain its exploratory-use disclaimer and synthetic-data labels.

To report a security issue, open a private security advisory in the repository hosting service when available. Do not include sensitive health information in reports.
