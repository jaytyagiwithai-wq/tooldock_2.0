# Security policy

## Supported versions

Security fixes are provided for the latest 1.x release.

## Reporting a vulnerability

Do not open a public issue for vulnerabilities or suspected credential leaks.
Use GitHub's private vulnerability reporting feature in the Security tab of
this repository. Include a minimal reproduction, affected version, impact, and
any suggested mitigation.

## Security model

ToolDock validates types and limits exposure to explicitly registered
functions. It does not sandbox Python code. A registered function has the same
filesystem, network, process, and credential access as its host process.

Applications remain responsible for authentication, authorization, secret
storage, path and URL policies, rate limits, and user confirmation for
side-effecting operations. Local MCP servers run with the user's operating-
system permissions.
