# Security Policy

## Supported Versions

We are following [Calendar Versioning](https://calver.org) with generous backwards-compatibility guarantees.
Therefore we only support the latest version.

Put simply, you shouldn't ever be afraid to upgrade as long as you're only using our public APIs.
Whenever there is a need to break compatibility, it is announced in the changelog, and raises a `DeprecationWarning` for a year (if possible) before it's finally really broken.

> [!WARNING]
> The structure of the `attrs.Attribute` class is exempt from this rule.
> It *will* change in the future, but since it should be considered read-only, that shouldn't matter.
>
> However if you intend to build extensions on top of *attrs* you have to anticipate that.


## Reporting a Vulnerability

If you think you found a vulnerability, please use [GitHub's security advisory form](https://github.com/python-attrs/attrs/security/advisories/new) or email Hynek Schlawack at <hs@ox.cx>.

We do **not** consider behaviors that require filesystem control or the ability to inject code by the attacker a vulnerability in *attrs* and such reports will be ignored.

Submitting LLM-generated prose is a violation of our AI policy and leads to a ban.
