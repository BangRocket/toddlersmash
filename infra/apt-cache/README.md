# apt-cacher-ng for pi-gen

Optional local proxy that caches `.deb` downloads during pi-gen builds.
First build populates it; subsequent builds hit the cache instead of
`deb.debian.org`. Cuts clean rebuilds from ~45 min to ~10 min on gigabit LAN.

## Start

```bash
cd infra/apt-cache
docker compose up -d
curl -I http://localhost:3142/acng-report.html   # sanity check
```

## Point pi-gen at it

Add ONE line to the top-level `config`:

```bash
APT_PROXY=http://172.17.0.1:3142    # same-host Docker bridge
# or
APT_PROXY=http://<lan-ip>:3142      # remote host (e.g. Unraid)
```

`APT_PROXY` is build-only — the final image's `sources.list` does NOT include it.
